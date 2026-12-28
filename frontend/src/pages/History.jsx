import { useEffect, useMemo, useState } from "react";

import { NavLink } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import SidebarToggle from "../components/SidebarToggle";

import {
  getMonitors,
  getMonitorHistory,
} from "../services/api";

import "./History.css";


function formatDate(value) {

  if (!value) {
    return "--";
  }

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "--";
  }

  return date.toLocaleString();

}


function formatResponseTime(value) {

  if (value === null || value === undefined) {
    return "--";
  }

  return `${Number(value).toFixed(2)} ms`;

}


function History() {

  const { user, logout } = useAuth();

  const [monitors, setMonitors] = useState([]);

  const [selectedMonitorId, setSelectedMonitorId] = useState("");

  const [history, setHistory] = useState([]);

  const [statusFilter, setStatusFilter] = useState("all");

  const [loadingMonitors, setLoadingMonitors] = useState(true);

  const [loadingHistory, setLoadingHistory] = useState(false);

  const [refreshing, setRefreshing] = useState(false);

  const [error, setError] = useState("");


  // ========================================
  // LOAD MONITORS
  // ========================================

  useEffect(() => {

    let active = true;

    async function loadMonitors() {

      try {

        setLoadingMonitors(true);

        setError("");

        const data = await getMonitors();

        if (!active) {
          return;
        }

        const monitorList = Array.isArray(data) ? data : [];

        setMonitors(monitorList);

        if (monitorList.length > 0) {

          setSelectedMonitorId(monitorList[0].id);

        }

      } catch (err) {

        if (active) {
          setError(err.message);
        }

      } finally {

        if (active) {
          setLoadingMonitors(false);
        }

      }

    }

    loadMonitors();

    return () => {
      active = false;
    };

  }, []);


  // ========================================
  // LOAD SELECTED MONITOR HISTORY
  // ========================================

  useEffect(() => {

    if (!selectedMonitorId) {

      setHistory([]);

      return;

    }

    let active = true;

    async function loadHistory() {

      try {

        setLoadingHistory(true);

        setError("");

        const data = await getMonitorHistory(
          selectedMonitorId,
          100
        );

        if (active) {

          setHistory(
            Array.isArray(data) ? data : []
          );

        }

      } catch (err) {

        if (active) {

          setError(err.message);

          setHistory([]);

        }

      } finally {

        if (active) {
          setLoadingHistory(false);
        }

      }

    }

    loadHistory();

    return () => {
      active = false;
    };

  }, [selectedMonitorId]);


  // ========================================
  // SELECTED MONITOR
  // ========================================

  const selectedMonitor = useMemo(() => {

    return monitors.find(
      (monitor) => monitor.id === selectedMonitorId
    ) || null;

  }, [monitors, selectedMonitorId]);


  // ========================================
  // HISTORY STATISTICS
  // ========================================

  const statistics = useMemo(() => {

    const total = history.length;

    const successful = history.filter(
      (item) => item.is_success
    ).length;

    const failed = history.filter(
      (item) => !item.is_success
    ).length;

    const responseTimes = history
      .filter(
        (item) =>
          item.is_success &&
          item.response_time_ms !== null &&
          item.response_time_ms !== undefined
      )
      .map(
        (item) => Number(item.response_time_ms)
      );

    const averageResponseTime =
      responseTimes.length > 0
        ? responseTimes.reduce(
            (sum, value) => sum + value,
            0
          ) / responseTimes.length
        : null;

    return {
      total,
      successful,
      failed,
      averageResponseTime,
    };

  }, [history]);


  // ========================================
  // FILTER HISTORY
  // ========================================

  const filteredHistory = useMemo(() => {

    return history.filter((item) => {

      if (statusFilter === "success") {
        return item.is_success;
      }

      if (statusFilter === "failed") {
        return !item.is_success;
      }

      return true;

    });

  }, [history, statusFilter]);


  // ========================================
  // REFRESH HISTORY
  // ========================================

  async function refreshHistory() {

    if (!selectedMonitorId) {
      return;
    }

    try {

      setRefreshing(true);

      setError("");

      const data = await getMonitorHistory(
        selectedMonitorId,
        100
      );

      setHistory(
        Array.isArray(data) ? data : []
      );

    } catch (err) {

      setError(err.message);

    } finally {

      setRefreshing(false);

    }

  }


  // ========================================
  // LOGOUT
  // ========================================

  function handleLogout() {
    logout();
  }


  // ========================================
  // UI
  // ========================================

  return (

    <div className="app-container">

      {/* SIDEBAR */}

      <aside className="sidebar">

        <SidebarToggle />

        <div className="brand">

          <div className="brand-icon">
            T
          </div>

          <div>
            <h2>TraceForge</h2>
            <p>API Intelligence</p>
          </div>

        </div>


        <nav className="navigation">

          <p className="nav-heading">
            WORKSPACE
          </p>


          <NavLink to="/" end className={({ isActive }) =>
            isActive ? "nav-item active" : "nav-item"
          }>
            <span>▦</span>
            Dashboard
          </NavLink>


          <NavLink to="/monitors" className={({ isActive }) =>
            isActive ? "nav-item active" : "nav-item"
          }>
            <span>◎</span>
            Monitors
          </NavLink>


          <NavLink to="/history" className={({ isActive }) =>
            isActive ? "nav-item active" : "nav-item"
          }>
            <span>◷</span>
            Monitoring History
          </NavLink>


          <NavLink to="/analytics" className={({ isActive }) =>
            isActive ? "nav-item active" : "nav-item"
          }>
            <span>▥</span>
            Analytics
          </NavLink>


          <NavLink to="/incidents" className={({ isActive }) =>
            isActive ? "nav-item active" : "nav-item"
          }>
            <span>⚠</span>
            Incidents
          </NavLink>

          <NavLink to="/availability" className={({ isActive }) =>
            isActive ? "nav-item active" : "nav-item"
          }>
            Availability
          </NavLink>

          <NavLink to="/alerts" className={({ isActive }) =>
            isActive ? "nav-item active" : "nav-item"
          }>
            Alerts
          </NavLink>

          <NavLink to="/notifications" className={({ isActive }) =>
            isActive ? "nav-item active" : "nav-item"
          }>
            Notifications
          </NavLink>

          <NavLink to="/teams" className={({ isActive }) => isActive ? "nav-item active" : "nav-item"}>Teams</NavLink>
          <NavLink to="/reports" className={({ isActive }) => isActive ? "nav-item active" : "nav-item"}>Health Reports</NavLink>


          <p className="nav-heading account-heading">
            ACCOUNT
          </p>


          <div className="sidebar-footer">

            <div className="status-dot"></div>

            <span>TraceForge Platform</span>

          </div>

        </nav>

      </aside>


      {/* MAIN CONTENT */}

      <main className="main-content">

        {/* TOPBAR */}

        <header className="topbar">

          <div>

            <p className="breadcrumb">
              Workspace / Monitoring History
            </p>

            <h1>Monitoring History</h1>

          </div>


          <div className="topbar-right">

            <span className="environment-badge">
              DEVELOPMENT
            </span>


            <div className="profile-information">

              <div className="profile-avatar">
                {user?.name?.charAt(0)?.toUpperCase() || "U"}
              </div>

              <div className="profile-details">

                <strong>
                  {user?.name || "User"}
                </strong>

                <span>
                  {user?.email || ""}
                </span>

              </div>

            </div>


            <button
              className="logout-button"
              onClick={handleLogout}
            >
              Logout
            </button>

          </div>

        </header>


        {/* PAGE INTRO */}

        <section className="history-intro">

          <div>

            <h2>API Check History</h2>

            <p>
              Investigate previous API checks, failures and response performance.
            </p>

          </div>


          <button
            className="history-refresh-button"
            onClick={refreshHistory}
            disabled={!selectedMonitorId || refreshing || loadingHistory}
          >
            {refreshing ? "Refreshing..." : "↻ Refresh"}
          </button>

        </section>


        {/* MONITOR SELECTOR */}

        <section className="history-filter-card">

          <div>

            <label htmlFor="history-monitor">
              Select API Monitor
            </label>

            <select
              id="history-monitor"
              value={selectedMonitorId}
              onChange={(event) =>
                setSelectedMonitorId(event.target.value)
              }
              disabled={loadingMonitors || monitors.length === 0}
            >

              {loadingMonitors ? (

                <option value="">
                  Loading monitors...
                </option>

              ) : monitors.length === 0 ? (

                <option value="">
                  No monitors available
                </option>

              ) : (

                monitors.map((monitor) => (

                  <option
                    key={monitor.id}
                    value={monitor.id}
                  >
                    {monitor.name}
                  </option>

                ))

              )}

            </select>

          </div>


          {selectedMonitor && (

            <div className="history-monitor-information">

              <span>MONITOR URL</span>

              <strong>
                {selectedMonitor.url}
              </strong>

            </div>

          )}

        </section>


        {/* ERROR */}

        {error && (

          <div className="history-error">

            <strong>Unable to load monitoring history</strong>

            <p>{error}</p>

            <button onClick={refreshHistory}>
              Try Again
            </button>

          </div>

        )}


        {/* STATISTICS */}

        <section className="history-statistics">

          <div className="history-stat-card">

            <div className="history-stat-icon total">
              ◉
            </div>

            <div>
              <p>Total Checks</p>
              <h2>
                {loadingHistory ? "--" : statistics.total}
              </h2>
            </div>

          </div>


          <div className="history-stat-card">

            <div className="history-stat-icon success">
              ✓
            </div>

            <div>
              <p>Successful Checks</p>
              <h2>
                {loadingHistory ? "--" : statistics.successful}
              </h2>
            </div>

          </div>


          <div className="history-stat-card">

            <div className="history-stat-icon failed">
              !
            </div>

            <div>
              <p>Failed Checks</p>
              <h2>
                {loadingHistory ? "--" : statistics.failed}
              </h2>
            </div>

          </div>


          <div className="history-stat-card">

            <div className="history-stat-icon response">
              ↯
            </div>

            <div>
              <p>Average Response Time</p>
              <h2>
                {loadingHistory
                  ? "--"
                  : formatResponseTime(statistics.averageResponseTime)}
              </h2>
            </div>

          </div>

        </section>


        {/* HISTORY TABLE */}

        <section className="history-table-section">

          <div className="history-table-heading">

            <div>

              <h2>Monitoring Records</h2>

              <p>
                Latest 100 monitoring records for the selected monitor.
              </p>

            </div>


            <select
              value={statusFilter}
              onChange={(event) =>
                setStatusFilter(event.target.value)
              }
            >

              <option value="all">
                All Results
              </option>

              <option value="success">
                Successful
              </option>

              <option value="failed">
                Failed
              </option>

            </select>

          </div>


          {loadingMonitors || loadingHistory ? (

            <div className="history-empty-state">

              <div className="history-loader"></div>

              <p>Loading monitoring records...</p>

            </div>

          ) : error ? null : !selectedMonitor ? (

            <div className="history-empty-state">

              <h3>No monitors available</h3>

              <p>
                Create an API monitor before viewing monitoring history.
              </p>

            </div>

          ) : filteredHistory.length === 0 ? (

            <div className="history-empty-state">

              <div className="history-empty-icon">
                ◷
              </div>

              <h3>No monitoring records found</h3>

              <p>
                Run a manual check or wait for the scheduler to record a result.
              </p>

            </div>

          ) : (

            <div className="history-table-wrapper">

              <table className="history-table">

                <thead>

                  <tr>
                    <th>RESULT</th>
                    <th>HTTP STATUS</th>
                    <th>RESPONSE TIME</th>
                    <th>ERROR INFORMATION</th>
                    <th>CHECKED AT</th>
                  </tr>

                </thead>


                <tbody>

                  {filteredHistory.map((item) => (

                    <tr key={item.id}>

                      <td>

                        <span className={`history-status ${
                          item.is_success ? "success" : "failed"
                        }`}>

                          <span className="history-status-dot"></span>

                          {item.is_success ? "Success" : "Failed"}

                        </span>

                      </td>


                      <td>

                        {item.status_code ?? "--"}

                      </td>


                      <td>

                        {formatResponseTime(item.response_time_ms)}

                      </td>


                      <td>

                        <div className="history-error-text">
                          {item.error_message || "--"}
                        </div>

                      </td>


                      <td>

                        {formatDate(item.checked_at)}

                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

          )}

        </section>


        {/* FOOTER */}

        <footer className="footer">

          TraceForge © 2026 | API Monitoring & Incident Intelligence Platform

        </footer>

      </main>

    </div>

  );

}


export default History;