import React, { useEffect, useRef, useState } from "react";
import { label } from "../lib/labels.js";
import { ReportCard } from "../Results.jsx";
import { suggestions } from "../lib/constants.js";

export function ChatView({ chat, busy, onSubmit, onCardProps }) {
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
