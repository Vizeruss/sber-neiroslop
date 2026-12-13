import React, { useEffect, useState } from "react";
import { api } from "../lib/api.js";
import "./HistorySearch.css";
import {
  Button,
  DashboardIcon,
  FileIcon,
  GridIcon,
  IconButton,
  MessageIcon,
  PlusIcon,
  SearchIcon,
  CloseIcon,
  Tooltip,
  TrashIcon,
} from "../ui/index.js";

const nav = [
  ["chat", "Ассистент", MessageIcon],
  ["overview", "Обзор", GridIcon],
  ["dashboard", "Мой дашборд", DashboardIcon],
  ["reports", "Отчёты", FileIcon],
  ["favorites", "Избранное", FileIcon],
  ["usage", "Продуктовый дашборд", DashboardIcon],
];

export function Sidebar({
  state,
  role,
  page,
  menuOpen,
  onPage,
  onNewChat,
  onSwitchChat,
  onDeleteChat,
}) {
  const currentChat = state.chats.find((chat) => chat.id === state.currentId);
  const [query, setQuery] = useState("");
  const [retry, setRetry] = useState(0);
  const [search, setSearch] = useState({ query: "", role: "", status: "idle", matches: [] });
  const term = query.trim();
  // Refetch after questions are saved or dialogs are added/deleted. Do not fetch
  // every dialog's messages or overwrite the normal chat loading state.
  useEffect(() => {
    if (!term) return;
    const controller = new AbortController();
    let active = true;
    const timer = setTimeout(async () => {
      try {
        const matches = await api(`/prod/dialogs/search?q=${encodeURIComponent(term)}`, { signal: controller.signal });
        if (!Array.isArray(matches)) throw new Error("Invalid search response");
        if (active) setSearch({ query: term, role, status: "done", matches });
      } catch (error) {
        if (active && !controller.signal.aborted) setSearch({ query: term, role, status: "error", matches: [] });
      }
    }, 250);
    return () => {
      active = false;
      clearTimeout(timer);
      controller.abort();
    };
  }, [term, role, state.chats, retry]);
  const currentSearch = search.query === term && search.role === role;
  const status = currentSearch ? search.status : "loading";
  const snippets = new Map(currentSearch && status === "done" ? search.matches.map(match => [match.id, match.snippet]) : []);
  const visibleChats = term ? state.chats.filter(chat => snippets.has(chat.id)) : state.chats;
  const changeQuery = (value) => {
    setQuery(value);
    if (value.trim() !== term) setSearch({ query: "", role: "", status: "idle", matches: [] });
  };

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
        <Button
          className="sidebar__new"
          variant="primary"
          icon={<PlusIcon size={16} />}
          onClick={() => { changeQuery(""); onNewChat(); }}
        >
          Новый диалог
        </Button>
        <div className="sidebar__section">
          <div className="sidebar__label">Разделы</div>
          <nav className="sidebar__nav" aria-label="Основная навигация">
            {nav.filter(([target])=>target!=="usage" || role==="hr_director").map(([target, title, Icon]) => (
              <button
                key={target}
                className="sidebar__nav-item"
                aria-current={page === target ? "page" : undefined}
                onClick={() => onPage(target)}
              >
                <span className="sidebar__nav-icon">
                  <Icon size={17} />
                </span>
                {title}
              </button>
            ))}
          </nav>
        </div>
        <div className="sidebar__section">
          <div className="sidebar__label">История диалогов</div>
          <div className="history-search">
            <SearchIcon size={16} className="history-search__icon" />
            <input
              type="search"
              aria-label="Поиск по истории диалогов"
              placeholder="Поиск диалогов"
              value={query}
              maxLength={200}
              onChange={event => changeQuery(event.target.value)}
              onKeyDown={event => { if (event.key === "Escape" && query) { event.stopPropagation(); changeQuery(""); } }}
            />
            {query && <IconButton label="Очистить поиск" size="sm" className="history-search__clear" onClick={() => changeQuery("")}><CloseIcon size={14} /></IconButton>}
          </div>
          {term && <div className="history-search__status" role="status" aria-live="polite">
            {status === "loading" ? "Поиск…" : status === "error" ? <span>Не удалось выполнить поиск. <button type="button" onClick={() => { setSearch({ query: "", role: "", status: "idle", matches: [] }); setRetry(value => value + 1); }}>Повторить</button></span> : visibleChats.length ? `Найдено: ${visibleChats.length}` : "Ничего не найдено"}
          </div>}
          <div className="history-list">
            {visibleChats.map((chat) => (
              <div
                className={`history-item ${chat.id === currentChat?.id ? "selected" : ""}`}
                key={chat.id}
              >
                <button
                  className="history-item__title"
                  title={chat.title}
                  onClick={() => onSwitchChat(chat.id)}
                >
                  <span className="history-item__name">{chat.title}</span>
                  {term && snippets.get(chat.id) && <span className="history-item__match">{snippets.get(chat.id)}</span>}
                </button>
                <div className="history-item__actions">
                  <Tooltip label="Удалить диалог">
                    <IconButton
                      label="Удалить диалог"
                      size="sm"
                      onClick={() => onDeleteChat(chat.id)}
                    >
                      <TrashIcon size={14} />
                    </IconButton>
                  </Tooltip>
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="sidebar__footer">{role==="manager"?"Руководитель направления":"HR-директор"} · Рабочая область</div>
      </aside>
    </>
  );
}
