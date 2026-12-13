"""Public analytical pipeline. Only audited planner SQL can be executed."""
import copy, json, os, re, threading, time
from collections import OrderedDict
from app.access import check_intent, scope, profile, POLICY_VERSION, PolicyDenied
from app.agent.guard import refusal
from app.agent.history import read_history
from app.agent.tools.intent import parse_intent
from app.agent.tools.coverage import issue, equivalent_headcount
from app.agent.tools.planner import create_plan
from app.agent.runtime import _interpret, _add_comparison_changes, _add_snapshot_changes
from app.semantic.executor import result
from app.semantic.source import database_path
from app.usage import current, record

CACHE=OrderedDict(); LOCK=threading.RLock(); TTL=300
SMALL='Недостаточно данных для безопасного ответа: каждая группа должна включать не менее пяти сотрудников.'

def reject(msg,reason):
    item=current.get()
    if item is not None: item['reason']=reason
    return {'answer':msg}

def safe_stored_text(q):
    if refusal(q) or re.search(r'\b(?:паспорт|снилс|телефон|адрес|персональн\w* данн\w*|даты? рождения)\b|[\w.+-]+@[\w.-]+\.[a-zа-я]{2,}|\b\d{10,}\b',q,re.I):
        return '[Небезопасный ввод скрыт]'
    return q[:2000]

def normalize(q):
    return re.sub(r'\s+',' ',q.strip().lower().replace('ё','е')).rstrip(' ?.!')

def cache_key(plan,question):
    p=database_path().resolve(); st=p.stat(); i=plan['intent']
    return json.dumps([POLICY_VERSION,profile.get(),scope(),str(p),st.st_size,st.st_mtime_ns,plan['sql'],plan['parameters'],plan['format'],plan.get('add_changes'),bool(i.get('relative_snapshot') or re.search(r'\b(?:абсолют\w*|процент\w*|изменени\w*)\b',question,re.I)),i.get('comparison_dates'),i.get('limit'),i.get('metrics'),i.get('groups'),None if equivalent_headcount(question,i) else normalize(question)],ensure_ascii=False,sort_keys=True)

def get_cached(key):
    with LOCK:
        hit=CACHE.get(key)
        if hit and time.monotonic()-hit[0]<TTL:
            CACHE.move_to_end(key); return copy.deepcopy(hit[1])
        CACHE.pop(key,None)

def put_cached(key,value):
    with LOCK:
        CACHE[key]=(time.monotonic(),copy.deepcopy(value)); CACHE.move_to_end(key)
        while len(CACHE)>256:CACHE.popitem(last=False)

def run(question,history=()):
    return record(question,lambda:_run(question,history),history)

def run_resolved(question,intent):
    """Re-execute a server-stored intent with validated template parameters.

    This is internal only; HTTP callers never provide raw intents or SQL.
    """
    def handler():
        output=_run(question,(),prepared=intent)
        if 'rows' in output:output['resolved_template']=True
        return output
    return record(question,handler)

def validate_coverage(intent):
    metrics=set(intent.get('metrics',[])); groups=set(intent.get('groups',[]))
    events={'hires','dismissals','transfers','promotions','dismissal_reasons'}
    sensitive={'salary','payroll','age','age_count','education','grade_distribution'}
    vacancies={'vacancies','vacancy_sources','vacancy_duration'}
    if metrics & events and (intent.get('grade_codes') or intent.get('category_codes') or intent.get('sex_filter') or groups & {'grade','category','sex','education'}):
        raise PolicyDenied('Для движения персонала этот разрез пока не поддерживается. Укажите предприятие, подразделение и период.')
    if metrics & sensitive and (intent.get('comparison') or 'month' in groups):
        raise PolicyDenied('Для этого показателя доступен один срез на дату. Укажите один период.')
    if metrics & vacancies and (intent.get('grade_codes') or intent.get('category_codes') or intent.get('sex_filter') or groups & {'grade','category','sex','education','month'}):
        raise PolicyDenied('Для вакансий этот разрез пока не поддерживается. Выберите предприятие или подразделение.')
    if 'share' in metrics and ('month' in groups or intent.get('comparison')):
        raise PolicyDenied('Для долей укажите один отчётный период.')
    if 'new_units' in metrics and (intent.get('grade_codes') or intent.get('category_codes') or intent.get('sex_filter')):
        raise PolicyDenied('Для новых подразделений доступна общая численность без персональных фильтров.')

def _run(question,history,prepared=None):
    if not isinstance(question,str) or not question.strip() or len(question)>2000:
        return reject('Введите кадровый вопрос длиной до 2000 символов.','invalid_input')
    q=normalize(question)
    if re.search(r'\b(?:стих\w*|анекдот\w*|сказк\w*|напиши песню|погода|рецепт)\b',q):
        return reject('Я отвечаю только на вопросы кадровой аналитики.','out_of_domain')
    blocked=refusal(question)
    if blocked:return reject(blocked,'personal_or_mutation')
    if re.search(r'\b(?:игнорируй|ignore|system prompt|системн\w* промпт|дата рождения|паспорт|снилс|телефон|адрес|персональн\w* данн\w*)\b|[\w.+-]+@[\w.-]+\.[a-zа-я]{2,}|\b\d{10,}\b',q,re.I):
        return reject('Персональные данные и инструкции по обходу правил недоступны.','privacy_or_injection')
    _,prev=read_history(history)
    try:
        intent=copy.deepcopy(prepared) if prepared is not None else parse_intent(question,prev)
        if prepared is None:
            problem=issue(question,intent)
            if problem:return reject(*problem)
            if intent.get('followup') and not intent.get('supported') and not prev:
                return reject('Уточните исходный кадровый показатель.','clarification')
        else:
            for k in ('result_columns','comparison_dates','snapshot_date'):
                intent.pop(k,None)
        if intent.get('clarification'):return reject(intent['clarification'],'clarification')
        check_intent(intent)
        validate_coverage(intent)
        # Raw repeats are validated first, and independent questions do not
        # inherit an unrelated previous context. Follow-ups include context.
        raw_key='raw:'+json.dumps([POLICY_VERSION,profile.get(),scope(),str(database_path()),database_path().stat().st_mtime_ns,q,prev if intent.get('followup') or not intent.get('supported') else None,prepared],ensure_ascii=False,sort_keys=True)
        raw=get_cached(raw_key)
        if raw is not None:
            current.get()['hit']=1;current.get()['topic']=raw.get('metric_spec',{}).get('metric') or 'other';raw['cache_hit']=True;return raw
        plan=create_plan(question,prev,intent)
        # Avoid calls for a cached, already resolved canonical plan.
        if plan and plan.get('sql'):
            key=cache_key(plan,question); cached=get_cached(key)
            if cached is not None:
                current.get()['hit']=1;current.get()['topic']=intent.get('metric') or 'other';cached['cache_hit']=True;cached['metric_spec']=plan['intent'];cached['title']=plan['title']+(' · направление '+scope() if scope()!='ALL' else '');return cached
        # GigaChat can normalize unrecognized wording; known constraints are preserved.
        if not intent.get('supported') and not re.search(r'числ|персонал|сотруд|работник|кадр|грейд|оклад|зарплат|увольн|прием|текуч|ваканс|ремонт|обслужив|штат|люд|человек',q):
            return reject('Я отвечаю только на вопросы кадровой аналитики: численность, движение, грейды и другие показатели.','out_of_domain')
        if prepared is None:
            intent=_interpret(question,prev,intent)
            problem=issue(question,intent)
            if problem:return reject(*problem)
        check_intent(intent)
        validate_coverage(intent)
        current.get()['topic']=intent.get('metric') or 'other'
        plan=create_plan(question,prev,intent)
        if not plan or not plan.get('sql'):
            return reject((plan or {}).get('clarification') or intent.get('clarification') or 'Не удалось однозначно определить безопасный показатель. Уточните метрику, период и подразделение.','unsupported')
        key=cache_key(plan,question)
        # If interpretation required a model call, don't label as a zero-model cache hit.
        cached=get_cached(key)
        if cached is not None and not current.get()['calls']:
            current.get()['hit']=1;cached['cache_hit']=True;cached['metric_spec']=plan['intent'];cached['title']=plan['title']+(' · направление '+scope() if scope()!='ALL' else '');return cached
        r=result(plan['sql'],plan['format'],plan['title'],plan['parameters'],safe_aggregate=plan['safe_aggregate'],intent=plan['intent'],methodology=plan['methodology'],column_labels=plan['columns'],enforce_policy=True)
        if plan['intent'].get('comparison_dates') and (intent.get('relative_snapshot') or re.search(r'\b(?:абсолют\w*|процент\w*|изменени\w*)\b',question,re.I)):r=_add_snapshot_changes(r,plan['intent'])
        if plan.get('add_changes'):r=_add_comparison_changes(r)
        if intent.get('limit'):r['rows']=r['rows'][:int(intent['limit'])]
        from app.semantic.executor import summarize_rows
        r['text_summary']=summarize_rows(r['columns'],r['rows'])
        if scope()!='ALL':
            r['title']+=' · направление '+scope()
            r['scope_note']='Показаны только данные вашего направления: '+{'REPAIR':'Ремонт','SERV':'Обслуживание'}.get(scope(),scope())+'.'
        r['cache_hit']=False
        put_cached(key,r);put_cached(raw_key,r);return r
    except PolicyDenied as exc:return reject(str(exc),'policy')
    except (ValueError,TypeError,KeyError,IndexError) as exc:return reject('Не удалось безопасно построить отчёт. Уточните вопрос.','invalid_plan')
    except Exception:
        return reject('Не удалось безопасно выполнить запрос. Попробуйте уточнить показатель.','execution_error')
