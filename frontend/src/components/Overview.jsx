import React, { useEffect, useMemo, useState } from "react";
import { api, getRequestError } from "../lib/api.js";
import { downloadExport } from "../lib/export.js";
import { useMeta } from "../lib/meta.js";
import { Bars, Chart } from "../Results.jsx";
import { months } from "../lib/constants.js";
import {
  Alert,
  Button,
  Card,
  CardBody,
  CardHeader,
  DownloadIcon,
  PageHeader,
  SelectField,
  Spinner,
  StatCard,
} from "../ui/index.js";

export function Overview({
  year,
  site,
  department,
  onFilterChange,
  onInvestigate,
}) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const meta = useMeta();

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    setData(null);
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
        if (active) setError(getRequestError(reason));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [year, site, department]);

  const yearItems = useMemo(
    () => meta.years.map((value) => ({ label: String(value), value: String(value) })),
    [meta.years],
  );
  const siteItems = useMemo(
    () => [
      { label: "Все предприятия", value: "all" },
      ...meta.sites.map((value) => ({ label: value, value })),
    ],
    [meta.sites],
  );
  const departmentItems = useMemo(
    () => [
      { label: "Все подразделения", value: "all" },
      ...meta.departments.map((value) => ({ label: value, value })),
    ],
    [meta.departments],
  );

  const top = data?.deviations?.[0];
  const exportOverview = (format) => {
    if (!data) return;
    const ext=format==='excel'?'xlsx':'csv';
    downloadExport(`/overview/export/${ext}?${new URLSearchParams({year,site,department})}`,{title:`Обзор персонала ${year}`},ext);
  };

  return (
    <section className="overview">
      <PageHeader
        eyebrow="Дашборд"
        title="Обзор персонала"
        description="Численность, движение и структура персонала за выбранный год."
        actions={
          data && !loading ? (
            <>
              <Button
                size="sm"
                icon={<DownloadIcon size={15} />}
                onClick={() => exportOverview("excel")}
              >
                Excel
              </Button>
              <Button
                size="sm"
                icon={<DownloadIcon size={15} />}
                onClick={() => exportOverview("csv")}
              >
                CSV
              </Button>
            </>
          ) : null
        }
      />

      <Card>
        <CardBody className="overview-filters">
          <SelectField
            label="Год"
            value={String(year)}
            onValueChange={(value) =>
              onFilterChange({ year: Number(value) })
            }
            items={yearItems}
          />
          <SelectField
            label="Предприятие"
            value={site || "all"}
            onValueChange={(value) =>
              onFilterChange({ site: value === "all" ? "" : value })
            }
            items={siteItems}
          />
          <SelectField
            label="Подразделение"
            value={department || "all"}
            onValueChange={(value) =>
              onFilterChange({ department: value === "all" ? "" : value })
            }
            items={departmentItems}
          />
        </CardBody>
      </Card>

      {loading && (
        <div className="chat-status">
          <Spinner />
          <span className="chat-status__text">Загрузка обзора…</span>
        </div>
      )}
      {error && (
        <Alert tone="error" title="Не удалось загрузить обзор">
          {error}
        </Alert>
      )}

      {data && !loading && !error && (
        <>
          <div className="overview-status">
            <span className="muted">Данные на {data.period_end}</span>
          </div>
          {data.suppressed?.length>0 && <Alert tone="info">Некоторые ряды целиком скрыты: в выборке есть группы менее пяти сотрудников.</Alert>}
          <div className="stats-grid">
            <StatCard label="Численность" value={data.headcount} />
            <StatCard
              label="Текучесть кадров"
              value={data.rate==null?"Недоступно":`${data.rate.toFixed(2)}%`}
              hint="Добровольные увольнения / средняя численность"
            />
            <StatCard label="Принято" value={data.hire??"Недоступно"} />
            <StatCard label="Уволено" value={data.dismissal??"Недоступно"} />
            <StatCard label="Переводы" value={data.transfer??"Недоступно"} />
          </div>

          <div className="overview-grid">
            <Card>
              <CardHeader
                title="Динамика движения персонала"
                description="Принято, уволено и переводы по месяцам."
              />
              <CardBody>
                <Chart
                  report={{
                    columns: ["Месяц", ...[["hire","Принято"],["dismissal","Уволено"],["transfer","Переводы"]].filter(([key])=>!data.suppressed?.includes(key)).map(([,label])=>label)],
                    rows: data.trend.map(item=>[months[item.month-1],...["hire","dismissal","transfer"].filter(key=>!data.suppressed?.includes(key)).map(key=>item[key])]),
                  }}
                />
              </CardBody>
            </Card>

            {Object.entries(data.groups).map(([group, rows]) => (
              <Card key={group}>
                <CardHeader
                  title={
                    group === "department"
                      ? "Структура персонала"
                      : "Распределение по грейдам"
                  }
                />
                <CardBody>
                  {rows.length?<Bars rows={rows} />:<p className="muted">Разрез недоступен по правилу k-анонимности.</p>}
                </CardBody>
              </Card>
            ))}

            <Card>
              <CardHeader
                title="На что обратить внимание"
                description="Отклонения от среднего коэффициента увольнений."
              />
              <CardBody>
                {top && top.gap > 0.3 ? (
                  <p>
                    {top.department}: коэффициент увольнений выше общего на{" "}
                    {top.gap.toFixed(2)} п. п.
                  </p>
                ) : (
                  <p>Сравнение отклонений не рассчитано.</p>
                )}
                {top && top.gap > 0.3 && (
                  <div className="overview-actions">
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => onInvestigate(top.department)}
                    >
                      Проанализировать
                    </Button>
                  </div>
                )}
                <p className="muted">
                  Добровольные увольнения / средняя численность на конец месяца ×
                  100%.
                </p>
              </CardBody>
            </Card>
          </div>
        </>
      )}
    </section>
  );
}
