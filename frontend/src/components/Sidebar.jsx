import React from "react";
import {
  Button,
  DashboardIcon,
  FileIcon,
  GridIcon,
  IconButton,
  MessageIcon,
  PlusIcon,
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
          onClick={onNewChat}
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
          <div className="history-list">
            {state.chats.map((chat) => (
              <div
                className={`history-item ${chat.id === currentChat?.id ? "selected" : ""}`}
                key={chat.id}
              >
                <button
                  className="history-item__title"
                  title={chat.title}
                  onClick={() => onSwitchChat(chat.id)}
                >
                  {chat.title}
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
        <div className="sidebar__footer">{role==="manager"?"Руководитель направления":role==="admin"?"Администратор":"HR-директор"} · Рабочая область</div>
      </aside>
    </>
  );
}
