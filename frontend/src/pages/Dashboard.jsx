import { useCallback, useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import SidebarToggle from "../components/SidebarToggle";

import {
  getMonitors,
  getIncidents,
  getCurrentUser,
  getSystemHealth,
  logoutUser,
} from "../services/api";

import "./Dashboard.css";


function Dashboard() {
  const navigate = useNavigate();

  const [monitors, setMonitors] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [user, setUser] = useState(null);

  const [backendStatus, setBackendStatus] = useState("checking");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async (showLoading = false) => {
    if (showLoading) {
      setLoading(true);
    }

    setError("");

    try {
      const [monitorData, incidentData, userData] =
        await Promise.all([
          getMonitors(),
          getIncidents(),
          getCurrentUser(),
        ]);

      setMonitors(Array.isArray(monitorData) ? monitorData : []);
      setIncidents(Array.isArray(incidentData) ? incidentData : []);
      setUser(userData);
    } catch (err) {
      setError(err.message || "Unable to load dashboard information.");
    } finally {
      setLoading(false);
    }
  }, []);

  const checkBackendHealth = useCallback(async () => {
    try {
      const data = await getSystemHealth();

      setBackendStatus(
        data.status === "healthy" ? "healthy" : "unhealthy"
      );
    } catch {
      setBackendStatus("unhealthy");
    }
  }, []);

  useEffect(() => {
    loadDashboard(true);
    checkBackendHealth();

    const dashboardInterval = setInterval(() => {
      loadDashboard(false);
      checkBackendHealth();
    }, 30000);

    return () => clearInterval(dashboardInterval);
  }, [loadDashboard, checkBackendHealth]);

  const handleRefresh = () => {
    loadDashboard(true);
    checkBackendHealth();
  };

  const handleLogout = async () => {
    await logoutUser();
    navigate("/login");
    window.location.reload();
  };

  // Monitor statistics
  const totalMonitors = monitors.length;

  const upMonitors = monitors.filter(
    (monitor) => monitor.status?.toLowerCase() === "up"
  ).length;

  const downMonitors = monitors.filter(
    (monitor) => monitor.status?.toLowerCase() === "down"
  ).length;

  const pendingMonitors = monitors.filter(
    (monitor) => monitor.status?.toLowerCase() === "pending"
  ).length;

  // Incident statistics
  const openIncidents = incidents.filter(
    (incident) => incident.status === "open"
  ).length;

  const resolvedIncidents = incidents.filter(
    (incident) => incident.status === "resolved"
  ).length;

  // Latest incidents
  const recentIncidents = [...incidents]
    .sort(
      (a, b) =>
        new Date(b.started_at) - new Date(a.started_at)
    )
    .slice(0, 5);

  const formatDate = (date) => {
    if (!date) return "N/A";

    return new Date(date).toLocaleString();
  };

  const statusClass = (status) => {
    return status?.toLowerCase() || "pending";
  };

  return (
    <div className="dashboard-layout">

      {/* SIDEBAR */}
      <aside className="dashboard-sidebar">

        <SidebarToggle />

        <div className="dashboard-brand">
          <h2>TraceForge</h2>
          <span>API Monitoring Platform</span>
        </div>

        <nav className="dashboard-nav">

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

        <div className="dashboard-sidebar-bottom">

          <div className="dashboard-user">
            <strong>{user?.name || "User"}</strong>
            <span>{user?.email || ""}</span>
          </div>

          <button
            className="dashboard-logout"
            onClick={handleLogout}
          >
            Logout
          </button>

        </div>

      </aside>


      {/* MAIN CONTENT */}
      <main className="dashboard-main">

        <header className="dashboard-header">

          <div>
            <h1>Platform Overview</h1>
            <p>
              Monitor your APIs and track platform incidents.
            </p>
          </div>

          <button
            className="dashboard-refresh"
            onClick={handleRefresh}
            disabled={loading}
          >
            {loading ? "Refreshing..." : "Refresh"}
          </button>

        </header>


        {error && (
          <div className="dashboard-error">
            {error}
          </div>
        )}


        {/* MONITOR STATISTICS */}
        <section className="dashboard-section">

          <h2>Monitoring Overview</h2>

          <div className="dashboard-stats-grid">

            <div className="dashboard-stat-card">
              <span>Total Monitors</span>
              <h2>{totalMonitors}</h2>
              <small>Registered APIs</small>
            </div>

            <div className="dashboard-stat-card stat-up">
              <span>APIs UP</span>
              <h2>{upMonitors}</h2>
              <small>Working APIs</small>
            </div>

            <div className="dashboard-stat-card stat-down">
              <span>APIs DOWN</span>
              <h2>{downMonitors}</h2>
              <small>Failing APIs</small>
            </div>

            <div className="dashboard-stat-card stat-pending">
              <span>Pending</span>
              <h2>{pendingMonitors}</h2>
              <small>Not checked yet</small>
            </div>

          </div>

        </section>


        {/* INCIDENT STATISTICS */}
        <section className="dashboard-section">

          <h2>Incident Overview</h2>

          <div className="dashboard-stats-grid">

            <div className="dashboard-stat-card">
              <span>Total Incidents</span>
              <h2>{incidents.length}</h2>
              <small>All recorded incidents</small>
            </div>

            <div className="dashboard-stat-card stat-down">
              <span>Open Incidents</span>
              <h2>{openIncidents}</h2>
              <small>Require attention</small>
            </div>

            <div className="dashboard-stat-card stat-up">
              <span>Resolved Incidents</span>
              <h2>{resolvedIncidents}</h2>
              <small>Successfully recovered</small>
            </div>

          </div>

        </section>


        {/* RECENT INCIDENTS */}
        <section className="dashboard-section">

          <div className="dashboard-section-heading">
            <h2>Recent Incidents</h2>

            <Link to="/incidents">
              View All
            </Link>
          </div>

          <div className="dashboard-table-container">

            <table className="dashboard-table">

              <thead>
                <tr>
                  <th>Incident</th>
                  <th>Status</th>
                  <th>Failures</th>
                  <th>Started At</th>
                </tr>
              </thead>

              <tbody>

                {recentIncidents.length === 0 ? (

                  <tr>
                    <td colSpan="4" className="dashboard-empty">
                      No incidents recorded yet.
                    </td>
                  </tr>

                ) : (

                  recentIncidents.map((incident) => (

                    <tr key={incident.id}>

                      <td>
                        <strong>{incident.title}</strong>
                      </td>

                      <td>
                        <span
                          className={`dashboard-status ${statusClass(
                            incident.status
                          )}`}
                        >
                          {incident.status}
                        </span>
                      </td>

                      <td>{incident.failure_count}</td>

                      <td>{formatDate(incident.started_at)}</td>

                    </tr>

                  ))

                )}

              </tbody>

            </table>

          </div>

        </section>


        {/* SYSTEM STATUS */}
        <section className="dashboard-section">

          <h2>System Status</h2>

          <div className="dashboard-system-card">

            <div>
              <strong>TraceForge Backend</strong>
              <p>FastAPI application health</p>
            </div>

            <span
              className={`dashboard-status ${
                backendStatus === "healthy" ? "up" :
                backendStatus === "unhealthy" ? "down" :
                "pending"
              }`}
            >
              {backendStatus}
            </span>

          </div>

          <div className="dashboard-system-card">

            <div>
              <strong>Monitoring Platform</strong>
              <p>Registered API monitoring status</p>
            </div>

            <span
              className={`dashboard-status ${
                downMonitors > 0 ? "down" :
                totalMonitors > 0 ? "up" :
                "pending"
              }`}
            >
              {downMonitors > 0
                ? "Attention Required"
                : totalMonitors > 0
                  ? "Operational"
                  : "No Monitors"}
            </span>

          </div>

        </section>


        <footer className="dashboard-footer">
          TraceForge — API Monitoring & Incident Intelligence Platform
        </footer>

      </main>

    </div>
  );
}

export default Dashboard;