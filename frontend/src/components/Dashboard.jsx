import React from "react";
import { ReportCard } from "../Results.jsx";

export function Dashboard({ pins, status, onRefreshAll, onCardProps }) {
  return (
    <section>
      <h1>Мой дашборд</h1>
      {pins.length > 0 && (
        <div className="dashboard-toolbar">
          <button onClick={onRefreshAll}>Обновить все показатели</button>
          {status && <span className="muted">{status}</span>}
        </div>
      )}
      {pins.length ? (
        <div className="dashboard-grid">
          {pins.map((report, index) => (
            <ReportCard
              key={`${report.created || report.title}-${index}`}
              report={report}
              dashboard
              {...onCardProps(report)}
            />
          ))}
        </div>
      ) : (
        <p className="muted">Пока нет результатов.</p>
      )}
    </section>
  );
}
