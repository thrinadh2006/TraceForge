import { useCallback, useEffect, useRef, useState } from "react";
import { NavLink } from "react-router-dom";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { useAuth } from "../context/AuthContext";
import SidebarToggle from "../components/SidebarToggle";

import {
  getAvailability,
  getIncidentStatistics,
  getMonitors,
  getReliabilityMetrics,
} from "../services/api";

import "./Analytics.css";

const workspaceLinks = [
  ["/", "D", "Dashboard", true],
  ["/monitors", "M", "Monitors"],
  ["/history", "H", "Monitoring History"],
  ["/analytics", "A", "Analytics"],
  ["/availability", "V", "Availability"],
  ["/incidents", "I", "Incidents"],
  ["/alerts", "!", "Alerts"],
  ["/notifications", "N", "Notifications"],
  ["/teams", "T", "Teams"],
  ["/reports", "R", "Health Reports"],
];

const periods = [7, 30, 90, 365];

const chartColors = {
  grid: "#303936",
  text: "#9aa8a1",
  panel: "#1b2220",
  border: "#303936",
  green: "#36c98f",
  purple: "#a78bfa",
  orange: "#fb923c",
};

const tooltipStyle = {
  backgroundColor: chartColors.panel,
  border: `1px solid ${chartColors.border}`,
  borderRadius: "8px",
  color: "#e8eeeb",
};

function formatNumber(value) {
  if (value === null || value === undefined) return "--";

  return Number(value).toLocaleString();
}

function formatPercent(value) {
  if (value === null || value === undefined) return "--";

  return `${Number(value).toFixed(2)}%`;
}

function formatMilliseconds(value) {
  if (value === null || value === undefined) return "--";

  return `${Number(value).toFixed(0)} ms`;
}

function formatMinutes(value) {
  if (value === null || value === undefined) {
    return "No resolved incidents";
  }

  if (value < 1) {
    return `${Math.round(value * 60)} sec`;
  }

  if (value >= 60) {
    return `${Math.floor(value / 60)}h ${Math.round(value % 60)}m`;
  }

  return `${Number(value).toFixed(1)} min`;
}

function Analytics() {
  const { user, logout } = useAuth();

  const requestSequence = useRef(0);

  const [period, setPeriod] = useState(30);
  const [metrics, setMetrics] = useState(null);
  const [availability, setAvailability] = useState(null);
  const [incidentStats, setIncidentStats] = useState(null);
  const [monitors, setMonitors] = useState([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const [error, setError] = useState("");
  const [summaryError, setSummaryError] = useState("");

  const fetchPeriodData = useCallback(
    async (selectedPeriod, manualRefresh = false) => {
      const requestId = ++requestSequence.current;

      if (manualRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      setError("");

      try {
        const results = await Promise.allSettled([
          getAvailability(selectedPeriod),
          getReliabilityMetrics(selectedPeriod),
        ]);

        if (requestId !== requestSequence.current) return;

        const failures = [];

        if (results[0].status === "fulfilled") {
          setAvailability(results[0].value);
        } else {
          failures.push(
            results[0].reason?.message ||
              "Availability metrics could not be loaded."
          );
        }

        if (results[1].status === "fulfilled") {
          setMetrics(results[1].value);
        } else {
          failures.push(
            results[1].reason?.message ||
              "Incident analytics could not be loaded."
          );
        }

        setError(failures.join(" "));
      } catch (err) {
        if (requestId === requestSequence.current) {
          setError(err.message || "Unable to load analytics.");
        }
      } finally {
        if (requestId === requestSequence.current) {
          setLoading(false);
          setRefreshing(false);
        }
      }
    },
    []
  );

  useEffect(() => {
    fetchPeriodData(period);

    return () => {
      requestSequence.current += 1;
    };
  }, [fetchPeriodData, period]);

  useEffect(() => {
    let cancelled = false;

    async function fetchAccountSummary() {
      const results = await Promise.allSettled([
        getMonitors(),
        getIncidentStatistics(),
      ]);

      if (cancelled) return;

      const failures = [];

      if (results[0].status === "fulfilled") {
        setMonitors(
          Array.isArray(results[0].value)
            ? results[0].value
            : []
        );
      } else {
        failures.push(
          results[0].reason?.message ||
            "Monitor totals are unavailable."
        );
      }

      if (results[1].status === "fulfilled") {
        setIncidentStats(results[1].value);
      } else {
        failures.push(
          results[1].reason?.message ||
            "Incident totals are unavailable."
        );
      }

      setSummaryError(failures.join(" "));
    }

    fetchAccountSummary();

    return () => {
      cancelled = true;
    };
  }, []);

  const activeMonitors = monitors.filter(
    (monitor) => monitor.enabled
  ).length;

  const downMonitors = monitors.filter(
    (monitor) =>
      monitor.enabled &&
      monitor.status?.toLowerCase() === "down"
  ).length;

  const monitorTrend = availability?.daily_trends || [];
  const incidentTrend = metrics?.daily_trends || [];
  const affectedMonitors = metrics?.most_affected_monitors || [];
  const monitorRows = availability?.monitors || [];

  const cards = [
    {
      label: "Total monitors",
      value: formatNumber(monitors.length),
      detail: "Registered endpoints",
      tone: "neutral",
    },
    {
      label: "Active monitors",
      value: formatNumber(activeMonitors),
      detail: "Enabled checks",
      tone: "healthy",
    },
    {
      label: "Down monitors",
      value: formatNumber(downMonitors),
      detail: "Enabled endpoints currently down",
      tone: "critical",
    },
    {
      label: "Overall uptime",
      value: formatPercent(availability?.uptime_percentage),
      detail: `${period}-day monitoring period`,
      tone: "healthy",
    },
    {
      label: "Average response",
      value: formatMilliseconds(
        availability?.average_response_time_ms
      ),
      detail: "Measured check responses",
      tone: "accent",
    },
    {
      label: "Total incidents",
      value: formatNumber(incidentStats?.total_incidents),
      detail: "All recorded incidents",
      tone: "neutral",
    },
    {
      label: "Open incidents",
      value: formatNumber(incidentStats?.open_incidents),
      detail: "Currently unresolved",
      tone: "warning",
    },
    {
      label: "Resolved incidents",
      value: formatNumber(incidentStats?.resolved_incidents),
      detail: "All recorded incidents",
      tone: "healthy",
    },
  ];

  return (
    <div className="app-container reliability-layout">
      <aside className="sidebar">
        <SidebarToggle />

        <div className="brand">
          <div className="brand-icon">T</div>

          <div>
            <h2>TraceForge</h2>
            <p>API Intelligence</p>
          </div>
        </div>

        <nav
          className="navigation"
          aria-label="Workspace navigation"
        >
          <p className="nav-heading">WORKSPACE</p>

          {workspaceLinks.map(([to, icon, label, end]) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                isActive ? "nav-item active" : "nav-item"
              }
            >
              <span
                className="analytics-nav-icon"
                aria-hidden="true"
              >
                {icon}
              </span>

              {label}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="status-dot" />
          <span>TraceForge Platform</span>
        </div>
      </aside>

      <main className="main-content reliability-main">
        <header className="topbar reliability-topbar">
          <div className="reliability-heading">
            <p className="breadcrumb">
              Workspace / Analytics
            </p>

            <h1>Platform Analytics</h1>
          </div>

          <div className="topbar-right">
            <span className="environment-badge">
              WORKSPACE
            </span>

            <div className="profile-information">
              <div className="profile-avatar">
                {user?.name?.charAt(0)?.toUpperCase() || "U"}
              </div>

              <div className="profile-details">
                <strong>{user?.name || "User"}</strong>
                <span>{user?.email || ""}</span>
              </div>
            </div>

            <button
              className="logout-button"
              onClick={logout}
              type="button"
            >
              Logout
            </button>
          </div>
        </header>

        <section className="reliability-page">
          <div className="reliability-intro">
            <div className="reliability-intro-text">
              <span className="analytics-section-label">
                PLATFORM OVERVIEW
              </span>

              <h2>Monitoring &amp; Incident Trends</h2>

              <p>
                Current account totals and historical
                measurements from recorded TraceForge checks.
              </p>
            </div>

            <div className="reliability-actions">
              <label htmlFor="analytics-period">
                Period
              </label>

              <select
                id="analytics-period"
                value={period}
                onChange={(event) =>
                  setPeriod(Number(event.target.value))
                }
              >
                {periods.map((days) => (
                  <option key={days} value={days}>
                    Last {days} days
                  </option>
                ))}
              </select>

              <button
                onClick={() => fetchPeriodData(period, true)}
                disabled={refreshing}
                type="button"
              >
                {refreshing ? "Refreshing..." : "Refresh"}
              </button>
            </div>
          </div>

          {error && (
            <div className="reliability-error" role="alert">
              {error}
            </div>
          )}

          {summaryError && (
            <div className="reliability-error" role="alert">
              {summaryError}
            </div>
          )}

          {loading ? (
            <div
              className="analytics-loading"
              role="status"
            >
              <div className="analytics-spinner" />
              <p>Loading analytics...</p>
            </div>
          ) : (
            <>
              <div className="analytics-section-heading">
                <div>
                  <span>KEY PERFORMANCE INDICATORS</span>
                  <h2>Platform Health</h2>
                </div>
              </div>

              <div className="reliability-kpi-grid">
                {cards.map(
                  ({ label, value, detail, tone }) => (
                    <article
                      className={`reliability-card ${tone}`}
                      key={label}
                    >
                      <span>{label}</span>
                      <h2>{value}</h2>
                      <small>{detail}</small>
                    </article>
                  )
                )}

                <article className="reliability-card neutral">
                  <span>Period incidents</span>

                  <h2>
                    {formatNumber(metrics?.total_incidents)}
                  </h2>

                  <small>
                    Started within the selected period
                  </small>
                </article>

                <article className="reliability-card accent">
                  <span>Mean time to recovery</span>

                  <h2>
                    {formatMinutes(metrics?.mttr_minutes)}
                  </h2>

                  <small>
                    Resolved incidents started in this period
                  </small>
                </article>
              </div>

              <div className="analytics-section-heading">
                <div>
                  <span>HISTORICAL PERFORMANCE</span>
                  <h2>Monitoring Insights</h2>
                </div>
              </div>

              <div className="reliability-charts-grid">
                <article className="reliability-chart-card">
                  <div className="reliability-chart-heading">
                    <div>
                      <h3>Daily uptime</h3>
                      <span>
                        Successful checks divided by checks per date
                      </span>
                    </div>
                  </div>

                  {monitorTrend.length ? (
                    <ResponsiveContainer
                      width="100%"
                      height={280}
                    >
                      <AreaChart data={monitorTrend}>
                        <CartesianGrid
                          stroke={chartColors.grid}
                          strokeDasharray="3 3"
                        />

                        <XAxis
                          dataKey="date"
                          tick={{
                            fill: chartColors.text,
                            fontSize: 11,
                          }}
                        />

                        <YAxis
                          domain={[0, 100]}
                          unit="%"
                          tick={{
                            fill: chartColors.text,
                            fontSize: 11,
                          }}
                        />

                        <Tooltip contentStyle={tooltipStyle} />

                        <Area
                          type="monotone"
                          dataKey="uptime_percentage"
                          name="Uptime"
                          stroke={chartColors.green}
                          fill={chartColors.green}
                          fillOpacity={0.14}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="reliability-empty">
                      No monitoring checks in this date range.
                    </div>
                  )}
                </article>

                <article className="reliability-chart-card">
                  <div className="reliability-chart-heading">
                    <div>
                      <h3>Response-time trend</h3>
                      <span>
                        Average measured response time by date
                      </span>
                    </div>
                  </div>

                  {monitorTrend.some(
                    (item) =>
                      item.average_response_time_ms !== null
                  ) ? (
                    <ResponsiveContainer
                      width="100%"
                      height={280}
                    >
                      <LineChart data={monitorTrend}>
                        <CartesianGrid
                          stroke={chartColors.grid}
                          strokeDasharray="3 3"
                        />

                        <XAxis
                          dataKey="date"
                          tick={{
                            fill: chartColors.text,
                            fontSize: 11,
                          }}
                        />

                        <YAxis
                          unit=" ms"
                          tick={{
                            fill: chartColors.text,
                            fontSize: 11,
                          }}
                        />

                        <Tooltip contentStyle={tooltipStyle} />

                        <Line
                          type="monotone"
                          dataKey="average_response_time_ms"
                          name="Average response (ms)"
                          stroke={chartColors.purple}
                          strokeWidth={2}
                          dot={false}
                          connectNulls
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="reliability-empty">
                      Response-time measurements are not available
                      for this period.
                    </div>
                  )}
                </article>

                <article className="reliability-chart-card">
                  <div className="reliability-chart-heading">
                    <div>
                      <h3>Incident trend</h3>
                      <span>
                        Incidents by start date - selected period
                      </span>
                    </div>
                  </div>

                  {incidentTrend.length ? (
                    <ResponsiveContainer
                      width="100%"
                      height={280}
                    >
                      <BarChart data={incidentTrend}>
                        <CartesianGrid
                          stroke={chartColors.grid}
                          strokeDasharray="3 3"
                        />

                        <XAxis
                          dataKey="date"
                          tick={{
                            fill: chartColors.text,
                            fontSize: 11,
                          }}
                        />

                        <YAxis
                          allowDecimals={false}
                          tick={{
                            fill: chartColors.text,
                            fontSize: 11,
                          }}
                        />

                        <Tooltip contentStyle={tooltipStyle} />

                        <Legend />

                        <Bar
                          dataKey="total_incidents"
                          name="Started"
                          fill={chartColors.orange}
                          radius={[4, 4, 0, 0]}
                        />

                        <Bar
                          dataKey="resolved_incidents"
                          name="Resolved from cohort"
                          fill={chartColors.green}
                          radius={[4, 4, 0, 0]}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="reliability-empty">
                      No incidents started during this period.
                    </div>
                  )}
                </article>

                <article className="reliability-chart-card">
                  <div className="reliability-chart-heading">
                    <div>
                      <h3>Most affected monitors</h3>
                      <span>
                        Recurring incidents started in period
                      </span>
                    </div>
                  </div>

                  {affectedMonitors.length ? (
                    <ResponsiveContainer
                      width="100%"
                      height={280}
                    >
                      <BarChart
                        data={affectedMonitors}
                        layout="vertical"
                        margin={{
                          left: 15,
                          right: 25,
                        }}
                      >
                        <CartesianGrid
                          stroke={chartColors.grid}
                          strokeDasharray="3 3"
                          horizontal={false}
                        />

                        <XAxis
                          type="number"
                          allowDecimals={false}
                          tick={{
                            fill: chartColors.text,
                            fontSize: 11,
                          }}
                        />

                        <YAxis
                          type="category"
                          dataKey="monitor_name"
                          width={120}
                          tick={{
                            fill: chartColors.text,
                            fontSize: 11,
                          }}
                        />

                        <Tooltip contentStyle={tooltipStyle} />

                        <Bar
                          dataKey="incident_count"
                          name="Incidents"
                          fill={chartColors.purple}
                          radius={[0, 4, 4, 0]}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="reliability-empty">
                      No recurring incidents found for this period.
                    </div>
                  )}
                </article>
              </div>

              <div className="analytics-section-heading">
                <div>
                  <span>ENDPOINT BREAKDOWN</span>
                  <h2>Monitor Performance</h2>
                </div>
              </div>

              <article className="reliability-table-card">
                <div className="reliability-table-heading">
                  <div>
                    <h3>Monitor performance</h3>

                    <p>
                      Actual checks during the selected period.
                    </p>
                  </div>
                </div>

                {monitorRows.length ? (
                  <div className="reliability-table-wrapper">
                    <table className="reliability-table">
                      <thead>
                        <tr>
                          <th>Monitor</th>
                          <th>Checks</th>
                          <th>Failures</th>
                          <th>Uptime</th>
                          <th>Avg response</th>
                        </tr>
                      </thead>

                      <tbody>
                        {monitorRows.map((monitor) => (
                          <tr key={monitor.monitor_id}>
                            <td>{monitor.monitor_name}</td>

                            <td>
                              {formatNumber(monitor.total_checks)}
                            </td>

                            <td>
                              {formatNumber(monitor.failed_checks)}
                            </td>

                            <td>
                              {formatPercent(
                                monitor.uptime_percentage
                              )}
                            </td>

                            <td>
                              {formatMilliseconds(
                                monitor.average_response_time_ms
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="reliability-empty">
                    No monitors or monitoring checks are available.
                  </div>
                )}
              </article>

              <div className="analytics-section-heading">
                <div>
                  <span>RELIABILITY INDICATORS</span>
                  <h2>Recovery &amp; Resolution</h2>
                </div>
              </div>

              <article className="reliability-summary">
                <h3>Reliability summary</h3>

                <div className="reliability-summary-grid">
                  <div>
                    <span>Selected period</span>
                    <strong>{period} days</strong>
                  </div>

                  <div>
                    <span>Resolution rate*</span>
                    <strong>
                      {formatPercent(metrics?.resolution_rate)}
                    </strong>
                  </div>

                  <div>
                    <span>Recurring monitors</span>
                    <strong>
                      {formatNumber(metrics?.recurring_monitors)}
                    </strong>
                  </div>

                  <div>
                    <span>Average failures per incident</span>
                    <strong>
                      {metrics
                        ? Number(
                            metrics.average_failures_per_incident || 0
                          ).toFixed(2)
                        : "--"}
                    </strong>
                  </div>
                </div>

                <small>
                  *Incidents are grouped by their start date
                  within the selected period.
                </small>
              </article>
            </>
          )}
        </section>
      </main>
    </div>
  );
}

export default Analytics;