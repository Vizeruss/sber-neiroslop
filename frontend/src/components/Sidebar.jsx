import React from "react";
import { label } from "../lib/labels.js";

export function Sidebar({ state, page, menuOpen, onPage, onNewChat, onSwitchChat, onRenameChat, onDeleteChat }) {
  const currentChat = state.chats.find((chat) => chat.id === state.currentId);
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
          {state.chats.map((chat, index) => (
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
                onClick={() => onRenameChat(index)}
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
        <div className="profile">HR-партнёр · Рабочая область</div>
      </aside>
    </>
  );
}
