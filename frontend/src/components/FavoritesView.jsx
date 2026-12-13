import React, { useEffect, useState } from 'react';
import { api, getRequestError, activeRole } from '../lib/api.js';
import { useMeta } from '../lib/meta.js';
import { PageHeader, Card, CardBody, Button, Alert } from '../ui/index.js';
import { ReportCard } from '../Results.jsx';

const json = body => ({ method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body) });
const departmentLabel = value => ({'ремонте':'Ремонт','обслуживании':'Обслуживание','все предприятия':'Все доступные предприятия','__original__':'Исходное подразделение'})[value] || value;
const initial = item => ({ department:item.department || 'все предприятия', period:item.period });
const preview = (item,p) => item.template?.replaceAll('{department}',p.department).replaceAll('{period}',String(p.period));

export function FavoritesView({onResult,onCardProps,onOpenChat}) {
  const meta=useMeta();
  const [items,setItems]=useState([]),[params,setParams]=useState({}),[result,setResult]=useState(null),[error,setError]=useState(''),[busy,setBusy]=useState(null),[loading,setLoading]=useState(true);
  const load=()=>api('/favorites').then(setItems).catch(e=>setError(getRequestError(e))).finally(()=>setLoading(false));
  useEffect(()=>{load();},[]);
  const options=['все предприятия',...(activeRole()==='hr_director'?['ремонте','обслуживании']:[]),...meta.sites,...meta.departments];
  const run=async item=>{
    setError('');setBusy(item.id);setResult(null);
    try {
      const r=await api(`/favorites/${item.id}/run`,json(params[item.id]||initial(item)));
      if(r.answer)setError(r.answer);
      else {const report={...r,created:new Date().toISOString(),mode:r.format};setResult(report);onResult(report);}
    } catch(e){setError(getRequestError(e));} finally{setBusy(null);}
  };
  const remove=async id=>{setError('');try{await api(`/favorites/${id}`,{method:'DELETE'});await load();}catch(e){setError(getRequestError(e));}};
  return <section>
    <PageHeader eyebrow="Сохранённые запросы" title="Избранное" description="Сохраняйте нужные вопросы из ассистента. Меняйте подразделение и год, остальные условия расчёта сохраняются."/>
    {error&&<Alert tone="error">{error}</Alert>}
    {loading?<p className="muted">Загрузка…</p>:!items.length?<Card><CardBody><h2>Пока нет избранных вопросов</h2><p className="muted">Выполните запрос в ассистенте и нажмите «В избранное» на карточке результата.</p><Button variant="primary" onClick={onOpenChat}>Перейти в ассистент</Button></CardBody></Card>:null}
    <div className="favorites-list">{items.map(item=>{
      const p=params[item.id]||initial(item);
      const change=x=>setParams(old=>({...old,[item.id]:{...p,...x}}));
      const choices=[...new Set([...(item.structured?['__original__']:[]),...options,p.department,item.department].filter(Boolean))];
      const title=item.structured?item.title:(item.title?.startsWith('Кадровая аналитика')?item.template?.split('{department}')[0]?.replace(/\s+в\s*$/,'').trim()||'Сохранённый вопрос':item.title);
      return <Card key={item.id} className="favorite-card"><CardBody>
        <p className="favorite-kicker">Сохранённый вопрос</p>
        <h2>{title}</h2>
        {!item.structured&&<p className="muted">{preview(item,p)}</p>}
        <div className="favorite-params">
          <label>Подразделение<select value={p.department} onChange={e=>change({department:e.target.value})}>{choices.map(x=><option key={x} value={x}>{departmentLabel(x)}</option>)}</select></label>
          <label>Год<select value={p.period} onChange={e=>change({period:Number(e.target.value)})}>{[2022,2023,2024,2025,2026].map(y=><option key={y} value={y}>{y}</option>)}</select></label>
        </div>
        {item.structured&&<p className="muted favorite-hint">Для сравнения год задаёт последний период. Остальные фильтры исходного запроса сохраняются.</p>}
        <div className="report-card__actions"><Button disabled={busy!==null} variant="primary" onClick={()=>run(item)}>{busy===item.id?'Выполняется…':'Сформировать отчёт'}</Button><Button disabled={busy===item.id} onClick={()=>remove(item.id)}>Удалить</Button></div>
      </CardBody></Card>;
    })}</div>
    {result&&<ReportCard report={result} {...onCardProps(result)} onMode={(r,m)=>setResult({...r,mode:m})}/>}
  </section>;
}
