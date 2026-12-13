import React, { useEffect, useRef, useState } from "react";
import { ReportCard } from "../Results.jsx";
import { suggestions } from "../lib/constants.js";
import { createVoiceSession, speechConstructor } from "../lib/voice.mjs";
import { createLocalVoiceSession, prefersLocalVoice, localVoiceAvailable } from "../lib/localVoice.mjs";
import { api } from "../lib/api.js";
import {
  Alert,
  Badge,
  Button,
  Card,
  CardBody,
  MessageIcon,
  MicIcon,
  CloseIcon,
  PageHeader,
  SendIcon,
  Spinner,
  TextareaField,
} from "../ui/index.js";

export function ChatView({
  chat,
  busy,
  loading,
  error,
  onSubmit,
  onCardProps,
}) {
  const [question, setQuestion] = useState("");
  const inputRef = useRef(null);
  const endRef = useRef(null);
  const voiceRef = useRef(null);
  const latest = useRef(null);
  const focusVoiceDraft = useRef(false);
  const [voiceState, setVoiceState] = useState("idle");
  const [voiceError, setVoiceError] = useState("");
  const [voiceDraft, setVoiceDraft] = useState("");
  const voiceActive = voiceState !== "idle";
  const Recognition = speechConstructor();
  const [localMode, setLocalMode] = useState(() => prefersLocalVoice());
  const voiceAvailable = localMode ? localVoiceAvailable() : Boolean(Recognition);
  latest.current = { chatId: chat?.id, busy };

  useEffect(() => {
    setVoiceError("");
    return () => {
      const session = voiceRef.current;
      voiceRef.current = null;
      session?.cancel();
    };
  }, [chat?.id, busy]);

  const toggleVoice = () => {
    if (voiceRef.current) {
      if (voiceState === "listening") voiceRef.current.stop();
      else { voiceRef.current.cancel(); voiceRef.current = null; }
      return;
    }
    if (busy || !chat || question.trim()) return;
    if (!voiceAvailable) {
      setVoiceError("Голосовой ввод недоступен в этом браузере.");
      return;
    }
    setVoiceError("");
    setVoiceDraft("");
    const chatId = chat.id;
    try {
      const callbacks = {
        onState: (state) => {
          if (state === "idle") { voiceRef.current = null; setVoiceDraft(""); }
          setVoiceState(state);
        },
        onPartial: (text) => {
          if (latest.current.chatId === chatId && !latest.current.busy) setVoiceDraft(text);
        },
        onError: (message, code) => {
          if (!localMode && localVoiceAvailable() && ["network", "service-not-allowed", "language-not-supported"].includes(code)) {
            setLocalMode(true);
            setVoiceError("Не удалось подключиться к сервису распознавания. Нажмите «Голосом» ещё раз.");
          } else setVoiceError(message);
        },
        onResult: (text) => {
          if (latest.current.chatId !== chatId || latest.current.busy) return;
          setVoiceError("");
          focusVoiceDraft.current = true;
          setQuestion(text);
        },
      };
      const session = localMode
        ? createLocalVoiceSession({ ...callbacks, transcribe: (audio, signal) => api("/voice/transcribe", {
            method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: audio, signal,
          }) })
        : createVoiceSession(Recognition, callbacks);
      voiceRef.current = session;
      session.start();
    } catch {
      voiceRef.current = null;
      setVoiceState("idle");
      setVoiceError("Не удалось запустить распознавание речи.");
    }
  };

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [chat?.id, chat?.messages.length]);

  useEffect(() => {
    if (!voiceActive && focusVoiceDraft.current) {
      focusVoiceDraft.current = false;
      inputRef.current?.focus();
    }
  }, [voiceActive, question]);

  const submit = (value = question) => {
    const text = value.trim();
    if (!text || busy || voiceRef.current) return;
    setQuestion("");
    setVoiceError("");
    onSubmit(text);
  };

  const empty = !chat?.loading && !chat?.messages.length;

  return (
    <section className="chat-view">
      <PageHeader
        eyebrow="Диалог"
        title="Ассистент"
        description={
          chat?.title && chat.title !== "Новый диалог"
            ? `Тема: ${chat.title}`
            : "Задайте вопрос о персонале — ответ появится в этом диалоге."
        }
        actions={
          busy ? (
            <Badge tone="accent">
              <Spinner label="Обработка запроса" /> Обработка
            </Badge>
          ) : null
        }
      />
      <div className="chat-messages">
        {error && (
          <Alert tone="error" title="Не удалось загрузить диалоги">
            {error}
          </Alert>
        )}
        {chat?.loadError && (
          <Alert tone="error" title="Не удалось загрузить сообщения">
            {chat.loadError}
          </Alert>
        )}
        {loading || chat?.loading ? (
          <div className="chat-status">
            <Spinner />
            <span className="chat-status__text">
              {loading ? "Загрузка диалогов…" : "Загрузка диалога…"}
            </span>
          </div>
        ) : (
          <>
            {empty && (
              <div className="chat-empty">
                <div className="chat-empty__icon">
                  <MessageIcon size={22} />
                </div>
                <h2 className="chat-empty__title">С чего начать?</h2>
                <p className="chat-empty__text">
                  Задайте вопрос обычными словами — без SQL и заявок. Например:
                </p>
                <div className="suggestions">
                  {suggestions.map((suggestion) => (
                    <Button
                      key={suggestion}
                      variant="secondary"
                      size="sm"
                      disabled={voiceActive}
                      onClick={() => {
                        setQuestion(suggestion);
                        inputRef.current?.focus();
                      }}
                    >
                      {suggestion}
                    </Button>
                  ))}
                </div>
              </div>
            )}
            {chat?.messages.map((message, index) => (
              <div
                className="chat-message"
                key={message.id || `${message.q}-${index}`}
              >
                <div className="chat-question">{message.q}</div>
                {message.r ? (
                  <ReportCard
                    report={message.r}
                    dashboard={false}
                    {...onCardProps(message.r)}
                  />
                ) : message.answer ? (
                  <Card className="chat-answer">
                    <CardBody>
                      <p className="text-summary">{message.answer}</p>
                    </CardBody>
                  </Card>
                ) : (
                  <div
                    className={`chat-status ${message.pending ? "" : "error"}`}
                    role="status"
                  >
                    {message.pending ? <Spinner /> : null}
                    <span className="chat-status__text">
                      {message.pending
                        ? "Обработка запроса…"
                        : message.error || "Запрос не выполнен."}
                    </span>
                  </div>
                )}
                {message.historyError && (
                  <Alert tone="info">{message.historyError}</Alert>
                )}
              </div>
            ))}
          </>
        )}
        <div ref={endRef} />
      </div>
      <form
        className="composer"
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
      >
        <TextareaField
          ref={inputRef}
          hideLabel
          readOnly={voiceActive}
          label="Кадровый вопрос"
          placeholder="Спросите о кадровых данных"
          value={voiceActive ? voiceDraft : question}
          onChange={(event) => { setQuestion(event.target.value); setVoiceError(""); }}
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
        <div className="composer-actions">
          <Button
            type="button"
            variant="secondary"
            className={voiceActive ? "voice-button voice-button--active" : "voice-button"}
            icon={voiceActive ? <CloseIcon size={16} /> : <MicIcon size={16} />}
            disabled={!voiceActive && (busy || !chat || Boolean(question.trim()))}
            aria-pressed={voiceActive}
            title={voiceActive ? (voiceState === "listening" ? "Завершить запись" : "Отменить запись") : question.trim() ? "Очистите текст перед голосовым вопросом" : "Задать вопрос голосом"}
            onClick={toggleVoice}
          >
            {voiceActive ? (voiceState === "listening" ? "Готово" : "Отмена") : "Голосом"}
          </Button>
          <Button
            type="submit"
            variant="primary"
            icon={<SendIcon size={16} />}
            disabled={busy || voiceActive || !question.trim()}
          >
            Отправить
          </Button>
        </div>
        {(voiceError || voiceActive) && (
          <p className={`voice-status${voiceError ? " voice-status--error" : ""}`} role="status" aria-live="polite">
            {voiceError || (voiceState === "starting" ? "Подключаем микрофон…"
              : voiceState === "transcribing" ? "Распознаём речь…"
              : "Слушаю… Произнесите вопрос и нажмите «Готово».")}
          </p>
        )}
      </form>
    </section>
  );
}
