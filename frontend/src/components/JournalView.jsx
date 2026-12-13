import React, { useEffect, useState } from 'react';
import "./Audit.css";
import { api, getRequestError } from '../lib/api.js';
import { PageHeader, Card, CardBody, Button, Alert } from '../ui/index.js';
import { topics, reasons, fmt, price } from './UsageView.jsx';

const roles = {hr_director:'HR-директор',manager:'Руководитель направления'};
const PAGE_SIZE = 25;
export function JournalView({profiles=[]}) {
  const [role,setRole]=useState(''), [status,setStatus]=useState('');
  const [offset,setOffset]=useState(0), [reload,setReload]=useState(0);
  const [data,setData]=useState(null), [error,setError]=useState(''), [loading,setLoading]=useState(true), [reviewing,setReviewing]=useState(null);
  useEffect(()=>{
    const controller=new AbortController();let active=true;
    setError('');setLoading(true);
    const query=new URLSearchParams({offset:String(offset),limit:String(PAGE_SIZE),role,status});
    api('/usage/journal?'+query.toString(),{signal:controller.signal}).then(result=>{if(active)setData(result);}).catch(e=>{if(active&&!controller.signal.aborted){setData(null);setError(getRequestError(e));}}).finally(()=>{if(active)setLoading(false);});
    return ()=>{active=false;controller.abort();};
  },[offset,role,status,reload]);
  async function review(id,correct){
    setReviewing(id);setError('');
    try{await api(`/usage/${id}/review`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({correct})});setReload(n=>n+1);}
    catch(e){setError(getRequestError(e));}finally{setReviewing(null);}
  }
  return <section><PageHeader eyebrow="Администрирование" title="Журнал запросов" description="Обращения HR-директора и руководителей: результаты, отказы, SQL и качество." actions={<Button onClick={()=>setReload(n=>n+1)}>Обновить</Button>}/>
    {error&&<Alert tone="error">{error}</Alert>}
    <Card><CardBody><div className="audit-filters">
      <label>Профиль<select value={role} onChange={e=>{setRole(e.target.value);setOffset(0);}}><option value="">Все профили</option>{profiles.filter(p=>p.id!=="admin").map(p=><option key={p.id} value={p.id}>{p.label}{p.active===false?" (отключён)":""}</option>)}</select></label>
      <label>Статус<select value={status} onChange={e=>{setStatus(e.target.value);setOffset(0);}}><option value="">Все статусы</option><option value="success">Получены данные</option><option value="refusal">Отказы / уточнения</option><option value="cache">Из кэша</option></select></label>
    </div><p className="muted">В журнале показан нормализованный аналитический запрос. Исходный свободный текст скрыт, чтобы не раскрывать персональные сведения. Старые отказы содержат только причину и технические метрики.</p>
    {loading?<p role="status">Загрузка журнала…</p>:data&&<><p className="muted">Всего: {data.total} · {data.total?data.offset+1:0}–{Math.min(data.offset+data.items.length,data.total)}</p>
      <div className="usage-table"><table><thead><tr><th>Время / профиль</th><th>Запрос и результат</th><th>Статус</th><th>Скорость</th><th>LLM / токены</th><th>Цена</th><th>Проверка</th></tr></thead><tbody>
      {data.items.map(r=><tr key={r.id}><td>{new Date(r.stamp*1000).toLocaleString('ru-RU')}<div className="muted">{r.profile_label||roles[r.role]||r.role}{r.is_manager&&` · ${r.scope_label}`}</div></td><td><strong>{topics[r.topic]||r.topic}</strong>{r.reviewable?<details className="usage-detail"><summary>{r.question}</summary><p className="text-summary">{r.result_summary}</p><p>{r.methodology}</p><strong>SQL и источник</strong><pre className="audit-sql">{r.sql}</pre><pre className="audit-sql">{JSON.stringify(r.parameters)}</pre><div className="muted">Синтетическое кадровое хранилище SQLite</div><div>Входящие: {fmt(r.prompt_tokens)} · исходящие: {fmt(r.completion_tokens)}</div></details>:<div className="muted">{r.question}</div>}</td><td>{r.success?(r.hit?'Из кэша':'Выполнен'):(reasons[r.reason]||'Отказ / уточнение')}</td><td>{fmt(r.latency)} с</td><td>{r.calls} / {fmt(r.tokens)}</td><td>{price(r.cost)}</td><td>{r.reviewable?<><button disabled={reviewing!==null} className={r.correct===1?'review-selected':''} onClick={()=>review(r.id,true)}>Верно</button> <button disabled={reviewing!==null} className={r.correct===0?'review-selected':''} onClick={()=>review(r.id,false)}>Ошибка</button></>:r.success?'Нет результата':'—'}</td></tr>)}
      </tbody></table></div>{!data.items.length&&<p>Запросов нет.</p>}
      <div className="audit-pagination"><Button disabled={offset===0} onClick={()=>setOffset(n=>Math.max(0,n-PAGE_SIZE))}>Назад</Button><Button disabled={offset+PAGE_SIZE>=data.total} onClick={()=>setOffset(n=>n+PAGE_SIZE)}>Далее</Button></div>
    </>}
    </CardBody></Card></section>;
}
