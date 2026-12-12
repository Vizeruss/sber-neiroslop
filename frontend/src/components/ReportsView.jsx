import React, { useState } from "react";
import { label } from "../lib/labels.js";
import { ReportCard } from "../Results.jsx";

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
      <h1>Отчёты</h1>
      <input
        className="search"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="Поиск по отчётам"
        aria-label="Поиск по отчётам"
      />
      {filtered.length ? (
        filtered.map((report, index) => (
          <details
            className="report-row"
            key={`${report.created || report.title}-${index}`}
          >
            <summary>
              {report.question || report.title}
              <span className="muted">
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
        ))
      ) : (
        <p className="muted">Пока нет результатов.</p>
      )}
    </section>
  );
}
