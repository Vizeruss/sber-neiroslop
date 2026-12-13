import React,{useEffect,useState} from 'react';
import {api,getRequestError} from '../lib/api.js';
import {PageHeader,Card,CardBody,StatCard,Button,Alert} from '../ui/index.js';
const topics={headcount:'Численность',fte:'FTE',turnover:'Текучесть',salary:'Оклады',payroll:'Фонд окладов',hires:'Приём',dismissals:'Увольнения',movement:'Движение',transfers:'Переводы',grade_distribution:'Грейды',vacancies:'Вакансии',age:'Возраст',age_count:'Возрастные группы',education:'Образование',average_headcount:'Средняя численность',vacancy_duration:'Срок закрытия вакансий',vacancy_sources:'Источники вакансий',promotions:'Повышения',dismissal_reasons:'Причины увольнения',new_units:'Новые подразделения',share:'Доли',other:'Другие / отказы'};
const reasons={policy:'Доступ и k-анонимность',out_of_domain:'Вне кадровой аналитики',personal_or_mutation:'Персональные данные или изменение БД',privacy_or_injection:'Небезопасный ввод',clarification:'Требуется уточнение',unsupported:'Неподдерживаемый запрос',unsupported_metric:'Неизвестный показатель',unknown_entity:'Неизвестное подразделение',invalid_input:'Некорректный ввод',execution_error:'Ошибка исполнения',invalid_plan:'Некорректный план',clarification_or_refusal:'Отказ / уточнение'};
const fmt=v=>v==null?'Нет данных':Number(v).toLocaleString('ru-RU',{maximumFractionDigits:2});
const price=v=>v==null?'—':Number(v).toLocaleString('ru-RU',{maximumFractionDigits:6})+' ₽';
const compactMoney=v=>Number(v).toLocaleString('ru-RU',{minimumFractionDigits:2,maximumFractionDigits:2});
const estimateRange=e=>{
 if(e?.min_rub==null||e?.max_rub==null)return 'Нет данных';
 const kopecks=e.max_rub>0&&e.max_rub<1, scale=kopecks?100:1, unit=kopecks?' коп.':' ₽';
 const display=v=>v>0&&v*scale<0.005?'< 0,01':compactMoney(v*scale);
 const lo=display(e.min_rub),hi=display(e.max_rub);
 return (lo===hi?lo:`${lo}–${hi}`)+unit;
};
export function UsageView(){
 const [data,setData]=useState(null),[error,setError]=useState(''),[reviewing,setReviewing]=useState(null);
 const load=()=>api('/usage').then(setData).catch(e=>setError(getRequestError(e)));
 useEffect(()=>{load();},[]);
 const review=async(id,correct)=>{setError('');setReviewing(id);try{await api(`/usage/${id}/review`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({correct})});await load();}catch(e){setError(getRequestError(e));}finally{setReviewing(null);}};
 const estimate=data?.commercial_estimate;
 return <section><PageHeader eyebrow="Аналитика продукта" title="Продуктовый дашборд" description="Запросы, скорость, расходы GigaChat и проверка качества ответов." actions={<Button onClick={load}>Обновить</Button>}/>{error&&<Alert tone="error">{error}</Alert>}{data&&<>
 <div className="usage-grid">
 {[
 ['Вопросы',data.questions,'Включая повторные'],['p50',data.p50==null?'—':fmt(data.p50)+' с',`Медиана · ${data.client_measured} HTTP-замеров`],['p95',data.p95==null?'—':fmt(data.p95)+' с','95-й процентиль'],['До 10 секунд',`${data.within_10s} / ${data.questions}`,'Включая отказы и уточнения'],['Из кэша',data.questions?fmt(100*data.cache_hits/data.questions)+'%':'—',`${data.cache_hits} без вызова модели`],['Вызовы GigaChat',data.model_calls,'Фактические обращения'],['Токены',fmt(data.tokens??estimate?.known_tokens),data.tokens==null?'Только известные данные провайдера':'По данным провайдера'],[data.cost_rub==null?'Известные расходы':'Расходы по тарифу',data.cost_rub==null?(data.cost_known_count?price(data.known_cost_rub):'Нет данных'):price(data.cost_rub),data.cost_rub==null?`Учтено ${data.cost_known_count} из ${data.questions} · итог неизвестен`:data.tariff_rub_per_1000==null?'Тариф не настроен':`${price(data.tariff_rub_per_1000)} / 1000 токенов`],['Коммерческий эквивалент',estimateRange(estimate),'Оценка по тарифу модели-аналога'],['Точность проверенных ответов',data.correct_rate==null?'Нет оценок':fmt(data.correct_rate*100)+'%',`${data.correct} из ${data.checked} проверенных`],['Получены данные',`${data.successes} / ${data.questions}`,'Технический результат']
 ].map(([label,value,hint])=><StatCard key={label} label={label} value={value} hint={hint}/>)}
 </div>
 <p className="muted usage-note">Время включает HTTP-обработку для измеренных запросов, иначе используется серверный замер. {data.tariff_rub_per_1000==null?'Для расчёта расходов по вашему тарифу задайте GIGACHAT_RUB_PER_1000_TOKENS в backend/.env. ':''}{data.cost_limit_rub==null?'Лимит стоимости не задан.':`Настроенный лимит на ответ: ${price(data.cost_limit_rub)}.`}</p>
 {estimate&&<Card><CardBody><h2>Экономика эксплуатации</h2>
 <div className="usage-grid">{[
 ['Входящие токены',estimate.unsplit_tokens>0&&estimate.prompt_tokens===0&&estimate.completion_tokens===0?'Нет разбивки':fmt(estimate.prompt_tokens),'Запросы с известной разбивкой'],
 ['Исходящие токены',estimate.unsplit_tokens>0&&estimate.prompt_tokens===0&&estimate.completion_tokens===0?'Нет разбивки':fmt(estimate.completion_tokens),'Запросы с известной разбивкой'],
 ['Без разбивки',fmt(estimate.unsplit_tokens),'Исторические или неполные данные'],
 ['На один учтённый запрос',estimateRange({...estimate,min_rub:estimate.known_count?estimate.min_rub/estimate.known_count:null,max_rub:estimate.known_count?estimate.max_rub/estimate.known_count:null}),'Включая кэш и запросы без LLM']
 ].map(([label,value,hint])=><StatCard key={label} label={label} value={value} hint={hint}/>)}</div>
 <p className="muted usage-note">Учтено {estimate.known_count} из {data.questions} запросов; с известной разбивкой или без расхода токенов — {estimate.split_count}. {estimate.unsplit_tokens>0?'Для токенов без разбивки показан диапазон между входным и выходным тарифами. ':''}Запросы с неизвестным общим расходом исключены из оценки.</p>
 <p className="muted usage-note">Не списание: ориентир по {estimate.model}, {fmt(estimate.input_per_million)} ₽ за 1 млн входящих и {fmt(estimate.output_per_million)} ₽ за 1 млн исходящих токенов, с НДС. <a href={estimate.source} target="_blank" rel="noreferrer">Источник тарифа</a> ({estimate.as_of}). Не включает инфраструктуру и другие расходы.</p>
 </CardBody></Card>}
 <div className="usage-grid usage-bottom"><Card><CardBody><h2>Популярные темы</h2>{Object.entries(data.topics).sort((a,b)=>b[1]-a[1]).map(([k,v])=><div className="usage-bar" key={k}><span>{topics[k]||k}</span><strong>{v}</strong><div className="usage-track"><span style={{width:`${v/Math.max(data.questions,1)*100}%`}}/></div></div>)}{!data.questions&&<p>Пока нет запросов.</p>}</CardBody></Card><Card><CardBody><h2>Журнал отказов</h2>{Object.entries(data.refusals).sort((a,b)=>b[1]-a[1]).map(([k,v])=><div className="usage-refusal" key={k}><span>{reasons[k]||k}</span><strong>{v}</strong></div>)}{!Object.keys(data.refusals).length&&<p>Отказов нет.</p>}</CardBody></Card></div>
 <Card><CardBody><h2>Последние обращения</h2><p className="muted">Откройте результат и отметьте корректность после независимой сверки с эталоном. Неоценённые ответы не входят в долю правильных.</p><div className="usage-table"><table><thead><tr><th>Тема и результат</th><th>Время</th><th>Кэш</th><th>LLM</th><th>Цена</th><th>Проверка</th></tr></thead><tbody>{data.recent.map(r=><tr key={r.id}><td><strong>{topics[r.topic]||r.topic}</strong>{r.question&&<details className="usage-detail"><summary>{r.question}</summary><p>{r.result_title}</p><p className="text-summary">{r.result_summary}</p></details>}{!r.success&&r.reason&&<div className="muted">{reasons[r.reason]||r.reason}</div>}</td><td>{fmt(r.latency)} с</td><td>{r.hit?'Да':'Нет'}</td><td>{r.calls}</td><td>{price(r.cost)}</td><td>{r.success&&r.question?<><button disabled={reviewing===r.id} className={r.correct===1?'review-selected':''} onClick={()=>review(r.id,true)}>Верно</button> <button disabled={reviewing===r.id} className={r.correct===0?'review-selected':''} onClick={()=>review(r.id,false)}>Ошибка</button></>:r.success?(r.correct==null?'Нет доступа к результату':r.correct===1?'Верно':'Ошибка'):'Отказ / уточнение'}</td></tr>)}</tbody></table></div></CardBody></Card>
 </>}</section>;
}
