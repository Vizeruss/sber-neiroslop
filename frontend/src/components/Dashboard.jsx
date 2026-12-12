import React from "react";
import { ReportCard } from "../Results.jsx";
import {
  Button,
  DashboardIcon,
  EmptyState,
  PageHeader,
  RefreshIcon,
} from "../ui/index.js";

export function Dashboard({ pins, onRefreshAll, onOpenChat, onCardProps }) {
  return (
    <section>
      <PageHeader
        eyebrow="Дашборд"
        title="Мой дашборд"
        description="Закреплённые показатели, которые можно обновить одним действием."
        actions={
          pins.length ? (
            <Button
              variant="primary"
              size="sm"
              icon={<RefreshIcon size={15} />}
              onClick={onRefreshAll}
            >
              Обновить все
            </Button>
          ) : null
        }
      />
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
        <EmptyState
          icon={<DashboardIcon size={22} />}
          title="Пока нет закреплённых показателей"
          description="Откройте отчёт в чате и нажмите «На дашборд», чтобы вернуться к нему позже."
          action={
            onOpenChat ? (
              <Button variant="primary" onClick={onOpenChat}>
                Перейти в ассистент
              </Button>
            ) : null
          }
        />
      )}
    </section>
  );
}
