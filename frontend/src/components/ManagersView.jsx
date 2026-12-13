import React, { useEffect, useState } from 'react';
import { api, getRequestError } from '../lib/api.js';
import { PageHeader, Card, CardBody, Button, Alert, PlusIcon } from '../ui/index.js';
import './ManagersView.css';

export function ManagersView({onProfilesChanged}) {
  const [data,setData]=useState(null), [error,setError]=useState(''), [pending,setPending]=useState(false);
  const [name,setName]=useState(''), [direction,setDirection]=useState(''), [adding,setAdding]=useState(false);
  const [createdToken,setCreatedToken]=useState(null);
  async function load(){
    const result=await api('/managers');
    setData(result);setDirection(d=>result.directions.some(x=>x.id===d)?d:'');
  }
  async function reload(){setError('');try{await load();}catch(e){setError(getRequestError(e));}}
  useEffect(()=>{reload();},[]);
  async function create(e){
    e.preventDefault();if(pending||!name.trim()||!direction)return;
    setPending(true);setError('');setCreatedToken(null);
    try{
      const m=await api('/managers',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:name.trim(),direction})});
      if(m.token){setCreatedToken(m.token);sessionStorage.setItem(`evraz-token-${m.id}`,m.token);}
      setName('');setDirection('');setAdding(false);
      await Promise.all([load(),onProfilesChanged()]);
    }catch(e){setError(getRequestError(e));}finally{setPending(false);}
  }
  async function toggle(m){
    if(pending)return;
    if(m.active&&!window.confirm(`Отключить доступ: ${m.name}? История сохранится.`))return;
    setPending(true);setError('');
    try{await api(`/managers/${m.id}`,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({active:!m.active})});await Promise.all([load(),onProfilesChanged()]);}
    catch(e){setError(getRequestError(e));}finally{setPending(false);}
  }
  return <section><PageHeader eyebrow="Управление доступом" title="Руководители направлений" description="Назначайте руководителям область кадровой аналитики и управляйте доступом." actions={<Button variant="primary" icon={<PlusIcon size={16}/>} disabled={pending||!data} onClick={()=>setAdding(true)}>Добавить руководителя</Button>}/>
    {error&&<Alert tone="error">{error}</Alert>}
    {createdToken&&<Card><CardBody><strong>Токен нового профиля</strong><p>Показывается один раз. Сохраните его для входа с другого браузера.</p><input className="manager-token" readOnly value={createdToken} onFocus={e=>e.target.select()}/><Button onClick={()=>setCreatedToken(null)}>Закрыть</Button></CardBody></Card>}
    {adding&&data&&<Card><CardBody><form className="manager-form" onSubmit={create}><h2>Новый руководитель</h2><label>Имя руководителя<input required maxLength={80} value={name} onChange={e=>setName(e.target.value)} placeholder="Например, Иван Петров" disabled={pending}/></label><label>Направление<select required value={direction} onChange={e=>setDirection(e.target.value)} disabled={pending}><option value="">Выберите направление</option>{data.directions.map(d=><option key={d.id} value={d.id}>{d.label}</option>)}</select></label><p className="muted">Только разрешённые агрегаты выбранного направления. Персональные данные и группы менее пяти сотрудников недоступны.</p><div className="manager-actions"><Button variant="primary" type="submit" disabled={pending||!name.trim()||!direction}>{pending?'Сохранение…':'Добавить'}</Button><Button type="button" disabled={pending} onClick={()=>setAdding(false)}>Отмена</Button></div></form></CardBody></Card>}
    <Card><CardBody>{!data?<p role="status">{error?'Не удалось загрузить список.':'Загрузка…'}{error&&<> <Button onClick={reload}>Повторить</Button></>}</p>:<><div className="manager-list-heading"><h2>Руководители</h2><span className="muted">Активно: {data.items.filter(m=>m.active).length} из {data.items.length}</span></div><div className="usage-table"><table><thead><tr><th>Руководитель</th><th>Направление</th><th>Доступ</th><th>Действие</th></tr></thead><tbody>{data.items.map(m=><tr key={m.id}><td><strong>{m.name}</strong>{m.builtin&&<div className="muted">Базовый профиль</div>}</td><td>{m.direction_label}</td><td><span className={m.active?'manager-status-active':'muted'}>{m.active?'Активен':'Отключён'}</span></td><td>{m.builtin?<span className="muted">—</span>:<Button disabled={pending} onClick={()=>toggle(m)}>{m.active?'Отключить':'Включить'}</Button>}</td></tr>)}</tbody></table></div><p className="muted">Новый активный профиль сразу появляется в переключателе. Направление нельзя изменить у существующего профиля: для другой области создайте новый, чтобы сохранить изоляцию истории.</p></>}</CardBody></Card>
  </section>;
}
