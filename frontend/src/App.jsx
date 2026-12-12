import React, { useEffect, useRef, useState } from "react";
import { api, getRequestError } from "./lib/api.js";
import {
  appendMessage,
  createDialog,
  deleteDialog,
  dialogMessages,
  groupMessages,
  listDialogs,
  responseText,
} from "./lib/dialogs.js";
import { createInitialState, saveState, uid } from "./lib/state.js";
import {
  isProfileRequestCurrent,
  itemsForProfile,
} from "./profileState.mjs";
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

const draftChat = (profile = "hr_director") => ({
  id: `draft-${uid()}`,
  title: "Новый диалог",
  profile,
  messages: [],
  loaded: true,
  loading: false,
  draft: true,
});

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
  const [dialogsLoading, setDialogsLoading] = useState(true);
  const [dialogsError, setDialogsError] = useState("");
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [profile, setProfile] = useState("hr_director");
  const profileRef = useRef(profile);
  const profileChats = itemsForProfile(state.chats, profile);
  const profileReports = itemsForProfile(state.reports, profile);
  const profilePins = itemsForProfile(state.pins, profile);
  const currentChat =
    profileChats.find((chat) => chat.id === state.currentId) ||
    profileChats[0];

  useEffect(() => {
    saveState(state);
  }, [state]);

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
    const startDraft = (profile = "hr_director") => {
      const draft = draftChat(profile);
      setState((previous) =>
        itemsForProfile(previous.chats, profile).length
          ? previous
          : {
              ...previous,
              chats: [draft, ...previous.chats],
              currentId: draft.id,
            },
      );
    };
    listDialogs()
      .then((dialogs) => {
        if (!active) return;
        if (!dialogs.length) {
          startDraft();
          return;
        }
        const chats = dialogs.map((dialog) => ({
          ...dialog,
          profile:
            state.dialogProfiles[dialog.id] || "hr_director",
          messages: [],
          loaded: false,
          loading: false,
          draft: false,
        }));
        const hrChats = itemsForProfile(chats, "hr_director");
        const currentId =
          hrChats.find((chat) => chat.id === state.lastDialogId)?.id ??
          hrChats[0]?.id ??
          chats[0].id;
        setState((previous) => ({ ...previous, chats, currentId }));
        if (!itemsForProfile(chats, "hr_director").length) {
          startDraft();
        }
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

  const changeProfile = (nextProfile) => {
    profileRef.current = nextProfile;
    setProfile(nextProfile);
    setState((previous) => {
      const scopedChats = itemsForProfile(previous.chats, nextProfile);
      if (scopedChats.length) {
        return {
          ...previous,
          currentId: scopedChats[0].id,
        };
      }
      const draft = draftChat(nextProfile);
      return {
        ...previous,
        chats: [draft, ...previous.chats],
        currentId: draft.id,
      };
    });
  };

  const newChat = () => {
    if (
      !currentChat ||
      (currentChat.loaded && !currentChat.messages.length)
    ) {
      changePage("chat");
      return;
    }
    const draft = draftChat(profile);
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
      const remaining = previous.chats.filter((item) => item.id !== id);
      let scopedChats = itemsForProfile(remaining, profile);
      if (!scopedChats.length) {
        const draft = draftChat(profile);
        remaining.push(draft);
        scopedChats = [draft];
      }
      const dialogProfiles = { ...previous.dialogProfiles };
      delete dialogProfiles[id];
      return {
        ...previous,
        chats: remaining,
        dialogProfiles,
        currentId:
          previous.currentId === id
            ? scopedChats[0].id
            : previous.currentId,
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
    const requestProfile = profile;
    const messageId = uid();
    const history = chat.messages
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
    let serverHandlesReply = false;
    try {
      if (chat.draft) {
        const created = await createDialog(text.slice(0, 55), requestProfile);
        dialogId = created.id;
        setDialogsError("");
        setState((previous) => ({
          ...previous,
          currentId:
            previous.currentId === chat.id ? created.id : previous.currentId,
          dialogProfiles: {
            ...previous.dialogProfiles,
            [created.id]: requestProfile,
          },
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
      const saved = await appendMessage(
        dialogId,
        "user",
        text,
        requestProfile,
      );
      // Новый /prod сам дописывает ответ агента в фоне; второй запрос дал бы дубль.
      serverHandlesReply = saved?.status === "pending";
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
      let savedText;
      if (response.answer || response.clarification) {
        savedText = response.answer || response.clarification;
        updateMessage(messageId, { answer: savedText, pending: false });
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
        savedText = responseText(report);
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
      if (!serverHandlesReply) {
        try {
          await appendMessage(
            dialogId,
            "agent",
            savedText,
            requestProfile,
          );
        } catch {
          updateMessage(messageId, {
            historyError: "Ответ не сохранён в истории диалога.",
          });
        }
      }
    } catch (error) {
      if (
        !isProfileRequestCurrent(requestProfile, profileRef.current)
      ) {
        return;
      }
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
        toast.error({
          title: "Не удалось обновить показатель",
          description: "Предыдущий результат сохранён.",
        });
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
    const updated = results.filter(Boolean).length;
    toast.create({
      title: "Показатели обновлены",
      description: `Обновлено ${updated} из ${results.length}.`,
      type: updated === results.length ? "success" : "warning",
    });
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
              onRefreshAll={refreshAll}
              onOpenChat={() => changePage("chat")}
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
