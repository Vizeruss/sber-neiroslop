import React from "react";
import { exportReportCsv, exportReportExcel } from "./lib/export.js";
import { label } from "./lib/labels.js";
import {
  ArrowDownIcon,
  ArrowUpIcon,
  Badge,
  Button,
  Card,
  CardBody,
  ChartIcon,
  DownloadIcon,
  IconButton,
  RefreshIcon,
  SegmentedTabs,
  TableIcon,
  TextIcon,
  Tooltip,
} from "./ui/index.js";

const palette = ["#e9a15b", "#c98b7c", "#d9b97a", "#9fb3a4"];

export function Bars({ rows }) {
  const max = Math.max(1, ...rows.map((row) => Number(row[1]) || 0));
  return (
    <div className="bars">
      {rows.map((row, index) => (
        <div className="bar-row" key={`${row[0]}-${index}`}>
          <div className="bar-label">
            <span>{row[0]}</span>
            <b>{row[1]}</b>
          </div>
          <div className="bar-track">
            <span
              className="bar-fill"
              style={{ width: `${Math.max(0, (Number(row[1]) / max) * 100)}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

export function DataTable({ report }) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            {report.columns.map((column, index) => (
              <th key={`${column}-${index}`}>{label(column)}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {report.rows.map((row, rowIndex) => (
            <tr key={rowIndex}>
              {row.map((value, columnIndex) => (
                <td key={columnIndex}>{value ?? ""}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function monthLabel(value, firstColumn) {
  if (
    /месяц|month/i.test(firstColumn) &&
    /^(0[1-9]|1[0-2])$/.test(String(value))
  ) {
    const shortMonths = [
      "Янв",
      "Фев",
      "Мар",
      "Апр",
      "Май",
      "Июн",
      "Июл",
      "Авг",
      "Сен",
      "Окт",
      "Ноя",
      "Дек",
    ];
    return shortMonths[Number(value) - 1];
  }
  return String(value).slice(0, 12);
}

function comparePeriods(left, right) {
  return String(left).localeCompare(String(right), "ru", { numeric: true });
}

function normalizeChart(report) {
  const columns = report.columns || [];
  const rows = report.rows || [];
  // Deltas and percentages are separate units; show the original series
  // in the chart and keep the calculated changes in the table and text.
  const baseIndices=columns.map((c,i)=>!/^Δ/.test(c)?i:-1).filter(i=>i>=0);
  if(baseIndices.length && baseIndices.length<columns.length){
    return normalizeChart({...report,columns:baseIndices.map(i=>columns[i]),rows:rows.map(r=>baseIndices.map(i=>r[i]))});
  }
  const chart = report.presentation?.charts?.[0];
  if (
    chart?.type === "grouped_bar" &&
    chart.series_by &&
    chart.series?.length === 1
  ) {
    const data = chart.data || [];
    const categories = [...new Set(data.map((row) => row[chart.x]))];
    const periods = [...new Set(data.map((row) => row[chart.series_by]))].sort(
      comparePeriods,
    );
    const valueFields = chart.series?.map((series) => series.field) || [];
    const xLabel =
      report.presentation?.columns?.find((column) => column.field === chart.x)
        ?.label || chart.x;
    return {
      ...report,
      columns: [xLabel, ...periods.map(String)],
      rows: categories.map((category) => [
        category,
        ...periods.map((period) => {
          const record = data.find(
            (row) => row[chart.x] === category && row[chart.series_by] === period,
          );
          return record ? record[valueFields[0]] : null;
        }),
      ]),
    };
  }

  const percentageIndex = columns.findIndex((column) =>
    /текучесть.*%/i.test(column),
  );
  if (percentageIndex > 0 && columns.length > 2) {
    return normalizeChart({
      ...report,
      columns: [columns[0], columns[percentageIndex]],
      rows: rows.map((row) => [row[0], row[percentageIndex]]),
    });
  }

  if (
    columns.length === 3 &&
    rows.length &&
    rows.every(
      (row) =>
        typeof row[0] === "string" &&
        typeof row[1] === "string" &&
        typeof row[2] === "number",
    )
  ) {
    const siteIndex = columns.findIndex((column) =>
      /площадка|предприятие|site/i.test(column),
    );
    if (siteIndex === 0 || siteIndex === 1) {
      const departmentIndex = 1 - siteIndex;
      const sites = [...new Set(rows.map((row) => row[siteIndex]))];
      const departments = [...new Set(rows.map((row) => row[departmentIndex]))];
      if (sites.length > 1 && sites.length <= 4) {
        return normalizeChart({
          ...report,
          columns: [columns[departmentIndex], ...sites],
          rows: departments.map((department) => [
            department,
            ...sites.map(
              (site) =>
                rows.find(
                  (row) =>
                    row[siteIndex] === site &&
                    row[departmentIndex] === department,
                )?.[2] ?? null,
            ),
          ]),
        });
      }
    }
  }
  return report;
}

export function Chart({ report }) {
  const normalized = normalizeChart(report);
  const rows = normalized.rows || [];
  const columns = normalized.columns || [];
  const annualComparison = report.presentation?.charts?.some(
    (chart) => chart.x === "year" && chart.type === "bar",
  );
  if (!rows.length) return <p className="muted">Нет данных</p>;
  if (rows.length === 1 && columns.length === 1) {
    return <div className="num">{rows[0][0]}</div>;
  }

  if (report.chart_type === "pie") {
    const idx = columns.findIndex((c) => /доля|share/i.test(c));
    const i = idx > 0 ? idx : 1;
    const total = rows.reduce((a, r) => a + Number(r[i]), 0);
    if (total > 0 && rows.every((r) => Number.isFinite(r[i]) && r[i] >= 0)) {
      let pos = 0;
      const colors = [...palette, "#b7a3b9", "#e3c7a8"];
      const stops = rows.map((r, j) => {
        const start = pos;
        pos += (100 * r[i]) / total;
        return `${colors[j % colors.length]} ${start}% ${pos}%`;
      });
      return (
        <div>
          <div
            style={{
              width: 200,
              height: 200,
              borderRadius: "50%",
              margin: "16px auto",
              background: `conic-gradient(${stops.join(",")})`,
            }}
          />
          <div className="chart-legend">
            {rows.map((r, j) => (
              <span key={j} style={{ color: colors[j % colors.length] }}>
                {r[0]}: {((100 * r[i]) / total).toFixed(2)}%
              </span>
            ))}
          </div>
        </div>
      );
    }
  }

  const numeric =
    columns.length > 1 &&
    columns.slice(1).every((_, index) =>
      rows.every(
        (row) =>
          typeof row[index + 1] === "number" &&
          Number.isFinite(row[index + 1]),
      ),
    );
  if (!numeric || columns.length > 5 || rows.length > 100) {
    return <DataTable report={normalized} />;
  }
  if (
    report.chart_type !== "bar" &&
    report.chart_type !== "line" &&
    columns.length === 2 &&
    rows.every((row) => row[1] >= 0) &&
    !annualComparison &&
    !/month|date|year|месяц|год|дата|period|период/i.test(columns[0])
  ) {
    return <Bars rows={rows} />;
  }

  const values = rows.flatMap((row) => row.slice(1));
  const low = Math.min(0, ...values);
  const high = Math.max(1, ...values);
  const integer = values.every(Number.isInteger);
  const step = integer ? Math.max(1, Math.ceil((high - low) / 4)) : 0;
  const top = integer ? low + step * 4 : high;
  const y = (value) => 145 - ((value - low) / (top - low)) * 125;
  const x = (index) => 48 + (index * 540) / Math.max(1, rows.length - 1);
  const temporal = report.chart_type === "line" ||
    (report.chart_type !== "bar" &&
      !annualComparison &&
      /month|date|year|месяц|год|дата|period|период/i.test(columns[0]));
  const labelStep = Math.ceil(rows.length / 12);

  return (
    <>
      <svg
        className="chart"
        viewBox="0 0 620 185"
        role="img"
        aria-label="График показателей"
      >
        {Array.from({ length: 5 }, (_, index) => {
          const value = low + ((top - low) * index) / 4;
          const position = y(value);
          return (
            <g key={index}>
              <path d={`M45 ${position}H600`} stroke="#eadfd4" />
              <text
                x="40"
                y={position + 3}
                textAnchor="end"
                fontSize="10"
                fill="#7b6b60"
              >
                {Number(value.toFixed(1))}
              </text>
            </g>
          );
        })}
        {columns.slice(1).map((column, seriesIndex) =>
          temporal ? (
            <g key={column}>
              <polyline
                fill="none"
                stroke={palette[seriesIndex]}
                strokeWidth="2.5"
                points={rows
                  .map((row, index) => `${x(index)},${y(row[seriesIndex + 1])}`)
                  .join(" ")}
              />
              {rows.map((row, index) => (
                <circle
                  key={index}
                  cx={x(index)}
                  cy={y(row[seriesIndex + 1])}
                  r="3"
                  fill={palette[seriesIndex]}
                >
                  <title>
                    {row[0]}: {row[seriesIndex + 1]}
                  </title>
                </circle>
              ))}
            </g>
          ) : (
            <g key={column}>
              {rows.map((row, index) => {
                const seriesCount = columns.length - 1;
                const width = 500 / rows.length / seriesCount;
                const barX =
                  48 + (index * 540) / rows.length + seriesIndex * width;
                return (
                  <rect
                    key={index}
                    x={barX}
                    y={Math.min(y(0), y(row[seriesIndex + 1]))}
                    width={width - 1}
                    height={Math.abs(y(0) - y(row[seriesIndex + 1]))}
                    fill={palette[seriesIndex]}
                  >
                    <title>
                      {row[0]}: {row[seriesIndex + 1]}
                    </title>
                  </rect>
                );
              })}
            </g>
          ),
        )}
        {rows.map((row, index) =>
          index % labelStep === 0 ? (
            <text
              key={index}
              x={temporal ? x(index) : 48 + (index * 540) / rows.length}
              y="165"
              fontSize="9"
              textAnchor="middle"
              fill="#7b6b60"
            >
              {monthLabel(row[0], columns[0])}
            </text>
          ) : null,
        )}
      </svg>
      <div className="chart-legend">
        {columns.slice(1).map((column, index) => (
          <span key={column} style={{ color: palette[index] }}>
            ● {column}
          </span>
        ))}
      </div>
    </>
  );
}

export function TextResult({ report }) {
  if (report.text_summary && !/^Получено строк:/.test(report.text_summary)) {
    return <p className="text-summary">{report.text_summary}</p>;
  }
  if (!report.rows.length) return <p>Нет данных.</p>;
  return (
    <>
      <p>
        {report.rows.slice(0, 10).map((row, rowIndex) => (
          <React.Fragment key={rowIndex}>
            {row.map((value, index) => (
              <React.Fragment key={index}>
                {index ? " · " : ""}
                {label(report.columns[index])}: {value}
              </React.Fragment>
            ))}
            {rowIndex < Math.min(report.rows.length, 10) - 1 && <br />}
          </React.Fragment>
        ))}
      </p>
      {report.rows.length > 10 && (
        <p className="muted">
          Первые 10 строк; полный результат в таблице.
        </p>
      )}
    </>
  );
}

export function autoMode(report) {
  return report.columns.length === 1 && report.rows.length === 1
    ? "text"
    : report.columns.length >= 2 &&
        report.columns.length <= 5 &&
        report.rows.length <= 100 &&
        report.rows.every((row) =>
          row.slice(1).every((value) => typeof value === "number" && Number.isFinite(value)),
        )
      ? "chart"
      : "table";
}

function sourceLabel(report) {
  if (report.mode_source === "official_verified") return "ЕВРАЗ · Проверенная методика";
  if (report.mode_source === "official") return "ЕВРАЗ · Text-to-SQL";
  if (report.mode_source === "official_aggregate") return "ЕВРАЗ · Безопасный агрегат";
  if (report.mode_source === "fallback") return "Резервный режим (LLM недоступна)";
  if (report.mode_source === "metric") return "Проверенная формула";
  if (report.mode_source === "template") return "Резервный режим (SQL-шаблон)";
  if (report.mode_source === "llm") {
    return report.metric_spec ? "LLM · Проверенная формула" : "LLM";
  }
  return "Источник не указан";
}

function sourceTone(report) {
  if (report.mode_source === "fallback" || report.mode_source === "template") {
    return "warning";
  }
  if (report.mode_source === "official_verified") {
    return "success";
  }
  return "neutral";
}

export function ReportCard({
  report,
  dashboard,
  pinned,
  onMode,
  onTogglePin,
  onRefresh,
  onMove,
  onFavorite,
  showSource = false,
}) {
  const mode = ["text", "chart", "table"].includes(report.mode)
    ? report.mode
    : autoMode(report);
  return (
    <Card className="report-card">
      <CardBody>
        <div className="report-card__heading">
          <div>
            <h2 className="report-card__title">{report.title}</h2>
            <div className="report-card__meta">
              {showSource && <Badge tone={sourceTone(report)}>{sourceLabel(report)}</Badge>}
              {report.cache_hit && <Badge tone="neutral">Из кэша</Badge>}
              {report.latency_seconds != null && <span>{report.latency_seconds.toFixed(2)} с · LLM: {report.model_calls}</span>}
              {report.refreshed && (
                <span>
                  Обновлено:{" "}
                  {new Date(report.refreshed).toLocaleString("ru-RU")}
                </span>
              )}
            </div>
          </div>
        </div>
        {report.scope_note&&<p className="report-scope-note">{report.scope_note}</p>}
        <SegmentedTabs
          label="Режим отображения отчёта"
          value={mode}
          onValueChange={(value) => onMode(report, value)}
          options={[
            { value: "chart", label: "График", icon: <ChartIcon size={14} /> },
            { value: "table", label: "Таблица", icon: <TableIcon size={14} /> },
            { value: "text", label: "Текст", icon: <TextIcon size={14} /> },
          ]}
          content={{
            chart: <Chart report={report} />,
            table: <DataTable report={report} />,
            text: <TextResult report={report} />,
          }}
        />
        {report.show_summary && mode === "chart" && (
          <TextResult report={report} />
        )}
        <div className="report-card__actions">
          {dashboard ? (
            <>
              <Button
                size="sm"
                icon={<RefreshIcon size={14} />}
                onClick={() => onRefresh(report)}
              >
                Обновить
              </Button>
              <Tooltip label="Поднять показатель">
                <IconButton
                  label="Поднять показатель"
                  size="sm"
                  variant="secondary"
                  onClick={() => onMove(report, -1)}
                >
                  <ArrowUpIcon size={14} />
                </IconButton>
              </Tooltip>
              <Tooltip label="Опустить показатель">
                <IconButton
                  label="Опустить показатель"
                  size="sm"
                  variant="secondary"
                  onClick={() => onMove(report, 1)}
                >
                  <ArrowDownIcon size={14} />
                </IconButton>
              </Tooltip>
              <Button
                size="sm"
                variant="ghost"
                onClick={() => onTogglePin(report)}
              >
                Убрать
              </Button>
            </>
          ) : (
            <Button
              size="sm"
              variant={pinned ? "primary" : "secondary"}
              onClick={() => onTogglePin(report)}
            >
              {pinned ? "Закреплено" : "На дашборд"}
            </Button>
          )}
          {onFavorite && !report.resolved_template && <Button size="sm" variant="secondary" onClick={()=>onFavorite(report)}>В избранное</Button>}
          <Button
            size="sm"
            variant="ghost"
            icon={<DownloadIcon size={14} />}
            onClick={() => exportReportExcel(report)}
          >
            Excel
          </Button>
          <Button
            size="sm"
            variant="ghost"
            icon={<DownloadIcon size={14} />}
            onClick={() => exportReportCsv(report)}
          >
            CSV
          </Button>
        </div>
        {showSource && (
          <details className="report-card__details">
            <summary>SQL и источник</summary>
            <pre>{report.sql}</pre>
            {report.parameters && Object.keys(report.parameters).length > 0 && (
              <div>{JSON.stringify(report.parameters)}</div>
            )}
            {report.presentation?.warnings?.map((warning, index) => (
              <p className="muted" key={index}>
                {warning}
              </p>
            ))}
            {report.methodology && <p>{report.methodology}</p>}
            <p>Синтетическая SQLite БД · {sourceLabel(report)}</p>
          </details>
        )}
      </CardBody>
    </Card>
  );
}
