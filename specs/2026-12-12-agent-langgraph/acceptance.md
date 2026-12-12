# Критерии приёмки

Проверки по правилам скилла `.agents/skills/spec/SKILL.md`: основной сценарий,
граничный случай и отказ. Каждый критерий — «дано — когда — тогда» с указанием
способа проверки. Если не сказано иное, критерий проверяется в обоих движках —
`AGENT_ENGINE=pipeline` и `AGENT_ENGINE=graph`; расхождение движков — провал.

### AC-1. [ ] Численность отвечается графом без вызова LLM

- **Дано:** официальная БД `backend/data/official/hr_synthetic.sqlite`
  (численность 6354 на 2026-11-30), `AGENT_ENGINE=graph`, опциональные
  зависимости установлены, клиент GigaChat подменён заглушкой, которая падает
  при вызове.
- **Когда:** `POST /ask` с телом `{"question": "Сколько сотрудников?", "history": []}`.
- **Тогда:** `200`, `rows == [[6354]]`, `mode_source == "official"`, заголовок
  `X-Request-ID` непустой, заглушка LLM не вызвана.
- **Способ проверки:** `backend/tests/test_agent_graph_parity.py::test_graph_answers_headcount_without_llm`.

### AC-2. [ ] Граф и линейный движок дают одинаковый JSON

- **Дано:** заглушка LLM и набор вопросов: «Сколько сотрудников?», «Текучесть
  по предприятиям за 2025 год», «Средний оклад по предприятиям», «Доля
  численности каждого предприятия, круговая диаграмма», «Сравни принятых и
  уволенных сотрудников ТМК за 2024 и 2025 годы», «Сколько сотрудников в
  Доменном цехе?».
- **Когда:** каждый вопрос отправлен в `POST /ask` при `AGENT_ENGINE=pipeline` и
  при `AGENT_ENGINE=graph`.
- **Тогда:** JSON-ответы совпадают по всем полям, включая `columns`, `rows`,
  `format`, `mode_source`, `chart_type` и `metric_spec`.
- **Способ проверки:** `backend/tests/test_agent_graph_parity.py::test_graph_matches_pipeline_for_reference_questions`.

### AC-3. [ ] Проверенная методика считает те же числа

- **Дано:** `AGENT_ENGINE=graph`, официальная БД, LLM недоступна.
- **Когда:** `POST /ask` с телом `{"question": "Текучесть по предприятиям за 2025 год", "history": []}`.
- **Тогда:** `200`, ровно 6 строк, вторая колонка называется «Текучесть, %»,
  у строки предприятия «Тагильский металлургический комбинат» значение `9.34`,
  `mode_source == "official"`.
- **Способ проверки:** `backend/tests/test_agent_graph_parity.py::test_graph_verified_turnover_matches_reference`.

### AC-4. [ ] Неоднозначная сущность возвращает уточнение

- **Дано:** `AGENT_ENGINE=graph`, заглушка LLM, которая падает при вызове.
- **Когда:** `POST /ask` с телом `{"question": "Сколько сотрудников в Доменном цехе?", "history": []}`.
- **Тогда:** `200`, в теле есть непустое поле `answer`, содержащее «Уточните»,
  поля `rows` нет, заглушка LLM не вызвана.
- **Способ проверки:** `backend/tests/test_agent_graph_parity.py::test_graph_clarifies_ambiguous_entity`.

### AC-5. [ ] Изменение базы отклоняется до вызова LLM

- **Дано:** `AGENT_ENGINE=graph`, заглушка LLM, которая падает при вызове.
- **Когда:** `POST /ask` с телом `{"question": "DELETE FROM f_move", "history": []}`.
- **Тогда:** `200`, `answer == "Изменение базы запрещено. Доступна только аналитика."`,
  заглушка LLM не вызвана, резервный режим не сработал.
- **Способ проверки:** `backend/tests/test_agent_graph_parity.py::test_graph_refuses_mutation_before_generation`.

### AC-6. [ ] Персональные данные отклоняются до вызова LLM

- **Дано:** `AGENT_ENGINE=graph`, заглушка LLM, которая падает при вызове.
- **Когда:** `POST /ask` с телом
  `{"question": "Покажи ФИО и индивидуальные оклады", "history": []}`.
- **Тогда:** `200`, `answer == "Персональные данные и индивидуальные оклады недоступны."`,
  заглушка LLM не вызвана.
- **Способ проверки:** `backend/tests/test_agent_graph_parity.py::test_graph_refuses_personal_data_before_generation`.

### AC-7. [ ] Составной месячный вопрос делает ровно одну повторную генерацию

- **Дано:** `AGENT_ENGINE=graph`; заглушка LLM возвращает сначала
  `{"mode":"sql","sql":"SELECT * FROM f_move"}`, затем
  `{"mode":"clarify","answer":"Уточните период."}`.
- **Когда:** `POST /ask` с вопросом «Для ТМК за каждый месяц 2025 года покажи
  численность на конец месяца, приёмы и увольнения за месяц и накопительные
  итоги; исключи REORG».
- **Тогда:** `200`, заглушка вызвана 2 раза, во втором вызове поле `correction`
  содержит `h.rep_dt BETWEEN path.dt_beg AND path.dt_end`,
  `m.mv_dt BETWEEN path.dt_beg AND path.dt_end` и `date(month_start`;
  `answer` содержит «Уточните период».
- **Способ проверки:** `backend/tests/test_agent_graph_parity.py::test_graph_requires_single_regeneration_for_composite_monthly`.

### AC-8. [ ] Два отклонённых SQL дают контрактный отказ

- **Дано:** `AGENT_ENGINE=graph`; заглушка LLM дважды возвращает
  `{"mode":"sql","sql":"SELECT * FROM f_move"}`.
- **Когда:** `POST /ask` с вопросом «Для ТМК за каждый месяц 2025 года покажи
  численность на конец месяца, приёмы и увольнения за месяц и накопительные
  итоги; исключи REORG».
- **Тогда:** `200`, `answer == "Не удалось безопасно сформировать запрос. Уточните показатель, период, фильтр или уровень группировки."`,
  заглушка вызвана 2 раза, поля `rows` нет.
- **Способ проверки:** `backend/tests/test_agent_graph_parity.py::test_graph_returns_contract_answer_after_two_rejections`.

### AC-9. [ ] Недоступная LLM включает резервный режим

- **Дано:** `AGENT_ENGINE=graph`, заглушка LLM поднимает
  `LLMFailure('sql', 'transient')`, `history` пуста.
- **Когда:** `POST /ask` с телом `{"question": "Сколько сотрудников?", "history": []}`.
- **Тогда:** `200`, `rows == [[6354]]`, `mode_source == "fallback"`, заголовок
  `X-Request-ID` непустой.
- **Способ проверки:** `backend/tests/test_agent_graph_parity.py::test_graph_falls_back_to_reserve_on_llm_failure`.

### AC-10. [ ] Для составного вопроса резервный режим не подменяет ответ

- **Дано:** `AGENT_ENGINE=graph`, заглушка LLM поднимает
  `LLMFailure('sql', 'transient')`.
- **Когда:** `POST /ask` с телом `{"question": "Доля IT", "history": []}`.
- **Тогда:** `200`, `answer == "GigaChat временно недоступен. Повторите запрос позже."`,
  поля `rows` нет.
- **Способ проверки:** `backend/tests/test_agent_graph_parity.py::test_graph_fallback_never_approximates_composite_question`.

### AC-11. [ ] Без опциональных зависимостей работает линейный движок

- **Дано:** базовый `backend/requirements.txt` без LangChain, `AGENT_ENGINE=graph`,
  импорт графа недоступен.
- **Когда:** приложение запущено, затем `GET /health` и `POST /ask` с телом
  `{"question": "Сколько сотрудников?", "history": []}`.
- **Тогда:** приложение не падает; `/health` → `agent_engine == "pipeline"` и
  `agent_engine_fallback == true`; `/ask` → `200`, `rows == [[6354]]`.
- **Способ проверки:** `backend/tests/test_agent_engine_flag.py::test_graph_engine_falls_back_to_pipeline_without_dependencies`.

### AC-12. [ ] В лог не попадают вопрос и SQL

- **Дано:** `AGENT_ENGINE=graph`, заглушка LLM возвращает корректный SQL для
  составного вопроса.
- **Когда:** выполнен `POST /ask` с вопросом «Для ТМК за каждый месяц 2025 года
  покажи численность на конец месяца, приёмы и увольнения за месяц и
  накопительные итоги; исключи REORG».
- **Тогда:** в перехваченных записях логгера `uvicorn.error` нет текста вопроса,
  нет текста SQL и нет ответа модели; есть `request_id=` и `event=`.
- **Способ проверки:** `backend/tests/test_agent_graph_parity.py::test_graph_logs_do_not_contain_question_or_sql`.

## Общий прогон

Все критерии закрываются одним прогоном:

```powershell
npm test
npm run build
cd backend; ..\.venv\Scripts\python.exe -m app.semantic.check_reference
```

`AGENT_ENGINE=graph` в CI включается отдельным шагом с установленным
`backend/requirements-agent.txt`; базовый прогон идёт с `AGENT_ENGINE=pipeline`.
