import React, { useEffect, useRef, useState } from "react";
import { api, getRequestError } from "./lib/api.js";
import { createInitialState, saveState, uid } from "./lib/state.js";
import { autoMode } from "./Results.jsx";
import { Sidebar } from "./components/Sidebar.jsx";
import { ChatView } from "./components/ChatView.jsx";
import { Overview } from "./components/Overview.jsx";
import { ReportsView } from "./components/ReportsView.jsx";
import { Dashboard } from "./components/Dashboard.jsx";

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
  const [refreshStatus, setRefreshStatus] = useState("");
  const currentChat = state.chats.find(
    (chat) => chat.id === state.currentId,
  );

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

  const newChat = () => {
    if (!currentChat?.messages.length) {
      changePage("chat");
      return;
    }
    const chat = { id: uid(), title: "Новый диалог", messages: [] };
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

  const renameChat = (index) => {
    const chat = state.chats[index];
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
      const chats = previous.chats.filter((chat) => chat.id !== id);
      const nextChats = chats.length
        ? chats
        : [{ id: uid(), title: "Новый диалог", messages: [] }];
      return {
        ...previous,
        chats: nextChats,
        currentId:
          previous.currentId === id ? nextChats[0].id : previous.currentId,
      };
    });
  };

  const submitQuestion = async (question) => {
    if (busy || !question.trim() || !currentChat) return;
    const text = question.trim();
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
        body: JSON.stringify({ question: text, history }),
      });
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
      const index = previous.pins.indexOf(report);
      const nextIndex = index + direction;
      if (index < 0 || nextIndex < 0 || nextIndex >= previous.pins.length) {
        return previous;
      }
      const pins = [...previous.pins];
      [pins[index], pins[nextIndex]] = [pins[nextIndex], pins[index]];
      return { ...previous, pins };
    });
  };

  const refreshReport = async (report, quiet = false) => {
    try {
      const refreshed = await api("/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sql: report.sql,
          metric_spec: report.metric_spec,
          parameters: report.parameters,
        }),
      });
      replaceReport(report, {
        ...refreshed,
        refreshed: new Date().toISOString(),
      });
      return true;
    } catch {
      if (!quiet) {
        window.alert("Не удалось обновить показатель. Предыдущий результат сохранён.");
      }
      return false;
    }
  };

  const refreshAll = async () => {
    const snapshot = [...state.pins];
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
        state={state}
        page={page}
        menuOpen={menuOpen}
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
              onFilterChange={(changes) =>
                setFilters((previous) => ({ ...previous, ...changes }))
              }
              onInvestigate={investigate}
            />
          )}
          {page === "dashboard" && (
            <Dashboard
              pins={state.pins}
              status={refreshStatus}
              onRefreshAll={refreshAll}
              onCardProps={(report) => cardProps(report, true)}
            />
          )}
          {page === "reports" && (
            <ReportsView
              reports={state.reports}
              onCardProps={(report) => cardProps(report)}
            />
          )}
        </div>
      </main>
    </div>
  );
}
