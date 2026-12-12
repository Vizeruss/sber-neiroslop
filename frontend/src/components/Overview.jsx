import React, { useEffect, useState } from "react";
import { api } from "../lib/api.js";
import { label } from "../lib/labels.js";
import { exportReportCsv, exportReportExcel } from "../lib/export.js";
import { useMeta } from "../lib/meta.js";
import { Bars, Chart } from "../Results.jsx";
import { months } from "../lib/constants.js";

export function Overview({ year, site, department, onFilterChange, onInvestigate }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const meta = useMeta();

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    api(
      `/overview?${new URLSearchParams({
        year,
        site,
        department,
      })}`,
    )
      .then((result) => {
        if (active) setData(result);
      })
      .catch((reason) => {
        if (active) setError(reason.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [year, site, department]);

  const top = data?.deviations?.[0];
  const exportOverview = (format) => {
    if (!data) return;
    const report = {
      title: `Обзор персонала ${year}`,
      columns: ["Месяц", "Принято", "Уволено", "Переводы", "Численность"],
      rows: data.trend.map((item) => [
        months[item.month - 1],
        item.hire,
        item.dismissal,
        item.transfer,
        item.headcount,
      ]),
    };
    if (format === "excel") exportReportExcel(report);
    else exportReportCsv(report);
  };
  return (
    <section className="overview">
      <h1>Обзор персонала</h1>
      <div className="filters">
        <label>
          <span className="sr-only">Год</span>
          <select
            value={year}
            onChange={(event) =>
              onFilterChange({ year: Number(event.target.value) })
            }
          >
            {meta.years.map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span className="sr-only">Предприятие</span>
          <select
            value={site}
            onChange={(event) => onFilterChange({ site: event.target.value })}
          >
            {["", ...meta.sites].map((value) => (
              <option key={value} value={value}>
                {value || "Все предприятия"}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span className="sr-only">Подразделение</span>
          <select
            value={department}
            onChange={(event) =>
              onFilterChange({ department: event.target.value })
            }
          >
            {["", ...meta.departments].map((value) => (
              <option key={value} value={value}>
                {value || "Все подразделения"}
              </option>
            ))}
          </select>
        </label>
      </div>
      {data && !loading && (
        <div className="report-actions overview-export">
          <span className="muted">Выгрузить обзор:</span>
          <button onClick={() => exportOverview("excel")}>Excel</button>
          <button onClick={() => exportOverview("csv")}>CSV</button>
        </div>
      )}
      {loading && <p className="loading">Загрузка обзора…</p>}
      {error && <p className="error">{error}</p>}
      {data && !loading && (
        <>
          <p className="muted">На {data.period_end}</p>
          <div className="stats-grid">
            {[
              ["Численность", data.headcount],
              ["Текучесть кадров", `${data.rate.toFixed(2)}%`],
              ["Принято", data.hire],
              ["Уволено", data.dismissal],
              ["Переводы", data.transfer],
            ].map(([title, value]) => (
              <div className="panel stat-card" key={title}>
                <div className="muted">{title}</div>
                <div className="num">{value}</div>
              </div>
            ))}
          </div>
          <div className="panel">
            <h2>Динамика движения персонала</h2>
            <Chart
              report={{
                columns: ["Месяц", "Принято", "Уволено", "Переводы"],
                rows: data.trend.map((item) => [
                  months[item.month - 1],
                  item.hire,
                  item.dismissal,
                  item.transfer,
                ]),
              }}
            />
          </div>
          {Object.entries(data.groups).map(([group, rows]) => (
            <div className="panel" key={group}>
              <h2>
                {group === "department"
                  ? "Структура персонала"
                  : "Распределение по грейдам"}
              </h2>
              <Bars rows={rows} />
            </div>
          ))}
          <div className="panel">
            <h2>На что обратить внимание</h2>
            {top && top.gap > 0.3 ? (
              <p>
                {top.department}: коэффициент увольнений выше общего на{" "}
                {top.gap.toFixed(2)} п. п.{" "}
                <button onClick={() => onInvestigate(top.department)}>
                  Проанализировать
                </button>
              </p>
            ) : (
              <p>Значительного превышения не выявлено.</p>
            )}
            <p className="muted">
              Добровольные увольнения / средняя численность на конец месяца × 100%.
            </p>
          </div>
        </>
      )}
    </section>
  );
}
