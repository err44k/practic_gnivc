import {
  ResponsiveContainer,
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  LineChart,
  Line,
  Legend,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { useEffect, useMemo, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";
const PAYMENT_COLORS = ["#536dfe", "#20a779", "#f2a93b"];

function App() {
  const [page, setPage] = useState("home");
  const [summary, setSummary] = useState(null);
  const [products, setProducts] = useState([]);
  const [checks, setChecks] = useState([]);
  const [allChecks, setAllChecks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [revenue, setRevenue] = useState([]);
  const [daily, setDaily] = useState([]);
  const [invalidChecks, setInvalidChecks] = useState([]);
  const [organizations, setOrganizations] = useState([]);
  const [organizationSales, setOrganizationSales] = useState([]);
  const [filterOrg, setFilterOrg] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  async function getJson(path) {
    const response = await fetch(`${API}${path}`);
    if (!response.ok) {
      throw new Error(`Ошибка запроса ${path}: ${response.status}`);
    }
    return response.json();
  }

  async function loadData() {
    try {
      setLoading(true);
      setError("");

      const [
        summaryData,
        productsData,
        checksData,
        revenueData,
        invalidData,
        organizationsData,
        dailyData,
        organizationSalesData,
        exportData,
      ] = await Promise.all([
        getJson("/analytics/summary"),
        getJson("/analytics/products"),
        getJson("/checks"),
        getJson("/analytics/revenue"),
        getJson("/checks/invalid"),
        getJson("/organizations"),
        getJson("/analytics/daily"),
        getJson("/analytics/organizations"),
        getJson("/checks/export"),
      ]);

      setSummary(summaryData);
      setProducts(Array.isArray(productsData) ? productsData : []);
      setChecks(Array.isArray(checksData) ? checksData : []);
      setRevenue(Array.isArray(revenueData) ? revenueData : []);
      setInvalidChecks(Array.isArray(invalidData) ? invalidData : []);
      setOrganizations(Array.isArray(organizationsData) ? organizationsData : []);
      setDaily(Array.isArray(dailyData) ? dailyData : []);
      setOrganizationSales(Array.isArray(organizationSalesData) ? organizationSalesData : []);
      setAllChecks(Array.isArray(exportData) ? exportData : []);
    } catch (err) {
      console.error(err);
      setError("Не удалось загрузить данные. Проверь, запущен ли FastAPI и доступны ли маршруты аналитики.");
    } finally {
      setLoading(false);
    }
  }

  async function searchChecks() {
    try {
      setLoading(true);
      setError("");
      const params = new URLSearchParams();
      if (filterOrg) params.append("org_id", filterOrg);
      if (dateFrom) params.append("date_from", dateFrom);
      if (dateTo) params.append("date_to", dateTo);

      const result = await getJson(`/checks/search?${params.toString()}`);
      setChecks(Array.isArray(result) ? result : []);
    } catch (err) {
      console.error(err);
      setError("Не удалось выполнить фильтрацию чеков.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const money = (value) =>
    `${Number(value || 0).toLocaleString("ru-RU", { maximumFractionDigits: 2 })} ₽`;

  const formatDate = (value) => {
    if (!value) return "—";
    const datePart = String(value).slice(0, 10);
    return new Date(`${datePart}T00:00:00`).toLocaleDateString("ru-RU");
  };

  const getRevenue = (row) =>
    Number(row?.revenue ?? row?.total_revenue ?? row?.check_sum ?? 0);

  const getCount = (row) =>
    Number(row?.receipt_count ?? row?.check_count ?? row?.count ?? 0);

  const todayKey = new Date().toLocaleDateString("en-CA");
  const yesterdayDate = new Date();
  yesterdayDate.setDate(yesterdayDate.getDate() - 1);
  const yesterdayKey = yesterdayDate.toLocaleDateString("en-CA");

  const todayRow = daily.find((row) => String(row.date).slice(0, 10) === todayKey);
  const yesterdayRow = daily.find((row) => String(row.date).slice(0, 10) === yesterdayKey);
  const todayRevenue = getRevenue(todayRow);
  const yesterdayRevenue = getRevenue(yesterdayRow);
  const dailyChange =
    yesterdayRevenue > 0
      ? ((todayRevenue - yesterdayRevenue) / yesterdayRevenue) * 100
      : null;

  const paymentData = useMemo(() => {
    const totals = { CARD: 0, CASH: 0, OTHER: 0 };

    allChecks.forEach((check) => {
      const type = String(check.payment_type || "").toUpperCase();
      if (type === "CARD" || type.includes("CARD") || type.includes("БЕЗНАЛ")) {
        totals.CARD += 1;
      } else if (type === "CASH" || type.includes("CASH") || type.includes("НАЛ")) {
        totals.CASH += 1;
      } else {
        totals.OTHER += 1;
      }
    });

    return [
      { name: "Картой", value: totals.CARD },
      { name: "Наличными", value: totals.CASH },
      { name: "Другой тип", value: totals.OTHER },
    ].filter((item) => item.value > 0);
  }, [allChecks]);

  const annualData = useMemo(() => {
    const currentYear = new Date().getFullYear();
    const previousYear = currentYear - 1;
    const monthly = Array.from({ length: 12 }, (_, index) => ({
      month: new Date(currentYear, index, 1).toLocaleDateString("ru-RU", {
        month: "short",
      }),
      currentYear: 0,
      previousYear: 0,
    }));

    daily.forEach((row) => {
      const date = String(row.date || "").slice(0, 10);
      if (date.length < 10) return;

      const year = Number(date.slice(0, 4));
      const month = Number(date.slice(5, 7)) - 1;
      if (month < 0 || month > 11) return;

      if (year === currentYear) monthly[month].currentYear += getRevenue(row);
      if (year === previousYear) monthly[month].previousYear += getRevenue(row);
    });

    return monthly;
  }, [daily]);

  const navItems = [
    ["home", "Главная"],
    ["valid", "Действительные чеки"],
    ["invalid", "Недействительные чеки"],
    ["products", "Товары"],
    ["settings", "Настройки"],
  ];

  function renderChecksTable(rows) {
    return (
      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>ID чека</th>
              <th>Организация</th>
              <th>Дата</th>
              <th>Тип оплаты</th>
              <th>Сумма</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((check) => (
              <tr key={check.check_id}>
                <td>#{check.check_id}</td>
                <td>{check.org_name || "—"}</td>
                <td>
                  {check.created_at
                    ? new Date(check.created_at).toLocaleString("ru-RU")
                    : "—"}
                </td>
                <td>{check.payment_type || "—"}</td>
                <td className="amount">{money(check.check_sum)}</td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr>
                <td colSpan="5">Данных пока нет</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    );
  }

  return (
    <div className="dashboard">
      <header className="header">
        <div>
          <div className="brand">KKT ANALYTICS</div>
          <h1>Панель аналитики</h1>
          <p>Анализ данных контрольно-кассовой техники</p>
        </div>
        <button className="refresh-button" onClick={loadData}>
          ↻ Обновить данные
        </button>
      </header>

      <nav className="navigation">
        {navItems.map(([id, label]) => (
          <button
            key={id}
            className={page === id ? "nav-button active" : "nav-button"}
            onClick={() => setPage(id)}
          >
            {label}
          </button>
        ))}
      </nav>

      {error && <div className="error">{error}</div>}

      {loading ? (
        <div className="loading">Загрузка аналитики...</div>
      ) : (
        <>
          {page === "home" && (
            <>
              <section className="stats">
                <div className="stat-card">
                  <span>Общая выручка</span>
                  <strong>{money(summary?.total_revenue)}</strong>
                  <small>Суммарные продажи</small>
                </div>
                <div className="stat-card">
                  <span>Количество чеков</span>
                  <strong>{summary?.receipt_count ?? 0}</strong>
                  <small>Успешно обработанные чеки</small>
                </div>
                <div className="stat-card">
                  <span>Средний чек</span>
                  <strong>{money(summary?.average_receipt)}</strong>
                  <small>Средняя сумма покупки</small>
                </div>
                <div className="stat-card">
                  <span>Количество товаров</span>
                  <strong>{products.length}</strong>
                  <small>Уникальные позиции</small>
                </div>
              </section>

              <section className="stats">
                <div className="stat-card">
                  <span>Выручка за сегодня</span>
                  <strong>{money(todayRevenue)}</strong>
                  <small>
                    {dailyChange === null
                      ? "Нет данных за предыдущий день"
                      : `${dailyChange >= 0 ? "+" : ""}${dailyChange.toFixed(1)}% к предыдущему дню`}
                  </small>
                </div>
                <div className="stat-card">
                  <span>Выручка за вчера</span>
                  <strong>{money(yesterdayRevenue)}</strong>
                  <small>По зарегистрированным чекам</small>
                </div>
                <div className="stat-card">
                  <span>Отклонённые чеки</span>
                  <strong>{invalidChecks.length}</strong>
                  <small>Результат проверки валидатора</small>
                </div>
                <div className="stat-card">
                  <span>Организации</span>
                  <strong>{organizations.length}</strong>
                  <small>Подключённые организации</small>
                </div>
              </section>

              <section className="panel">
                <div className="panel-heading">
                  <h2>Динамика выручки</h2>
                  <p>Выручка по дням на основе зарегистрированных чеков</p>
                </div>
                <div className="chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={revenue}>
                      <defs>
                        <linearGradient
                          id="revenueGradient"
                          x1="0"
                          y1="0"
                          x2="0"
                          y2="1"
                        >
                          <stop offset="0%" stopColor="#536dfe" stopOpacity={0.35} />
                          <stop offset="100%" stopColor="#536dfe" stopOpacity={0.02} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#edf0f5" />
                      <XAxis dataKey="date" tickFormatter={formatDate} />
                      <YAxis
                        tickFormatter={(value) =>
                          `${Number(value).toLocaleString("ru-RU")} ₽`
                        }
                      />
                      <Tooltip
                        formatter={(value) => [money(value), "Выручка"]}
                        labelFormatter={formatDate}
                      />
                      <Area
                        type="monotone"
                        dataKey="revenue"
                        stroke="#536dfe"
                        strokeWidth={3}
                        fill="url(#revenueGradient)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </section>

              <section className="panel">
                <div className="panel-heading">
                  <h2>Продажи за текущий и предыдущий год</h2>
                  <p>Сравнение месячной выручки по данным системы</p>
                </div>
                <div className="chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={annualData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#edf0f5" />
                      <XAxis dataKey="month" />
                      <YAxis
                        tickFormatter={(value) =>
                          `${Number(value).toLocaleString("ru-RU")} ₽`
                        }
                      />
                      <Tooltip formatter={(value) => money(value)} />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="currentYear"
                        name={`${new Date().getFullYear()} год`}
                        stroke="#536dfe"
                        strokeWidth={3}
                      />
                      <Line
                        type="monotone"
                        dataKey="previousYear"
                        name={`${new Date().getFullYear() - 1} год`}
                        stroke="#20a779"
                        strokeWidth={3}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </section>

              <section className="two-columns">
                <div className="panel">
                  <div className="panel-heading">
                    <h2>Способы оплаты</h2>
                    <p>Доли чеков по типам оплаты</p>
                  </div>
                  {paymentData.length > 0 ? (
                    <div className="chart pie-chart">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={paymentData}
                            dataKey="value"
                            nameKey="name"
                            cx="50%"
                            cy="50%"
                            outerRadius={90}
                            label={({ name, percent }) =>
                              `${name}: ${(percent * 100).toFixed(0)}%`
                            }
                          >
                            {paymentData.map((entry, index) => (
                              <Cell
                                key={entry.name}
                                fill={PAYMENT_COLORS[index % PAYMENT_COLORS.length]}
                              />
                            ))}
                          </Pie>
                          <Tooltip />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                  ) : (
                    <p className="empty-note">Нет данных о типах оплаты</p>
                  )}
                </div>

                <div className="panel">
                  <div className="panel-heading">
                    <h2>Продажи по организациям</h2>
                    <p>Количество чеков и сумма продаж</p>
                  </div>
                  <div className="table-wrapper">
                    <table>
                      <thead>
                        <tr>
                          <th>Организация</th>
                          <th>Чеки</th>
                          <th>Выручка</th>
                        </tr>
                      </thead>
                      <tbody>
                        {organizationSales.map((org) => (
                          <tr key={org.org_id}>
                            <td>{org.org_name}</td>
                            <td>{org.check_count}</td>
                            <td className="amount">
                              {money(org.total_revenue ?? org.revenue)}
                            </td>
                          </tr>
                        ))}
                        {organizationSales.length === 0 && (
                          <tr>
                            <td colSpan="3">Данных пока нет</td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
              </section>

              <section className="panel">
                <div className="panel-heading">
                  <h2>Последние чеки</h2>
                  <p>Фильтрация по организации и периоду</p>
                </div>
                <div className="filters">
                  <select
                    value={filterOrg}
                    onChange={(event) => setFilterOrg(event.target.value)}
                  >
                    <option value="">Все организации</option>
                    {organizations.map((org) => (
                      <option key={org.org_id} value={org.org_id}>
                        {org.org_name}
                      </option>
                    ))}
                  </select>
                  <input
                    type="date"
                    value={dateFrom}
                    onChange={(event) => setDateFrom(event.target.value)}
                    aria-label="Дата начала"
                  />
                  <input
                    type="date"
                    value={dateTo}
                    onChange={(event) => setDateTo(event.target.value)}
                    aria-label="Дата окончания"
                  />
                  <button onClick={searchChecks}>Применить</button>
                  <button
                    className="secondary-button"
                    onClick={() => {
                      setFilterOrg("");
                      setDateFrom("");
                      setDateTo("");
                      loadData();
                    }}
                  >
                    Сбросить
                  </button>
                </div>
                {renderChecksTable(checks.slice(0, 10))}
              </section>
            </>
          )}

          {page === "valid" && (
            <section className="panel">
              <div className="panel-heading">
                <h2>Действительные чеки</h2>
                <p>Чеки, прошедшие проверку и сохранённые в системе</p>
              </div>
              {renderChecksTable(checks)}
            </section>
          )}

          {page === "invalid" && (
            <section className="panel">
              <div className="panel-heading">
                <h2>Недействительные чеки</h2>
                <p>Чеки, не прошедшие проверку валидатора</p>
                <span className="invalid-count">
                  Отклонено: {invalidChecks.length}
                </span>
              </div>
              <div className="table-wrapper">
                <table>
                  <thead>
                    <tr>
                      <th>ID чека</th>
                      <th>Дата обработки</th>
                      <th>Причина отклонения</th>
                    </tr>
                  </thead>
                  <tbody>
                    {invalidChecks.map((check) => (
                      <tr key={check.check_id}>
                        <td>#{check.check_id}</td>
                        <td>
                          {check.processed_at
                            ? new Date(check.processed_at).toLocaleString("ru-RU")
                            : "—"}
                        </td>
                        <td className="invalid-reason">
                          {check.validation_message}
                        </td>
                      </tr>
                    ))}
                    {invalidChecks.length === 0 && (
                      <tr>
                        <td colSpan="3">Отклонённых чеков нет</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {page === "products" && (
            <section className="panel">
              <div className="panel-heading">
                <h2>Товары</h2>
                <p>Количество продаж и выручка по товарным позициям</p>
              </div>
              <div className="table-wrapper">
                <table>
                  <thead>
                    <tr>
                      <th>Товар</th>
                      <th>Количество</th>
                      <th>Выручка</th>
                    </tr>
                  </thead>
                  <tbody>
                    {products.map((product) => (
                      <tr key={product.product_name}>
                        <td>{product.product_name}</td>
                        <td>{product.total_quantity}</td>
                        <td className="amount">{money(product.total_sales)}</td>
                      </tr>
                    ))}
                    {products.length === 0 && (
                      <tr>
                        <td colSpan="3">Данных пока нет</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {page === "settings" && (
            <>
              <section className="panel">
                <div className="panel-heading">
                  <h2>Настройки системы</h2>
                  <p>Сведения о подключении и загруженных данных</p>
                </div>
                <div className="settings-row">
                  <span>Адрес API</span>
                  <strong>{API}</strong>
                </div>
                <div className="settings-row">
                  <span>Статус API</span>
                  <strong className="status-ok">Данные получены</strong>
                </div>
                <div className="settings-row">
                  <span>Организаций в системе</span>
                  <strong>{organizations.length}</strong>
                </div>
                <div className="settings-row">
                  <span>Загружено чеков</span>
                  <strong>{allChecks.length}</strong>
                </div>
                <button className="refresh-button settings-refresh" onClick={loadData}>
                  Обновить данные
                </button>
              </section>

              <section className="panel">
                <div className="panel-heading">
                  <h2>Организации</h2>
                  <p>Организации, зарегистрированные в системе</p>
                </div>
                <div className="table-wrapper">
                  <table>
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Название</th>
                        <th>Правовая форма</th>
                        <th>Количество чеков</th>
                      </tr>
                    </thead>
                    <tbody>
                      {organizations.map((org) => (
                        <tr key={org.org_id}>
                          <td>#{org.org_id}</td>
                          <td>{org.org_name}</td>
                          <td>{org.legal_form}</td>
                          <td>{org.check_count}</td>
                        </tr>
                      ))}
                      {organizations.length === 0 && (
                        <tr>
                          <td colSpan="4">Организаций пока нет</td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}
        </>
      )}

      <footer>
        KKT Analytics · Система аналитической обработки данных ККТ
      </footer>
    </div>
  );
}

export default App;
