import React, { useState } from "react";
import { ReportCard } from "../Results.jsx";
import {
  Badge,
  EmptyState,
  FileIcon,
  PageHeader,
  TextField,
} from "../ui/index.js";

export function ReportsView({ reports, onCardProps }) {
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
      <PageHeader
        eyebrow="Архив"
        title="Отчёты"
        description="Все результаты, которые ассистент построил в этой рабочей области."
        actions={<Badge tone="neutral">Всего: {reports.length}</Badge>}
      />
      <TextField
        className="reports-search"
        hideLabel
        label="Поиск по отчётам"
        placeholder="Поиск по отчётам"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      {filtered.length ? (
        <div className="reports-list">
          {filtered.map((report, index) => (
            <details
              className="report-row"
              key={`${report.created || report.title}-${index}`}
            >
              <summary className="report-row__summary">
                <span>{report.question || report.title}</span>
                <span className="report-row__meta">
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
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<FileIcon size={22} />}
          title={reports.length ? "Ничего не найдено" : "Пока нет отчётов"}
          description={
            reports.length
              ? "Измените запрос или очистите поиск."
              : "Задайте первый вопрос ассистенту — отчёт появится в архиве."
          }
        />
      )}
    </section>
  );
}
