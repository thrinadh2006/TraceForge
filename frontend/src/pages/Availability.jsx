import { useCallback, useEffect, useState } from "react";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

import AdminLayout from "../components/AdminLayout";
import { getAvailability } from "../services/api";

import "./Availability.css";

function Availability() {
  const [period, setPeriod] = useState(30);
  const [availability, setAvailability] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const fetchAvailability = useCallback(
    async (selectedPeriod = period, showRefresh = false) => {
      try {
        if (showRefresh) {
          setRefreshing(true);
        } else {
          setLoading(true);
        }

        setError("");

        const data = await getAvailability(selectedPeriod);

        setAvailability(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [period]
  );

  useEffect(() => {
    fetchAvailability();
  }, [fetchAvailability]);

  const handleRefresh = () => {
    fetchAvailability(period, true);
  };

  const monitorChartData = (availability?.monitors || [])
    .filter((monitor) => monitor.uptime_percentage !== null)
    .map((monitor) => ({
      name: monitor.monitor_name,
      uptime: monitor.uptime_percentage,
      failures: monitor.failed_checks,
    }));

  const checkChartData = availability
    ? [
        {
          name: "Successful",
          value: availability.successful_checks,
        },
        {
          name: "Failed",
          value: availability.failed_checks,
        },
      ].filter((item) => item.value > 0)
    : [];

  const formatNumber = (value) => {
    return Number(value || 0).toLocaleString();
  };

  const formatPercentage = (value) => {
    if (value === null || value === undefined) {
      return "N/A";
    }

    return `${Number(value).toFixed(2)}%`;
  };

  const formatResponseTime = (value) => {
    if (value === null || value === undefined) {
      return "N/A";
    }

    return `${Number(value).toFixed(2)} ms`;
  };

  return (
    <AdminLayout title="Availability Analytics">
      {loading ? (
        <div className="availability-loading">
          <div className="availability-spinner" />
          <p>Loading availability analytics...</p>
        </div>
      ) : (
        <section className="availability-page">
          <div className="availability-intro">
            <div>
              <h2>API Availability Overview</h2>

              <p>
                Monitor uptime, failed checks, and response performance.
              </p>
            </div>

            <div className="availability-actions">
              <select
                value={period}
                onChange={(event) =>
                  setPeriod(Number(event.target.value))
                }
                aria-label="Availability reporting period"
              >
                <option value={7}>Last 7 Days</option>
                <option value={30}>Last 30 Days</option>
                <option value={90}>Last 90 Days</option>
                <option value={365}>Last 365 Days</option>
              </select>

              <button
                onClick={handleRefresh}
                disabled={refreshing}
                type="button"
              >
                {refreshing ? "Refreshing..." : "Refresh"}
              </button>
            </div>
          </div>

          {error && (
            <div className="availability-error" role="alert">
              {error}
            </div>
          )}

          {availability && (
            <>
              <div className="availability-kpi-grid">
                <div className="availability-card">
                  <span>Overall Uptime</span>

                  <h2 className="uptime-value">
                    {formatPercentage(availability.uptime_percentage)}
                  </h2>

                  <small>
                    Based on successful monitoring checks
                  </small>
                </div>

                <div className="availability-card">
                  <span>Total Monitoring Checks</span>

                  <h2>{formatNumber(availability.total_checks)}</h2>

                  <small>During selected period</small>
                </div>

                <div className="availability-card">
                  <span>Successful Checks</span>

                  <h2 className="success-value">
                    {formatNumber(availability.successful_checks)}
                  </h2>

                  <small>Successful API responses</small>
                </div>

                <div className="availability-card">
                  <span>Failed Checks</span>

                  <h2 className="failure-value">
                    {formatNumber(availability.failed_checks)}
                  </h2>

                  <small>Failed API requests</small>
                </div>

                <div className="availability-card">
                  <span>Failure Percentage</span>

                  <h2>
                    {formatPercentage(availability.failure_percentage)}
                  </h2>

                  <small>Failed checks / total checks</small>
                </div>

                <div className="availability-card">
                  <span>Average Response Time</span>

                  <h2>
                    {formatResponseTime(
                      availability.average_response_time_ms
                    )}
                  </h2>

                  <small>
                    Across recorded monitoring checks
                  </small>
                </div>
              </div>

              <div className="availability-charts-grid">
                <div className="availability-chart-card">
                  <div className="availability-chart-heading">
                    <h3>Monitoring Check Distribution</h3>

                    <span>Successful vs Failed</span>
                  </div>

                  {checkChartData.length > 0 ? (
                    <ResponsiveContainer width="100%" height={290}>
                      <PieChart>
                        <Pie
                          data={checkChartData}
                          dataKey="value"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          outerRadius={95}
                          label
                        >
                          {checkChartData.map((item) => (
                            <Cell
                              key={item.name}
                              fill={
                                item.name === "Successful"
                                  ? "#36c98f"
                                  : "#d97777"
                              }
                            />
                          ))}
                        </Pie>

                        <Tooltip />
                        <Legend />
                      </PieChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="availability-empty">
                      No monitoring checks available.
                    </div>
                  )}
                </div>

                <div className="availability-chart-card">
                  <div className="availability-chart-heading">
                    <h3>Monitor-wise Uptime</h3>

                    <span>Availability percentage</span>
                  </div>

                  {monitorChartData.length > 0 ? (
                    <ResponsiveContainer width="100%" height={290}>
                      <BarChart
                        data={monitorChartData}
                        margin={{
                          left: 5,
                          right: 20,
                        }}
                      >
                        <CartesianGrid
                          strokeDasharray="3 3"
                          vertical={false}
                        />

                        <XAxis
                          dataKey="name"
                          tick={{ fontSize: 11 }}
                        />

                        <YAxis
                          domain={[0, 100]}
                          tickFormatter={(value) => `${value}%`}
                        />

                        <Tooltip
                          formatter={(value) => `${value}%`}
                        />

                        <Bar
                          dataKey="uptime"
                          fill="#36c98f"
                          radius={[6, 6, 0, 0]}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="availability-empty">
                      No monitor availability data.
                    </div>
                  )}
                </div>
              </div>

              <div className="availability-table-card">
                <div className="availability-table-heading">
                  <div>
                    <h3>Monitor Availability Details</h3>

                    <p>
                      Detailed uptime and performance information for every
                      API.
                    </p>
                  </div>

                  <span className="monitor-count">
                    {availability.total_monitors} Monitors
                  </span>
                </div>

                <div className="availability-table-wrapper">
                  <table className="availability-table">
                    <thead>
                      <tr>
                        <th>Monitor</th>
                        <th>Total Checks</th>
                        <th>Successful</th>
                        <th>Failed</th>
                        <th>Uptime</th>
                        <th>Response Time</th>
                      </tr>
                    </thead>

                    <tbody>
                      {availability.monitors.map((monitor) => (
                        <tr key={monitor.monitor_id}>
                          <td>
                            <strong>{monitor.monitor_name}</strong>
                          </td>

                          <td>
                            {formatNumber(monitor.total_checks)}
                          </td>

                          <td className="success-value">
                            {formatNumber(monitor.successful_checks)}
                          </td>

                          <td className="failure-value">
                            {formatNumber(monitor.failed_checks)}
                          </td>

                          <td>
                            <span
                              className={
                                monitor.uptime_percentage === null
                                  ? "uptime-badge unavailable"
                                  : monitor.uptime_percentage >= 99
                                    ? "uptime-badge excellent"
                                    : monitor.uptime_percentage >= 95
                                      ? "uptime-badge good"
                                      : "uptime-badge poor"
                              }
                            >
                              {formatPercentage(
                                monitor.uptime_percentage
                              )}
                            </span>
                          </td>

                          <td>
                            {formatResponseTime(
                              monitor.average_response_time_ms
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {availability.monitors.length === 0 && (
                  <div className="availability-empty">
                    No monitors found.
                  </div>
                )}
              </div>

              <div className="availability-note">
                <strong>Calculation Method</strong>

                <p>
                  Availability is calculated using successful monitoring
                  checks divided by total monitoring checks. It represents
                  check-based availability, not exact time-weighted uptime.
                </p>
              </div>

              <footer className="availability-footer">
                TraceForge — API Monitoring &amp; Incident Intelligence
                Platform
              </footer>
            </>
          )}
        </section>
      )}
    </AdminLayout>
  );
}

export default Availability;