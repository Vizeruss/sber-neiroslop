import React, { useEffect, useState } from "react";
import { api, getRequestError, activeRole, switchProfile } from "./lib/api.js";
import {
  createDialog,
  deleteDialog,
  dialogMessages,
  groupMessages,
  listDialogs,
} from "./lib/dialogs.js";
import { createInitialState, saveState, uid } from "./lib/state.js";
import { autoMode } from "./Results.jsx";
import {
  Badge,
  ConfirmDialog,
  IconButton,
  MenuIcon,
  toast,
} from "./ui/index.js";
import { Sidebar } from "./components/Sidebar.jsx";
import { ChatView } from "./components/ChatView.jsx";
import { Overview } from "./components/Overview.jsx";
import { ReportsView } from "./components/ReportsView.jsx";
import { Dashboard } from "./components/Dashboard.jsx";
import { UsageView } from "./components/UsageView.jsx";
import { FavoritesView } from "./components/FavoritesView.jsx";

const draftChat = () => ({
  id: `draft-${uid()}`,
  title: "Новый диалог",
  messages: [],
  loaded: true,
  loading: false,
  draft: true,
});

export default function App() {
  const [state, setState] = useState(createInitialState);
  const [page, setPage] = useState("chat");
  const [profile, setProfile] = useState(null);

  const [filters, setFilters] = useState({
    year: 2026,
    site: "",
    department: "",
  });
  const [busy, setBusy] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [dialogsLoading, setDialogsLoading] = useState(true);
  const [dialogsError, setDialogsError] = useState("");
  const [deleteTarget, setDeleteTarget] = useState(null);
  const currentChat = state.chats.find(
    (chat) => chat.id === state.currentId,
  );

  useEffect(() => {
    if (!dialogsLoading) saveState(state);
  }, [state,dialogsLoading]);

  const loadMessages = async (chatId) => {
    setState((previous) => ({
      ...previous,
      chats: previous.chats.map((chat) =>
        chat.id === chatId ? { ...chat, loading: true, loadError: "" } : chat,
      ),
    }));
    try {
      const messages = await dialogMessages(chatId);
      setState((previous) => ({
        ...previous,
        chats: previous.chats.map((chat) =>
          chat.id === chatId
            ? {
                ...chat,
                messages: groupMessages(chatId, messages),
                loaded: true,
                loading: false,
                loadError: "",
              }
            : chat,
        ),
      }));
    } catch {
      setState((previous) => ({
        ...previous,
        chats: previous.chats.map((chat) =>
          chat.id === chatId
            ? {
                ...chat,
                loading: false,
                loadError: "Не удалось загрузить сообщения диалога.",
              }
            : chat,
        ),
      }));
    }
  };

  useEffect(() => {
    let active = true;
    const startDraft = () => {
      const draft = draftChat();
      setState((previous) =>
        previous.chats.length
          ? previous
          : { ...previous, chats: [draft], currentId: draft.id },
      );
    };
    api("/profile").then(setProfile).catch(()=>{});
    api("/reports").then(reports=>{if(active)setState(previous=>({...previous,reports:reports.slice().reverse(),pins:previous.pinIds.map(id=>reports.find(r=>r.usage_id===id)).filter(Boolean)}));}).catch(()=>{});
    listDialogs()
      .then((dialogs) => {
        if (!active) return;
        if (!dialogs.length) {
          startDraft();
          return;
        }
        const chats = dialogs.map((dialog) => ({
          ...dialog,
          messages: [],
          loaded: false,
          loading: false,
          draft: false,
        }));
        const currentId =
          chats.find((chat) => chat.id === state.lastDialogId)?.id ??
          chats[0].id;
        setState((previous) => ({ ...previous, chats, currentId }));
        loadMessages(currentId);
      })
      .catch(() => {
        if (!active) return;
        setDialogsError("Не удалось загрузить диалоги. Проверьте соединение.");
        startDraft();
      })
      .finally(() => {
        if (active) setDialogsLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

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
    if (
      !currentChat ||
      (currentChat.loaded && !currentChat.messages.length)
    ) {
      changePage("chat");
      return;
    }
    const draft = draftChat();
    setState((previous) => ({
      ...previous,
      chats: [draft, ...previous.chats],
      currentId: draft.id,
    }));
    changePage("chat");
  };

  const switchChat = (id) => {
    const chat = state.chats.find((item) => item.id === id);
    setState((previous) => ({ ...previous, currentId: id }));
    if (chat && !chat.loaded && !chat.loading) loadMessages(id);
    changePage("chat");
  };

  const requestDeleteChat = (id) => {
    const chat = state.chats.find((item) => item.id === id);
    if (!chat) return;
    if (chat.draft) {
      deleteChat(id);
      return;
    }
    setDeleteTarget(chat);
  };

  const deleteChat = async (id) => {
    const chat = state.chats.find((item) => item.id === id);
    if (!chat) return;
    if (!chat.draft) {
      try {
        await deleteDialog(id);
      } catch (error) {
        if (error.status !== 404) {
          toast.error({
            title: "Не удалось удалить диалог",
            description: "Проверьте соединение и повторите.",
          });
          return;
        }
      }
    }
    setState((previous) => {
      const chats = previous.chats.filter((item) => item.id !== id);
      const remaining = chats.length ? chats : [draftChat()];
      return {
        ...previous,
        chats: remaining,
        currentId:
          previous.currentId === id ? remaining[0].id : previous.currentId,
      };
    });
  };

  const updateMessage = (messageId, changes) => {
    setState((previous) => ({
      ...previous,
      chats: previous.chats.map((chat) => ({
        ...chat,
        messages: chat.messages.map((message) =>
          message.id === messageId ? { ...message, ...changes } : message,
        ),
      })),
    }));
  };

  const submitQuestion = async (question) => {
    const chat = currentChat;
    if (busy || !question.trim() || !chat || chat.loading) return;
    const text = question.trim();
    const messageId = uid();
    setBusy(true);
    setState((previous) => ({
      ...previous,
      chats: previous.chats.map((item) =>
        item.id === chat.id
          ? {
              ...item,
              title: item.messages.length
                ? item.title
                : text.slice(0, 55),
              messages: [
                ...item.messages,
                { id: messageId, q: text, pending: true },
              ],
            }
          : item,
      ),
    }));

    let dialogId = chat.draft ? null : chat.id;
    try {
      if (chat.draft) {
        const created = await createDialog(text.slice(0, 55));
        dialogId = created.id;
        setDialogsError("");
        setState((previous) => ({
          ...previous,
          currentId:
            previous.currentId === chat.id ? created.id : previous.currentId,
          chats: previous.chats.map((item) =>
            item.id === chat.id
              ? {
                  ...item,
                  id: created.id,
                  title: created.title,
                  created_at: created.created_at,
                  updated_at: created.updated_at,
                  draft: false,
                }
              : item,
          ),
        }));
      }
    } catch {
      updateMessage(messageId, {
        pending: false,
        error: dialogId
          ? "Не удалось сохранить вопрос в истории диалога."
          : "Не удалось создать диалог. Проверьте соединение.",
      });
      setBusy(false);
      return;
    }

    try {
      const response = await api("/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: text, dialog_id: dialogId }),
      });
      if (response.answer || response.clarification) {
        updateMessage(messageId, { answer: response.answer || response.clarification, pending: false });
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
          chats: previous.chats.map((item) => ({
            ...item,
            messages: item.messages.map((message) =>
              message.id === messageId
                ? { ...message, r: report, pending: false }
                : message,
            ),
          })),
        }));
      }
    } catch (error) {
      updateMessage(messageId, {
        pending: false,
        error: getRequestError(error),
      });
    } finally {
      setBusy(false);
    }
  };

  const replaceReport = (target, changes) => {
    const updated = { ...target, ...changes };
    setState((previous) => ({
      ...previous,
      reports: previous.reports.map((report) =>
        report.usage_id === target.usage_id ? updated : report,
      ),
      pins: previous.pins.map((report) =>
        report.usage_id === target.usage_id ? updated : report,
      ),
      chats: previous.chats.map((chat) => ({
        ...chat,
        messages: chat.messages.map((message) =>
          message.r?.usage_id === target.usage_id ? { ...message, r: updated } : message,
        ),
      })),
    }));
    return updated;
  };

  const togglePin = (report) => {
    setState((previous) => ({
      ...previous,
      pins: previous.pins.some(item=>item.usage_id===report.usage_id)
        ? previous.pins.filter((item) => item.usage_id !== report.usage_id)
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
          report_id: report.usage_id,
        }),
      });
      if (refreshed.answer) throw new Error(refreshed.answer);
      replaceReport(report, {
        ...refreshed,
        refreshed: new Date().toISOString(),
      });
      return true;
    } catch {
      if (!quiet) {
        toast.error({
          title: "Не удалось обновить показатель",
          description: "Предыдущий результат сохранён.",
        });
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
    const updated = results.filter(Boolean).length;
    toast.create({
      title: "Показатели обновлены",
      description: `Обновлено ${updated} из ${results.length}.`,
      type: updated === results.length ? "success" : "warning",
    });
  };

  const cardProps = (report, dashboard = false) => ({
    pinned: state.pins.some(r=>r.usage_id===report.usage_id),
    onFavorite: async target=>{
      try {
        await api('/favorites/from-report',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({report_id:target.usage_id})});
        toast.create({title:'Добавлено в избранное',type:'success'});
        changePage("favorites");
      } catch(error) {toast.create({title:'Не удалось сохранить вопрос',description:getRequestError(error),type:'error'});}
    },
    onMode: (target, mode) => replaceReport(target, { mode }),
    onTogglePin: (target) => togglePin(target),
    onRefresh: (target) => refreshReport(target),
    onMove: (target, direction) => movePin(target, direction),
    dashboard,
    showSource: activeRole() === "admin",
  });

  const investigate = (department) => {
    const question = `Проанализируй увольнения в подразделении ${department} за ${filters.year} год, предприятие: ${filters.site || "все предприятия"}`;
    changePage("chat");
    submitQuestion(question);
  };

  return (
    <div className={`app-shell ${menuOpen ? "menu-open" : ""}`}>
      <Sidebar
        role={activeRole()}
        state={state}
        page={page}
        menuOpen={menuOpen}
        onPage={changePage}
        onNewChat={newChat}
        onSwitchChat={switchChat}
        onDeleteChat={requestDeleteChat}
      />
      <main className="main">
        <header className="topbar">
          <IconButton
            className="menu-button"
            label={menuOpen ? "Закрыть меню" : "Открыть меню"}
            variant="ghost"
            aria-expanded={menuOpen}
            aria-controls="primary-sidebar"
            onClick={() => setMenuOpen((open) => !open)}
          >
            <MenuIcon size={20} />
          </IconButton>
          <span className="topbar__title">HR Analytics</span>
          <div className="profile-control">
            <span className="profile-caption">{profile?.demo===false?"Профиль":"Демо-профиль"}{profile?.scope && profile.scope!=="ALL" ? ` · ${profile.scope}` : ""}</span>
            <select aria-label="Профиль доступа" value={activeRole()} disabled={busy} onChange={event=>switchProfile(event.target.value)}>
              <option value="hr_director">HR-директор</option><option value="manager">Руководитель направления</option><option value="admin">Администратор</option>
            </select>
            <button type="button" title="Токен для защищённого режима" onClick={()=>{const t=window.prompt("Токен текущего профиля (если настроен сервером)");if(t!==null){sessionStorage.setItem(`evraz-token-${activeRole()}`,t);location.reload();}}}>Токен</button>
          </div>
          <Badge tone="neutral">Синтетические данные</Badge>
        </header>
        <div className={`content content-${page}`}>
          {page === "chat" && (
            <ChatView
              chat={currentChat}
              busy={
                busy ||
                dialogsLoading ||
                currentChat?.loading ||
                Boolean(currentChat?.loadError)
              }
              loading={dialogsLoading}
              error={dialogsError}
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
              onRefreshAll={refreshAll}
              onOpenChat={() => changePage("chat")}
              onCardProps={(report) => cardProps(report, true)}
            />
          )}
          {page === "usage" && activeRole()==="hr_director" && <UsageView />}
          {page === "favorites" && <FavoritesView onOpenChat={()=>changePage("chat")} onResult={r=>setState(previous=>({...previous,reports:[...previous.reports,r]}))} onCardProps={cardProps} />}
          {page === "reports" && (
            <ReportsView
              reports={state.reports}
              onCardProps={(report) => cardProps(report)}
            />
          )}
        </div>
      </main>
      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null);
        }}
        title="Удалить диалог?"
        description={
          deleteTarget
            ? `Диалог «${deleteTarget.title}» и его сообщения будут удалены. Отчёты останутся.`
            : ""
        }
        confirmLabel="Удалить"
        onConfirm={() => {
          const target = deleteTarget;
          setDeleteTarget(null);
          if (target) deleteChat(target.id);
        }}
      />
    </div>
  );
}
