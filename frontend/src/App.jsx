import {
  ResponsiveContainer,
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";
import { useEffect, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

function App() {
  const [summary, setSummary] = useState(null);
  const [products, setProducts] = useState([]);
  const [checks, setChecks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [revenue, setRevenue] = useState([]);
  const [invalidChecks, setInvalidChecks] = useState([]);
  const [organizations, setOrganizations] = useState([]);
  const [filterOrg, setFilterOrg] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  async function loadData() {
    try {
      setLoading(true);
      setError("");

      const [summaryResponse, productsResponse, checksResponse, revenueResponse, invalidChecksResponse, organizationsResponse,] =
        await Promise.all([
          fetch(`${API}/analytics/summary`),
          fetch(`${API}/analytics/products`),
          fetch(`${API}/checks`),
          fetch(`${API}/analytics/revenue`),
          fetch(`${API}/checks/invalid`),
          fetch(`${API}/organizations`),
        ]);

      if (!summaryResponse.ok || !productsResponse.ok || !checksResponse.ok || !revenueResponse.ok || !invalidChecksResponse.ok || !organizationsResponse.ok) {
        throw new Error("Не удалось получить данные от API");
      }

      const summaryData = await summaryResponse.json();
      const productsData = await productsResponse.json();
      const checksData = await checksResponse.json();
      const revenueData = await revenueResponse.json();
      const invalidChecksData = await invalidChecksResponse.json();
      const organizationsData = await organizationsResponse.json();

      setSummary(summaryData);
      setProducts(productsData);
      setChecks(checksData);
      setRevenue(revenueData);
      setInvalidChecks(invalidChecksData);
      setOrganizations(organizationsData);
    } catch (err) {
      setError("Ошибка загрузки. Проверь, запущен ли FastAPI.");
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

      const response = await fetch(
        `${API}/checks/search?${params.toString()}`
      );

      if (!response.ok) {
        throw new Error("Ошибка поиска чеков");
      }

      const data = await response.json();
      setChecks(data);
    } catch (err) {
      setError("Не удалось выполнить фильтрацию чеков.");
    } finally {
      setLoading(false);
    }
}

  useEffect(() => {
    loadData();
  }, []);

  const money = (value) =>
    `${Number(value || 0).toLocaleString("ru-RU")} ₽`;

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

      {error && <div className="error">{error}</div>}

      {loading ? (
        <div className="loading">Загрузка аналитики...</div>
      ) : (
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

          <section className="panel">
            <div className="panel-heading">
              <div>
                <h2>Динамика выручки</h2>
                <p>Выручка по дням, на основе зарегистрированных чеков</p>
              </div>
            </div>

            <div style={{ width: "100%", height: 320 }}>
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart
                  data={revenue}
                  margin={{ top: 10, right: 20, left: 10, bottom: 10 }}
                >
                  <defs>
                    <linearGradient id="revenueGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#536dfe" stopOpacity={0.35} />
                      <stop offset="100%" stopColor="#536dfe" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>

                  <CartesianGrid strokeDasharray="3 3" stroke="#edf0f5" />

                  <XAxis
                    dataKey="date"
                    tickFormatter={(date) =>
                      new Date(date + "T00:00:00").toLocaleDateString("ru-RU", {
                        day: "2-digit",
                        month: "short",
                      })
                    }
                  />

                  <YAxis
                    tickFormatter={(value) =>
                      `${Number(value).toLocaleString("ru-RU")} ₽`
                    }
                  />

                  <Tooltip
                    formatter={(value) => [
                      `${Number(value).toLocaleString("ru-RU")} ₽`,
                      "Выручка",
                    ]}
                    labelFormatter={(date) =>
                      new Date(date + "T00:00:00").toLocaleDateString("ru-RU")
                    }
                  />

                  <Area
                    type="monotone"
                    dataKey="revenue"
                    stroke="#536dfe"
                    strokeWidth={3}
                    fill="url(#revenueGradient)"
                    activeDot={{ r: 7 }}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div>
                <h2>Продажи товаров</h2>
                <p>Статистика по каждой товарной позиции</p>
              </div>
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
                      <td className="amount">
                        {money(product.total_sales)}
                      </td>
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

          <section className="panel">
            <div className="panel-heading">
              <div>
                <h2>Последние чеки</h2>
                <p>Последние зарегистрированные покупки</p>
              </div>
            </div>
            <div className="filters">
              <select
                value={filterOrg}
                onChange={(e) => setFilterOrg(e.target.value)}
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
                onChange={(e) => setDateFrom(e.target.value)}
                aria-label="Дата начала"
              />

              <input
                type="date"
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
                aria-label="Дата окончания"
              />

              <button onClick={searchChecks}>
                Применить
              </button>

              <button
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

            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>ID чека</th>
                    <th>Организация</th>
                    <th>Дата</th>
                    <th>Сумма</th>
                  </tr>
                </thead>
                <tbody>
                  {checks.map((check) => (
                    <tr key={check.check_id}>
                      <td>#{check.check_id}</td>
                      <td>{check.org_name || "—"}</td>
                      <td>
                        {new Date(check.created_at).toLocaleString("ru-RU")}
                      </td>
                      <td className="amount">{money(check.check_sum)}</td>
                    </tr>
                  ))}
                  {checks.length === 0 && (
                    <tr>
                      <td colSpan="4">Чеков пока нет</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
          <section className="panel">
            <div className="panel-heading">
              <div>
                <h2>Отклонённые чеки</h2>
                <p>Чеки, не прошедшие проверку валидатора</p>
              </div>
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
                        {new Date(check.processed_at).toLocaleString("ru-RU")}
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
          <section className="panel">
            <div className="panel-heading">
              <div>
                <h2>Организации</h2>
                <p>Список подключённых организаций и количество чеков</p>
              </div>
            </div>

            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Название организации</th>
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
                      <td className="amount">{org.check_count}</td>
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

      <footer>
        KKT Analytics · Система аналитической обработки данных ККТ
      </footer>
    </div>
  );
}

export default App;
