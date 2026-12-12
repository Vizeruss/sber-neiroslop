import React, { useEffect, useRef, useState } from "react";
import {
  api,
  createInitialState,
  exportReportCsv,
  exportReportExcel,
  getRequestError,
  saveState,
  uid,
} from "./utils.js";
import { autoMode, Bars, Chart, ReportCard } from "./Results.jsx";
import {
  isProfileRequestCurrent,
  itemsForProfile,
} from "./profileState.mjs";

const suggestions = [
  "Численность персонала",
  "Динамика увольнений",
  "Структура подразделений",
  "Распределение по грейдам",
];
const demoProfiles = [
  ["hr_director", "HR-директор"],
  ["repair_manager", "Руководитель ремонта"],
  ["maintenance_manager", "Руководитель обслуживания"],
];
const sites = ["", "Сибирская угольная компания", "Сибирский металлургический комбинат", "Тагильский металлургический комбинат", "Управляющая компания", "Уральская ремонтная компания", "Уральский горно-обогатительный комбинат"];
const departments = ["", "Автотранспортный цех", "Дирекция по информационным технологиям", "Дирекция по персоналу", "Доменный цех", "Железнодорожный цех", "Конвертерный цех", "Механосборочный цех", "Обогатительная фабрика", "Прокатный цех", "Рельсобалочный цех", "Ремонтно-механический цех", "Рудоуправление", "Управление информационных технологий", "Управление обслуживания оборудования", "Управление по персоналу", "Управление ремонта металлургических агрегатов", "Управление ремонта энергетического оборудования", "Управление экономики и финансов", "Финансовая дирекция", "Центральная заводская лаборатория", "Цех ремонта горно-шахтного оборудования", "Цех ремонта горного оборудования", "Цех ремонта металлургического оборудования", "Цех ремонта энергооборудования", "Шахта «Восточная»", "Шахта «Глубокая»", "Энергетический цех", "Энергомеханическая служба", "Энергоцех", "Юридическая дирекция"];
const months = [
  "Янв",
  "Фев",
  "Мар",
  "Апр",
  "Май",
  "Июн",
  "Июл",
  "Авг",
  "Сен",
  "Окт",
  "Ноя",
  "Дек",
];

function Sidebar({
  chats,
  currentChat,
  page,
  menuOpen,
  profile,
  onProfile,
  onPage,
  onNewChat,
  onSwitchChat,
  onRenameChat,
  onDeleteChat,
}) {
  const nav = [
    ["chat", "Ассистент"],
    ["overview", "Обзор"],
    ["dashboard", "Мой дашборд"],
    ["reports", "Отчёты"],
  ];

  return (
    <>
      {menuOpen && (
        <button
          className="sidebar-backdrop"
          aria-label="Закрыть меню"
          onClick={() => onPage(page)}
        />
      )}
      <aside
        id="primary-sidebar"
        className={`sidebar ${menuOpen ? "sidebar-open" : ""}`}
      >
        <div className="brand">
          <span className="mark" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
          ЕВРАЗ
        </div>
        <button className="new-chat" onClick={onNewChat}>
          ＋ Новый диалог
        </button>
        <nav aria-label="Основная навигация">
          {nav.map(([target, title]) => (
            <button
              key={target}
              className={page === target ? "active" : ""}
              aria-current={page === target ? "page" : undefined}
              onClick={() => onPage(target)}
            >
              {title}
            </button>
          ))}
        </nav>
        <div className="history-label">История диалогов</div>
        <div className="history-list">
          {chats.map((chat) => (
            <div
              className={`history-item ${chat.id === currentChat?.id ? "selected" : ""}`}
              key={chat.id}
            >
              <button
                className="chat-name"
                title={chat.title}
                onClick={() => onSwitchChat(chat.id)}
              >
                {chat.title}
              </button>
              <button
                title="Переименовать"
                aria-label={`Переименовать диалог ${chat.title}`}
                onClick={() => onRenameChat(chat.id)}
              >
                ✎
              </button>
              <button
                title="Удалить"
                aria-label={`Удалить диалог ${chat.title}`}
                onClick={() => onDeleteChat(chat.id)}
              >
                ×
              </button>
            </div>
          ))}
        </div>
        <div className="profile">
          <label className="profile-label" htmlFor="demo-profile">
            Демо-профиль (не авторизация)
          </label>
          <select
            id="demo-profile"
            className="profile-select"
            value={profile}
            onChange={(event) => onProfile(event.target.value)}
          >
            {demoProfiles.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </div>
      </aside>
    </>
  );
}

function ChatView({ chat, busy, onSubmit, onCardProps }) {
  const [question, setQuestion] = useState("");
  const inputRef = useRef(null);
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [chat?.id, chat?.messages.length]);

  const submit = (value = question) => {
    const text = value.trim();
    if (!text || busy) return;
    setQuestion("");
    onSubmit(text);
  };

  return (
    <section className="chat-view">
      <div className="chat-messages">
        {!chat?.messages.length && (
          <h1 className="welcome">Что вы хотите узнать о персонале?</h1>
        )}
        {chat?.messages.map((message, index) => (
          <div className="message-group" key={message.id || `${message.q}-${index}`}>
            <div className="question">{message.q}</div>
            {message.r ? (
              <ReportCard
                report={message.r}
                dashboard={false}
                {...onCardProps(message.r)}
              />
            ) : message.answer ? (
              <div className="panel answer">{message.answer}</div>
            ) : (
              <p
                role="status"
                className={message.pending ? "loading" : "error"}
              >
                {message.pending
                  ? "Обработка запроса…"
                  : message.error || "Запрос не выполнен."}
              </p>
            )}
          </div>
        ))}
        <div ref={endRef} />
      </div>
      {!chat?.messages.length && (
        <div className="suggestions">
          {suggestions.map((suggestion) => (
            <button
              key={suggestion}
              onClick={() => {
                setQuestion(suggestion);
                inputRef.current?.focus();
              }}
            >
              {suggestion}
            </button>
          ))}
        </div>
      )}
      <form
        className="panel composer"
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
      >
        <textarea
          ref={inputRef}
          aria-label="Кадровый вопрос"
          placeholder="Спросите о кадровых данных"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={(event) => {
            if (
              event.key === "Enter" &&
              !event.shiftKey &&
              !event.nativeEvent.isComposing
            ) {
              event.preventDefault();
              submit();
            }
          }}
        />
        <button className="send" type="submit" disabled={busy || !question.trim()}>
          Отправить ↑
        </button>
      </form>
    </section>
  );
}

function Overview({
  year,
  site,
  department,
  profile,
  onFilterChange,
  onInvestigate,
}) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    api(
      `/overview?${new URLSearchParams({
        year,
        site,
        department,
        profile,
      })}`,
    )
      .then((result) => {
        if (active) setData(result);
      })
      .catch((reason) => {
        if (active) setError(reason.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [year, site, department, profile]);

  const top = data?.deviations?.[0];
  const exportOverview = (format) => {
    if (!data) return;
    const report = {
      title: `Обзор персонала ${year}`,
      columns: ["Месяц", "Принято", "Уволено", "Переводы", "Численность"],
      rows: data.trend.map((item) => [
        months[item.month - 1],
        item.hire,
        item.dismissal,
        item.transfer,
        item.headcount,
      ]),
    };
    if (format === "excel") exportReportExcel(report);
    else exportReportCsv(report);
  };
  return (
    <section className="overview">
      <h1>Обзор персонала</h1>
      <div className="filters">
        <label>
          <span className="sr-only">Год</span>
          <select
            value={year}
            onChange={(event) =>
              onFilterChange({ year: Number(event.target.value) })
            }
          >
            {[2026, 2025, 2024, 2023, 2022].map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span className="sr-only">Предприятие</span>
          <select
            value={site}
            onChange={(event) => onFilterChange({ site: event.target.value })}
          >
            {sites.map((value) => (
              <option key={value} value={value}>
                {value || "Все предприятия"}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span className="sr-only">Подразделение</span>
          <select
            value={department}
            onChange={(event) =>
              onFilterChange({ department: event.target.value })
            }
          >
            {departments.map((value) => (
              <option key={value} value={value}>
                {value || "Все подразделения"}
              </option>
            ))}
          </select>
        </label>
      </div>
      {data && !loading && (
        <div className="report-actions overview-export">
          <span className="muted">Выгрузить обзор:</span>
          <button onClick={() => exportOverview("excel")}>Excel</button>
          <button onClick={() => exportOverview("csv")}>CSV</button>
        </div>
      )}
      {loading && <p className="loading">Загрузка обзора…</p>}
      {error && <p className="error">{error}</p>}
      {data && !loading && (
        <>
          <p className="muted">На {data.period_end}</p>
          <div className="stats-grid">
            {[
              ["Численность", data.headcount],
              ["Текучесть кадров", `${data.rate.toFixed(2)}%`],
              ["Принято", data.hire],
              ["Уволено", data.dismissal],
              ["Переводы", data.transfer],
            ].map(([title, value]) => (
              <div className="panel stat-card" key={title}>
                <div className="muted">{title}</div>
                <div className="num">{value}</div>
              </div>
            ))}
          </div>
          <div className="panel">
            <h2>Динамика движения персонала</h2>
            <Chart
              report={{
                columns: ["Месяц", "Принято", "Уволено", "Переводы"],
                rows: data.trend.map((item) => [
                  months[item.month - 1],
                  item.hire,
                  item.dismissal,
                  item.transfer,
                ]),
              }}
            />
          </div>
          {Object.entries(data.groups).map(([group, rows]) => (
            <div className="panel" key={group}>
              <h2>
                {group === "department"
                  ? "Структура персонала"
                  : "Распределение по грейдам"}
              </h2>
              <Bars rows={rows} />
            </div>
          ))}
          <div className="panel">
            <h2>На что обратить внимание</h2>
            {top && top.gap > 0.3 ? (
              <p>
                {top.department}: коэффициент увольнений выше общего на{" "}
                {top.gap.toFixed(2)} п. п.{" "}
                <button onClick={() => onInvestigate(top.department)}>
                  Проанализировать
                </button>
              </p>
            ) : (
              <p>Значительного превышения не выявлено.</p>
            )}
            <p className="muted">
              Все увольнения / средняя численность на конец месяца × 100%.
            </p>
          </div>
        </>
      )}
    </section>
  );
}

function ReportsView({ reports, onCardProps }) {
  const [query, setQuery] = useState("");
  const filtered = [...reports]
    .reverse()
    .filter((report) =>
      `${report.title} ${report.question || ""}`
        .toLowerCase()
        .includes(query.toLowerCase()),
    );

  return (
    <section className="reports">
      <h1>Отчёты</h1>
      <input
        className="search"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="Поиск по отчётам"
        aria-label="Поиск по отчётам"
      />
      {filtered.length ? (
        filtered.map((report, index) => (
          <details
            className="report-row"
            key={`${report.created || report.title}-${index}`}
          >
            <summary>
              {report.question || report.title}
              <span className="muted">
                {report.created
                  ? new Date(report.created).toLocaleDateString("ru-RU")
                  : ""}
              </span>
            </summary>
            <ReportCard
              report={report}
              dashboard={false}
              {...onCardProps(report)}
            />
          </details>
        ))
      ) : (
        <p className="muted">Пока нет результатов.</p>
      )}
    </section>
  );
}

function Dashboard({ pins, status, onRefreshAll, onCardProps }) {
  return (
    <section>
      <h1>Мой дашборд</h1>
      {pins.length > 0 && (
        <div className="dashboard-toolbar">
          <button onClick={onRefreshAll}>Обновить все показатели</button>
          {status && <span className="muted">{status}</span>}
        </div>
      )}
      {pins.length ? (
        <div className="dashboard-grid">
          {pins.map((report, index) => (
            <ReportCard
              key={`${report.created || report.title}-${index}`}
              report={report}
              dashboard
              {...onCardProps(report)}
            />
          ))}
        </div>
      ) : (
        <p className="muted">Пока нет результатов.</p>
      )}
    </section>
  );
}

export default function App() {
  const [state, setState] = useState(createInitialState);
  const [page, setPage] = useState("chat");
  const [filters, setFilters] = useState({
    year: 2026,
    site: "",
    department: "",
  });
  const [busy, setBusy] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [profile, setProfile] = useState("hr_director");
  const profileRef = useRef(profile);
  const [refreshStatus, setRefreshStatus] = useState("");
  const profileChats = itemsForProfile(state.chats, profile);
  const profileReports = itemsForProfile(state.reports, profile);
  const profilePins = itemsForProfile(state.pins, profile);
  const currentChat =
    profileChats.find((chat) => chat.id === state.currentId) ||
    profileChats[0];

  useEffect(() => {
    saveState(state);
  }, [state]);

  useEffect(() => {
    if (!menuOpen) return undefined;
    const closeOnEscape = (event) => {
      if (event.key === "Escape") setMenuOpen(false);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [menuOpen]);

  const changePage = (nextPage) => {
    setPage(nextPage);
    setMenuOpen(false);
  };

  const changeProfile = (nextProfile) => {
    profileRef.current = nextProfile;
    setProfile(nextProfile);
  };

  const newChat = () => {
    if (!currentChat?.messages.length) {
      changePage("chat");
      return;
    }
    const chat = {
      id: uid(),
      title: "Новый диалог",
      profile,
      messages: [],
    };
    setState((previous) => ({
      ...previous,
      chats: [chat, ...previous.chats],
      currentId: chat.id,
    }));
    changePage("chat");
  };

  const switchChat = (id) => {
    setState((previous) => ({ ...previous, currentId: id }));
    changePage("chat");
  };

  const renameChat = (id) => {
    const chat = state.chats.find((item) => item.id === id);
    if (!chat) return;
    const title = window.prompt("Название диалога", chat.title);
    if (title?.trim()) {
      setState((previous) => ({
        ...previous,
        chats: previous.chats.map((item) =>
          item.id === chat.id
            ? { ...item, title: title.trim().slice(0, 100) }
            : item,
        ),
      }));
    }
  };

  const deleteChat = (id) => {
    if (!window.confirm("Удалить диалог? Отчёты останутся.")) return;
    setState((previous) => {
      const remaining = previous.chats.filter((chat) => chat.id !== id);
      let scopedChats = itemsForProfile(remaining, profile);
      if (!scopedChats.length) {
        const newChat = {
          id: uid(),
          title: "Новый диалог",
          profile,
          messages: [],
        };
        remaining.push(newChat);
        scopedChats = [newChat];
      }
      return {
        ...previous,
        chats: remaining,
        currentId:
          previous.currentId === id
            ? scopedChats[0].id
            : previous.currentId,
      };
    });
  };

  const submitQuestion = async (question) => {
    if (busy || !question.trim() || !currentChat) return;
    const text = question.trim();
    const requestProfile = profile;
    const chatId = currentChat.id;
    const messageId = uid();
    const history = currentChat.messages
      .filter((message) => message.r || message.answer)
      .slice(-20)
      .map((message) =>
        JSON.stringify({
          question: message.q,
          answer: message.answer,
          sql: message.r?.sql,
          parameters: message.r?.parameters,
          title: message.r?.title,
          format: message.r?.format || message.r?.mode,
          metric_spec: message.r?.metric_spec,
          result_members: message.r?.result_members,
        }),
      );

    setBusy(true);
    setState((previous) => ({
      ...previous,
      chats: previous.chats.map((chat) =>
        chat.id === chatId
          ? {
              ...chat,
              title: chat.messages.length ? chat.title : text.slice(0, 55),
              messages: [
                ...chat.messages,
                { id: messageId, q: text, pending: true },
              ],
            }
          : chat,
      ),
    }));

    try {
      const response = await api("/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: text,
          history,
          profile: requestProfile,
        }),
      });
      if (
        !isProfileRequestCurrent(requestProfile, profileRef.current)
      ) {
        return;
      }
      if (response.answer || response.clarification) {
        const answer = response.answer || response.clarification;
        setState((previous) => ({
          ...previous,
          chats: previous.chats.map((chat) =>
            chat.id === chatId
              ? {
                  ...chat,
                  messages: chat.messages.map((message) =>
                    message.id === messageId
                      ? { ...message, answer, pending: false }
                      : message,
                  ),
                }
              : chat,
          ),
        }));
      } else {
        const report = {
          ...response,
          profile: requestProfile,
          mode: ["text", "chart", "table"].includes(response.format)
            ? response.format
            : autoMode(response),
          title:
            response.mode_source === "template"
              ? `Резервный режим · ${response.title}`
              : response.title,
          question: text,
          created: new Date().toISOString(),
        };
        setState((previous) => ({
          ...previous,
          reports: [...previous.reports, report],
          chats: previous.chats.map((chat) =>
            chat.id === chatId
              ? {
                  ...chat,
                  messages: chat.messages.map((message) =>
                    message.id === messageId
                      ? { ...message, r: report, pending: false }
                      : message,
                  ),
                }
              : chat,
          ),
        }));
      }
    } catch (error) {
      if (
        !isProfileRequestCurrent(requestProfile, profileRef.current)
      ) {
        return;
      }
      setState((previous) => ({
        ...previous,
        chats: previous.chats.map((chat) =>
          chat.id === chatId
            ? {
                ...chat,
                messages: chat.messages.map((message) =>
                  message.id === messageId
                    ? {
                        ...message,
                        pending: false,
                        error: getRequestError(error),
                      }
                    : message,
                ),
              }
            : chat,
        ),
      }));
    } finally {
      setBusy(false);
    }
  };

  const replaceReport = (target, changes) => {
    const updated = { ...target, ...changes };
    setState((previous) => ({
      ...previous,
      reports: previous.reports.map((report) =>
        report === target ? updated : report,
      ),
      pins: previous.pins.map((report) =>
        report === target ? updated : report,
      ),
      chats: previous.chats.map((chat) => ({
        ...chat,
        messages: chat.messages.map((message) =>
          message.r === target ? { ...message, r: updated } : message,
        ),
      })),
    }));
    return updated;
  };

  const togglePin = (report) => {
    setState((previous) => ({
      ...previous,
      pins: previous.pins.includes(report)
        ? previous.pins.filter((item) => item !== report)
        : [...previous.pins, report],
    }));
  };

  const movePin = (report, direction) => {
    setState((previous) => {
      const scopedPins = itemsForProfile(previous.pins, profile);
      const index = scopedPins.indexOf(report);
      const nextIndex = index + direction;
      if (
        index < 0 ||
        nextIndex < 0 ||
        nextIndex >= scopedPins.length
      ) {
        return previous;
      }
      const pins = [...previous.pins];
      const currentIndex = pins.indexOf(report);
      const nextReport = scopedPins[nextIndex];
      const nextReportIndex = pins.indexOf(nextReport);
      [pins[currentIndex], pins[nextReportIndex]] = [
        pins[nextReportIndex],
        pins[currentIndex],
      ];
      return { ...previous, pins };
    });
  };

  const refreshReport = async (report, quiet = false) => {
    const requestProfile = report.profile || "hr_director";
    try {
      const refreshed = await api("/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sql: report.sql,
          metric_spec: report.metric_spec,
          parameters: report.parameters,
          profile: requestProfile,
        }),
      });
      if (
        !isProfileRequestCurrent(requestProfile, profileRef.current)
      ) {
        return false;
      }
      replaceReport(report, {
        ...refreshed,
        refreshed: new Date().toISOString(),
      });
      return true;
    } catch {
      if (
        !isProfileRequestCurrent(requestProfile, profileRef.current)
      ) {
        return false;
      }
      if (!quiet) {
        window.alert("Не удалось обновить показатель. Предыдущий результат сохранён.");
      }
      return false;
    }
  };

  const refreshAll = async () => {
    const snapshot = [...profilePins];
    const results = [];
    for (const report of snapshot) {
      results.push(await refreshReport(report, true));
    }
    setRefreshStatus(
      `Обновлено: ${results.filter(Boolean).length} из ${results.length}`,
    );
  };

  const cardProps = (report, dashboard = false) => ({
    pinned: state.pins.includes(report),
    onMode: (target, mode) => replaceReport(target, { mode }),
    onTogglePin: (target) => togglePin(target),
    onRefresh: (target) => refreshReport(target),
    onMove: (target, direction) => movePin(target, direction),
    dashboard,
  });

  const investigate = (department) => {
    const question = `Проанализируй увольнения в подразделении ${department} за ${filters.year} год, предприятие: ${filters.site || "все предприятия"}`;
    changePage("chat");
    submitQuestion(question);
  };

  return (
    <div className={`app-shell ${menuOpen ? "menu-open" : ""}`}>
      <Sidebar
        chats={profileChats}
        currentChat={currentChat}
        page={page}
        menuOpen={menuOpen}
        profile={profile}
        onProfile={changeProfile}
        onPage={changePage}
        onNewChat={newChat}
        onSwitchChat={switchChat}
        onRenameChat={renameChat}
        onDeleteChat={deleteChat}
      />
      <main className="main">
        <header className="topbar">
          <button
            className="menu-button"
            aria-label={menuOpen ? "Закрыть меню" : "Открыть меню"}
            aria-expanded={menuOpen}
            aria-controls="primary-sidebar"
            onClick={() => setMenuOpen((open) => !open)}
          >
            ☰
          </button>
          <span>HR Analytics</span>
          <small className="muted">· Синтетические данные</small>
        </header>
        <div className={`content content-${page}`}>
          {page === "chat" && (
            <ChatView
              chat={currentChat}
              busy={busy}
              onSubmit={submitQuestion}
              onCardProps={(report) => cardProps(report)}
            />
          )}
          {page === "overview" && (
            <Overview
              {...filters}
              profile={profile}
              onFilterChange={(changes) =>
                setFilters((previous) => ({ ...previous, ...changes }))
              }
              onInvestigate={investigate}
            />
          )}
          {page === "dashboard" && (
            <Dashboard
              pins={profilePins}
              status={refreshStatus}
              onRefreshAll={refreshAll}
              onCardProps={(report) => cardProps(report, true)}
            />
          )}
          {page === "reports" && (
            <ReportsView
              reports={profileReports}
              onCardProps={(report) => cardProps(report)}
            />
          )}
        </div>
      </main>
    </div>
  );
}
