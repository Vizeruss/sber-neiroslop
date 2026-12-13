"""Overview via scoped read-only facts; reject complete unsafe series, not individual cells."""
import calendar
from datetime import date
from app import settings
from app.access import PolicyDenied, scope
from app.semantic.source import connect
from app.semantic.privacy import SnapshotK

def build_overview(year,site='',department=''):
    if not settings.OFFICIAL_START.year<=year<=settings.OFFICIAL_END.year:raise ValueError('unsupported_year')
    end=f'{year}-'+('11-30' if year==settings.OFFICIAL_END.year else '12-31'); months=11 if year==settings.OFFICIAL_END.year else 12
    where='';args=[];blocked=[]
    for col,val in [('ent_name',site),('shop_name',department)]:
        if val:where+=f' AND p.{col}=?';args.append(val)
    with connect(scoped=True) as db:
        db.create_aggregate('snapshot_k',6,SnapshotK)
        if scope()!='ALL' and department and not db.execute('SELECT 1 FROM v_org_path WHERE shop_name=? AND ou_type=? LIMIT 1',(department,scope())).fetchone():raise PolicyDenied('Нет доступа к этому подразделению.')
        def movement(kind,side,first,day,vol=False):
            query=f'SELECT COUNT(*),COUNT(DISTINCT m.emp_id) FROM f_move m JOIN v_org_path p ON p.ou_id=m.{side} AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end '
            if vol:query+='JOIN d_term_reason r ON r.reason_cd=m.reason_cd '
            query+='WHERE m.mv_type=? AND m.mv_dt BETWEEN ? AND ?'+(' AND r.is_vol=1' if vol else '')+where
            count,k=db.execute(query,[kind,first,day,*args]).fetchone();return count if k>=5 else None
        trend=[];voluntary=[]
        for month in range(1,months+1):
            day=date(year,month,calendar.monthrange(year,month)[1]).isoformat();first=f'{year}-{month:02d}-01'
            hc,k=db.execute('SELECT SUM(h.hc),snapshot_k(h.rep_dt,h.ou_id,h.cat_cd,h.grade_cd,h.sex,h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt=?'+where,[day,*args]).fetchone()
            if k is None or k<5:raise PolicyDenied('Недостаточно сотрудников для безопасного обзора. Укрупните выборку.')
            voluntary.append(movement('TERM','ou_from',first,day,True))
            trend.append({'month':month,'headcount':hc,'hire':movement('HIRE','ou_to',first,day),'dismissal':movement('TERM','ou_from',first,day),'transfer':movement('TRANSFER','ou_to',first,day)})
        # Suppress the whole series and its total if any group is too small.
        for key in ('hire','dismissal','transfer'):
            if any(r[key] is None for r in trend):
                blocked.append(key)
                for r in trend:r[key]=None
        groups={}
        for key,col in [('department','p.shop_name'),('grade','h.grade_cd')]:
            rows=db.execute(f'SELECT {col},SUM(h.hc),snapshot_k(h.rep_dt,h.ou_id,h.cat_cd,h.grade_cd,h.sex,h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt=?'+where+f' GROUP BY {col} ORDER BY 2 DESC',[end,*args]).fetchall()
            if any(r[2] is None or r[2]<5 for r in rows):blocked.append(key);groups[key]=[]
            else:groups[key]=[r[:2] for r in rows]
    average=sum(r['headcount'] for r in trend)/len(trend)
    rate=100*sum(voluntary)/average if average and all(v is not None for v in voluntary) else None
    if rate is None:blocked.append('rate')
    return {'headcount':trend[-1]['headcount'],'rate':rate,'average':average,'trend':trend,'groups':groups,'deviations':[],'period_end':end,'synthetic':True,'suppressed':blocked,**{key:None if key in blocked else sum(r[key] for r in trend) for key in ('hire','dismissal','transfer')}}
