import React, { useEffect, useRef, useState } from "react";
import { ReportCard } from "../Results.jsx";
import { suggestions } from "../lib/constants.js";
import {
  Alert,
  Badge,
  Button,
  Card,
  CardBody,
  MessageIcon,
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

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [chat?.id, chat?.messages.length]);

  const submit = (value = question) => {
    const text = value.trim();
    if (!text || busy) return;
    setQuestion("");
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
          hideLabel
          label="Кадровый вопрос"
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
        <Button
          type="submit"
          variant="primary"
          icon={<SendIcon size={16} />}
          disabled={busy || !question.trim()}
        >
          Отправить
        </Button>
      </form>
    </section>
  );
}
