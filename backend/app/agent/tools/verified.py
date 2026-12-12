"""Fixed, parameterized aggregate routes; never accepts model SQL."""
import re

from app.semantic.source import connect

NAMES={'ТМК':'Тагильский металлургический комбинат','СМК':'Сибирский металлургический комбинат','УГОК':'Уральский горно-обогатительный комбинат','СУК':'Сибирская угольная компания','УРК':'Уральская ремонтная компания','УК':'Управляющая компания'}
def run(q, previous=None, access_scope=None):
    s=q.lower(); prev=previous or {}; follow=bool(re.match(r'\s*(а теперь|теперь|оставь|а за|сделай|покажи график)',s))
    years=[int(x) for x in re.findall(r'\b20\d\d\b',s)] or (prev.get('years',[2026]) if follow else [2026])
    sites=[v for k,v in NAMES.items() if re.search(r'\b'+k+r'\b',q,re.I) or v.lower() in s] or (prev.get('sites',[]) if follow else [])
    metric= 'turnover' if 'текуч' in s else 'salary' if 'средн' in s and 'оклад' in s else 'age' if 'средн' in s and 'возраст' in s else 'movement' if ('принят' in s or 'найм' in s) and 'увол' in s else 'share' if 'дол' in s and 'численност' in s else prev.get('metric') if follow else None
    if not metric: return None
    if re.search(r'\b(январ|феврал|март|апрел|ма[йя]|июн|июл|август|сентябр|октябр|декабр)\w*',s) and not re.search(r'конец года',s): return {'answer':'Для этого показателя пока доступны годовые периоды и последний закрытый месяц.'}
    if metric in ('salary','age') and (re.search(r'индивидуаль|фио|табель|конкретн|сотрудника по|фамил',s) or re.search(r'\b\d{4}-\d{2}-\d{2}\b',s)): return {'answer':'Доступны только агрегаты по предприятиям на конец года или последний закрытый месяц.'}
    if any(y<2022 or y>2026 for y in years): return {'answer':'Доступны данные за 2022–2026 годы, по 30.11.2026.'}
    # Only supported enterprise-level dimensions; never silently ignore other requested dimensions.
    if re.search(r'грейд|цех|участ|отдел|ремонтн|женщин|мужчин|категори|по месяц|квартал|полугод|по причин',s): return {'answer':'Для этого сочетания показателей и разрезов проверенная методика пока недоступна.'}
    group= 'по предприятиям' in s or 'каждое предприятие' in s or len(sites)>1 or (follow and prev.get('group',False))
    if metric=='share': group=True
    if metric in ('salary','age') and sites and not group: group=True
    fmt='table' if 'таблиц' in s else 'chart' if re.search(r'график|диаграмм',s) else 'table'
    kind='pie' if 'кругов' in s and not sites and len(years)==1 else 'bar'
    where=' AND p.ent_name IN ('+','.join('?' for _ in sites)+')' if sites else ''
    dim='p.ent_name' if group else "'Итого'"
    rows=[]; sqls=[]; allparams=[]
    for y in years:
        start=f'{y}-01-01'; end=f'{y}-'+('11-30' if y==2026 else '12-31')
        if metric=='turnover':
            sql=f'''WITH monthly AS (SELECT {dim} AS enterprise,h.rep_dt,SUM(h.hc) AS hc,SUM(h.term_vol_cnt) AS vol FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt BETWEEN ? AND ?{where} GROUP BY 1,2) SELECT enterprise,SUM(vol),ROUND(AVG(hc),2),ROUND(100.0*SUM(vol)/NULLIF(AVG(hc),0),2) FROM monthly GROUP BY 1 ORDER BY 1'''; params=[start,end,*sites]; cols=['Предприятие','Добровольные увольнения','ССЧ','Текучесть, %']; method='Добровольные увольнения / среднее месячных сумм численности × 100.'
        elif metric in ('salary','age'):
            expr='a.salary' if metric=='salary' else '(julianday(?) - julianday(e.birth_dt))/365.25'; params=([end] if metric=='age' else [])+[end,end,*sites]
            sql=f'''SELECT {dim},ROUND(AVG({expr}),2) FROM f_assign a JOIN d_emp e ON e.emp_id=a.emp_id JOIN v_org_path p ON p.ou_id=a.ou_id WHERE a.dt_beg<=? AND a.dt_end>=?{where} GROUP BY 1 HAVING COUNT(DISTINCT a.emp_id)>=5 ORDER BY 1'''; cols=['Предприятие','Средний оклад, руб.' if metric=='salary' else 'Средний возраст, лет']; method='Среднее по активным назначениям; группы менее 5 сотрудников скрыты.'
        elif metric=='movement':
            sql=f'''SELECT {dim},SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END),SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to ELSE m.ou_from END WHERE m.mv_type IN ('HIRE','TERM') AND m.mv_dt BETWEEN ? AND ?{where} GROUP BY 1 ORDER BY 1'''; params=[start,end,*sites]; cols=['Предприятие','Принято','Уволено']; method='События HIRE по ou_to, TERM по ou_from.'
        else:
            sql=f'''SELECT {dim},SUM(h.hc),ROUND(100.0*SUM(h.hc)/(SELECT SUM(hc) FROM f_hc_month WHERE rep_dt=?),2) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt=?{where} GROUP BY 1 ORDER BY 2 DESC'''; params=[end,end,*sites]; cols=['Предприятие','Численность','Доля, %']; method='Численность предприятия / общая численность компании × 100.'
        with connect(access_scope=access_scope) as c:
            data=[list(r) for r in c.execute(sql,params)]
        rows.extend([[y,*r] for r in data] if len(years)>1 else data); sqls.append(sql); allparams.append(params)
    if len(years)>1: cols=['Год',*cols]
    summary='Нет доступных групп.' if not rows else 'Период: '+', '.join(map(str,years))+'. '+method
    if metric=='movement' and len(years)==2 and len(rows)==2 and rows[0][1]==rows[1][1]:
        for i in (2,3):
            a,b=rows[0][i],rows[1][i]; summary+=f' {cols[i]}: изменение {b-a:+d}'+(f' ({100*(b-a)/a:+.2f}%).' if a else ' (база равна нулю).')
    if metric=='movement' and len(years)==1 and rows: summary+=f' Всего принято: {sum(r[1] for r in rows)}; уволено: {sum(r[2] for r in rows)}.'
    return dict(columns=cols,rows=rows,sql=';\n'.join(sqls),parameters=allparams,title={'turnover':'Текучесть кадров','salary':'Средний оклад','age':'Средний возраст','movement':'Кадровое движение','share':'Доли численности'}[metric]+' · '+(', '.join(sites) or 'ЕВРАЗ')+' · '+', '.join(map(str,years)),format=fmt,mode=fmt,chart_type=kind,text_summary=summary,show_summary=True,mode_source='official_verified',methodology=method,synthetic=True,metric_spec=dict(metric=metric,years=years,sites=sites,group=group))
