import { useCallback, useEffect, useState } from "react";
import { Link, NavLink, useNavigate, useParams } from "react-router-dom";
import SidebarToggle from "../components/SidebarToggle";

import {
  getMonitor,
  checkMonitor,
  getMonitorHistory,
  getMonitorAnalytics,
  getCurrentUser,
  logoutUser,
} from "../services/api";

import "./MonitorDetails.css";


function MonitorDetails() {
  const { monitorId } = useParams();
  const navigate = useNavigate();

  const [monitor, setMonitor] = useState(null);
  const [history, setHistory] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [user, setUser] = useState(null);

  const [loading, setLoading] = useState(true);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  const loadDetails = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const [
        monitorData,
        historyData,
        analyticsData,
        userData,
      ] = await Promise.all([
        getMonitor(monitorId),
        getMonitorHistory(monitorId, 20),
        getMonitorAnalytics(monitorId),
        getCurrentUser(),
      ]);

      setMonitor(monitorData);
      setHistory(Array.isArray(historyData) ? historyData : []);
      setAnalytics(analyticsData);
      setUser(userData);

    } catch (err) {
      setError(err.message || "Unable to load monitor details.");
    } finally {
      setLoading(false);
    }
  }, [monitorId]);

  useEffect(() => {
    loadDetails();
  }, [loadDetails]);

  const handleManualCheck = async () => {
    setChecking(true);
    setError("");
    setSuccessMessage("");

    try {
      await checkMonitor(monitorId);

      setSuccessMessage("Monitoring check completed successfully.");

      await loadDetails();

    } catch (err) {
      setError(err.message || "Monitoring check failed.");
    } finally {
      setChecking(false);
    }
  };

  const handleLogout = async () => {
    await logoutUser();
    navigate("/login");
    window.location.reload();
  };

  const formatDate = (date) => {
    if (!date) return "N/A";

    return new Date(date).toLocaleString();
  };

  const formatLatency = (value) => {
    if (value === null || value === undefined) {
      return "N/A";
    }

    return `${Number(value).toFixed(2)} ms`;
  };

  const getStatusClass = (status) => {
    return status?.toLowerCase() || "pending";
  };

  if (loading) {
    return (
      <div className="monitor-details-loading">
        Loading monitor details...
      </div>
    );
  }

  if (!monitor) {
    return (
      <div className="monitor-details-loading">
        <h2>Monitor not found</h2>
        <Link to="/monitors">Back to Monitors</Link>
      </div>
    );
  }

  return (
    <div className="monitor-details-layout">

      {/* SIDEBAR */}

      <aside className="monitor-details-sidebar">

        <SidebarToggle />

        <div className="monitor-details-brand">
          <h2>TraceForge</h2>
          <span>API Monitoring Platform</span>
        </div>

        <nav className="monitor-details-nav">

          <NavLink to="/" end>
            Dashboard
          </NavLink>

          <NavLink to="/monitors">
            Monitors
          </NavLink>

          <NavLink to="/history">
            Monitoring History
          </NavLink>

          <NavLink to="/analytics">
            Analytics
          </NavLink>

          <NavLink to="/incidents">
            Incidents
          </NavLink>

          <NavLink to="/availability">
            Availability
          </NavLink>

          <NavLink to="/alerts">
            Alerts
          </NavLink>

          <NavLink to="/notifications">
            Notifications
          </NavLink>

          <NavLink to="/teams">Teams</NavLink>

          <NavLink to="/reports">Health Reports</NavLink>

        </nav>

        <div className="monitor-details-user">
          <strong>{user?.name || "User"}</strong>
          <span>{user?.email || ""}</span>

          <button onClick={handleLogout}>
            Logout
          </button>
        </div>

      </aside>


      {/* MAIN CONTENT */}

      <main className="monitor-details-main">

        <div className="monitor-details-header">

          <div>
            <Link to="/monitors" className="monitor-back-link">
              ← Back to Monitors
            </Link>

            <h1>{monitor.name}</h1>

            <p>{monitor.url}</p>
          </div>

          <button
            onClick={handleManualCheck}
            disabled={checking}
            className="monitor-check-button"
          >
            {checking ? "Checking..." : "Check Now"}
          </button>

        </div>


        {error && (
          <div className="monitor-message error">
            {error}
          </div>
        )}

        {successMessage && (
          <div className="monitor-message success">
            {successMessage}
          </div>
        )}


        {/* MONITOR STATUS */}

        <section className="monitor-details-section">

          <h2>Monitor Information</h2>

          <div className="monitor-info-card">

            <div>
              <span>Current Status</span>

              <strong
                className={`monitor-detail-status ${getStatusClass(
                  monitor.status
                )}`}
              >
                {monitor.status}
              </strong>
            </div>

            <div>
              <span>Check Interval</span>
              <strong>{monitor.interval_seconds} seconds</strong>
            </div>

            <div>
              <span>Monitor ID</span>
              <strong>{monitor.id}</strong>
            </div>

            <div>
              <span>API URL</span>
              <strong className="monitor-url-value">
                {monitor.url}
              </strong>
            </div>

          </div>

        </section>


        {/* ANALYTICS */}

        <section className="monitor-details-section">

          <h2>Performance Overview</h2>

          <div className="monitor-performance-grid">

            <div className="monitor-performance-card">
              <span>Total Checks</span>
              <h2>{analytics?.total_checks ?? 0}</h2>
            </div>

            <div className="monitor-performance-card">
              <span>Successful Checks</span>
              <h2 className="performance-success">
                {analytics?.successful_checks ?? 0}
              </h2>
            </div>

            <div className="monitor-performance-card">
              <span>Failed Checks</span>
              <h2 className="performance-failure">
                {analytics?.failed_checks ?? 0}
              </h2>
            </div>

            <div className="monitor-performance-card">
              <span>Uptime</span>
              <h2>
                {analytics?.uptime_percentage != null
                  ? `${Number(analytics.uptime_percentage).toFixed(2)}%`
                  : "0%"}
              </h2>
            </div>

            <div className="monitor-performance-card">
              <span>Average Response</span>
              <h2>
                {formatLatency(analytics?.avg_response_time_ms)}
              </h2>
            </div>

            <div className="monitor-performance-card">
              <span>Minimum Response</span>
              <h2>
                {formatLatency(analytics?.min_response_time_ms)}
              </h2>
            </div>

            <div className="monitor-performance-card">
              <span>Maximum Response</span>
              <h2>
                {formatLatency(analytics?.max_response_time_ms)}
              </h2>
            </div>

          </div>

        </section>


        {/* HISTORY */}

        <section className="monitor-details-section">

          <div className="monitor-history-heading">

            <h2>Recent Monitoring History</h2>

            <Link to="/history">
              View Full History
            </Link>

          </div>

          <div className="monitor-history-container">

            <table className="monitor-history-table">

              <thead>
                <tr>
                  <th>Result</th>
                  <th>HTTP Status</th>
                  <th>Response Time</th>
                  <th>Checked At</th>
                </tr>
              </thead>

              <tbody>

                {history.length === 0 ? (

                  <tr>
                    <td colSpan="4" className="monitor-history-empty">
                      No monitoring history available.
                    </td>
                  </tr>

                ) : (

                  history.map((result) => (

                    <tr key={result.id}>

                      <td>
                        <span
                          className={`monitor-detail-status ${
                            result.is_success ? "up" : "down"
                          }`}
                        >
                          {result.is_success ? "Success" : "Failed"}
                        </span>
                      </td>

                      <td>{result.status_code ?? "N/A"}</td>

                      <td>
                        {formatLatency(result.response_time_ms)}
                      </td>

                      <td>{formatDate(result.checked_at)}</td>

                    </tr>

                  ))

                )}

              </tbody>

            </table>

          </div>

        </section>


        {/* QUICK LINKS */}

        <section className="monitor-details-section">

          <h2>Explore More</h2>

          <div className="monitor-quick-links">

            <Link to="/analytics">
              View Analytics
            </Link>

            <Link to="/history">
              View Monitoring History
            </Link>

            <Link to="/incidents">
              View Incidents
            </Link>

          </div>

        </section>


        <footer className="monitor-details-footer">
          TraceForge — API Monitoring & Incident Intelligence Platform
        </footer>

      </main>

    </div>
  );
}

export default MonitorDetails;