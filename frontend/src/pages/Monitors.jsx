import { useEffect, useState } from "react";

import {
  Link,
  NavLink,
  useNavigate,
} from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import SidebarToggle from "../components/SidebarToggle";

import {
  getMonitors,
  createMonitor,
  updateMonitor,
  deleteMonitor,
  getCurrentUser,
  getTeams,
} from "../services/api";

import "./Monitors.css";


const initialForm = {
  name: "",
  url: "",
  interval_seconds: 60,
  enabled: true,
  timeout_seconds: 10,
  max_retries: 3,
  team_id: "",
};


function Monitors() {

  const navigate = useNavigate();
  const { logout } = useAuth();

  const [monitors, setMonitors] = useState([]);

  const [user, setUser] = useState(null);
  const [teams, setTeams] = useState([]);

  const [loading, setLoading] = useState(true);

  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");

  const [success, setSuccess] = useState("");

  const [showModal, setShowModal] = useState(false);

  const [editingId, setEditingId] = useState(null);

  const [form, setForm] = useState(initialForm);


  // LOAD DATA

  async function loadData() {

    try {

      setError("");

      const [monitorData, userData, teamData] = await Promise.all([
        getMonitors(),
        getCurrentUser(),
        getTeams(),
      ]);

      setMonitors(monitorData);

      setUser(userData);
      setTeams(Array.isArray(teamData) ? teamData : []);

    } catch (err) {

      setError(err.message);

    } finally {

      setLoading(false);

    }
  }


  useEffect(() => {

    loadData();

  }, []);


  // FORM INPUT HANDLER

  function handleChange(event) {

    const { name, value, type, checked } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: type === "checkbox"
        ? checked
        : value,
    }));
  }


  // OPEN CREATE MODAL

  function openCreateModal() {

    setEditingId(null);

    setForm(initialForm);

    setError("");

    setSuccess("");

    setShowModal(true);
  }


  // OPEN EDIT MODAL

  function openEditModal(monitor) {

    setEditingId(monitor.id);

    setForm({
      name: monitor.name,
      url: monitor.url,
      interval_seconds: monitor.interval_seconds,
      enabled: monitor.enabled,
      timeout_seconds: monitor.timeout_seconds,
      max_retries: monitor.max_retries,
      team_id: monitor.team_id || "",
    });

    setError("");

    setSuccess("");

    setShowModal(true);
  }


  // SAVE MONITOR

  async function handleSubmit(event) {

    event.preventDefault();

    setSaving(true);

    setError("");

    setSuccess("");

    const payload = {
      name: form.name.trim(),
      url: form.url.trim(),
      interval_seconds: Number(form.interval_seconds),
      enabled: form.enabled,
      timeout_seconds: Number(form.timeout_seconds),
      max_retries: Number(form.max_retries),
      team_id: form.team_id || null,
    };

    try {

      if (editingId) {

        await updateMonitor(editingId, payload);

        setSuccess("Monitor updated successfully.");

      } else {

        await createMonitor(payload);

        setSuccess("Monitor created successfully.");

      }

      setShowModal(false);

      setForm(initialForm);

      setEditingId(null);

      await loadData();

    } catch (err) {

      setError(err.message);

    } finally {

      setSaving(false);

    }
  }


  // PAUSE / RESUME MONITOR

  async function toggleMonitor(monitor) {

    const action = monitor.enabled
      ? "pause"
      : "resume";

    const confirmed = window.confirm(
      `Are you sure you want to ${action} ${monitor.name}?`
    );

    if (!confirmed) return;

    try {

      setError("");

      await updateMonitor(monitor.id, {
        enabled: !monitor.enabled,
      });

      setSuccess(
        `Monitor ${action}d successfully.`
      );

      await loadData();

    } catch (err) {

      setError(err.message);

    }
  }


  // DELETE MONITOR

  async function handleDelete(monitor) {

    const confirmed = window.confirm(
      `Delete "${monitor.name}" permanently? This also removes its associated monitoring history and incidents.`
    );

    if (!confirmed) return;

    try {

      setError("");

      await deleteMonitor(monitor.id);

      setSuccess("Monitor deleted successfully.");

      await loadData();

    } catch (err) {

      setError(err.message);

    }
  }


  // LOGOUT

  function handleLogout() {

    logout();

    navigate("/login");

  }


  // SUMMARY COUNTS

  const totalMonitors = monitors.length;

  const enabledMonitors = monitors.filter(
    (monitor) => monitor.enabled
  ).length;

  const pausedMonitors = monitors.filter(
    (monitor) => !monitor.enabled
  ).length;

  const downMonitors = monitors.filter(
    (monitor) =>
      monitor.enabled && monitor.status === "down"
  ).length;


  return (

    <div className="monitor-layout">

      {/* SIDEBAR */}

      <aside className="monitor-sidebar">

        <SidebarToggle />

        <div className="monitor-brand">
          <h2>TraceForge</h2>
          <span>API Intelligence Platform</span>
        </div>

        <nav className="monitor-navigation">

          <NavLink to="/" end>Dashboard</NavLink>

          <NavLink to="/monitors">Monitors</NavLink>

          <NavLink to="/history">History</NavLink>

          <NavLink to="/analytics">Analytics</NavLink>

          <NavLink to="/incidents">Incidents</NavLink>

          <NavLink to="/availability">Availability</NavLink>

          <NavLink to="/alerts">Alerts</NavLink>

          <NavLink to="/notifications">Notifications</NavLink>

          <NavLink to="/teams">Teams</NavLink>

          <NavLink to="/reports">Health Reports</NavLink>

        </nav>

        <div className="monitor-sidebar-bottom">

          <p>{user?.name || "User"}</p>

          <button onClick={handleLogout}>
            Logout
          </button>

        </div>

      </aside>


      {/* MAIN CONTENT */}

      <main className="monitor-main">

        <header className="monitor-header">

          <div>
            <h1>API Monitors</h1>

            <p>
              Manage endpoints and reliability configurations.
            </p>
          </div>

          <button
            className="monitor-primary-button"
            onClick={openCreateModal}
          >
            + Add Monitor
          </button>

        </header>


        {/* ALERTS */}

        {error && (
          <div className="monitor-alert error">
            {error}
          </div>
        )}

        {success && (
          <div className="monitor-alert success">
            {success}
          </div>
        )}


        {/* SUMMARY CARDS */}

        <section className="monitor-summary">

          <div className="summary-card">
            <span>Total Monitors</span>
            <h2>{totalMonitors}</h2>
          </div>

          <div className="summary-card">
            <span>Enabled</span>
            <h2>{enabledMonitors}</h2>
          </div>

          <div className="summary-card">
            <span>Paused</span>
            <h2>{pausedMonitors}</h2>
          </div>

          <div className="summary-card">
            <span>Down</span>
            <h2>{downMonitors}</h2>
          </div>

        </section>


        {/* MONITOR TABLE */}

        <section className="monitor-table-section">

          <div className="monitor-table-heading">

            <h2>All Monitors</h2>

            <button
              className="monitor-refresh-button"
              onClick={loadData}
              disabled={loading}
            >
              Refresh
            </button>

          </div>


          {loading ? (

            <div className="monitor-empty">
              Loading monitors...
            </div>

          ) : monitors.length === 0 ? (

            <div className="monitor-empty">

              <h3>No monitors found</h3>

              <p>
                Add your first API endpoint to start monitoring.
              </p>

              <button
                className="monitor-primary-button"
                onClick={openCreateModal}
              >
                Create Monitor
              </button>

            </div>

          ) : (

            <div className="monitor-table-wrapper">

              <table className="monitor-table">

                <thead>

                  <tr>
                    <th>Monitor</th>
                    <th>Status</th>
                    <th>Monitoring</th>
                    <th>Interval</th>
                    <th>Timeout</th>
                    <th>Retries</th>
                    <th>Actions</th>
                  </tr>

                </thead>

                <tbody>

                  {monitors.map((monitor) => (

                    <tr key={monitor.id}>

                      <td>

                        <div className="monitor-name">

                          <strong>{monitor.name}</strong>

                          <span title={monitor.url}>
                            {monitor.url}
                          </span>

                        </div>

                      </td>


                      <td>

                        <span
                          className={`status-badge ${
                            monitor.status === "up"
                              ? "status-up"
                              : monitor.status === "down"
                                ? "status-down"
                                : "status-pending"
                          }`}
                        >
                          {monitor.status}
                        </span>

                      </td>


                      <td>

                        <span
                          className={`enabled-badge ${
                            monitor.enabled
                              ? "enabled"
                              : "paused"
                          }`}
                        >
                          {monitor.enabled
                            ? "Enabled"
                            : "Paused"}
                        </span>

                      </td>


                      <td>
                        {monitor.interval_seconds}s
                      </td>


                      <td>
                        {monitor.timeout_seconds}s
                      </td>


                      <td>
                        {monitor.max_retries}
                      </td>


                      <td>

                        <div className="monitor-actions">

                          <Link
                            className="action-link"
                            to={`/monitors/${monitor.id}`}
                          >
                            View
                          </Link>

                          <button
                            className="action-edit"
                            onClick={() => openEditModal(monitor)}
                          >
                            Edit
                          </button>

                          <button
                            className="action-toggle"
                            onClick={() => toggleMonitor(monitor)}
                          >
                            {monitor.enabled
                              ? "Pause"
                              : "Resume"}
                          </button>

                          <button
                            className="action-delete"
                            onClick={() => handleDelete(monitor)}
                          >
                            Delete
                          </button>

                        </div>

                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

          )}

        </section>

      </main>


      {/* CREATE / EDIT MODAL */}

      {showModal && (

        <div
          className="monitor-modal-overlay"
          onClick={(event) => {
            if (event.target === event.currentTarget) {
              setShowModal(false);
            }
          }}
        >

          <div className="monitor-modal">

            <div className="modal-heading">

              <div>

                <h2>
                  {editingId
                    ? "Edit Monitor"
                    : "Create Monitor"}
                </h2>

                <p>
                  Configure your API monitoring settings.
                </p>

              </div>

              <button
                className="modal-close"
                type="button"
                onClick={() => setShowModal(false)}
              >
                ×
              </button>

            </div>


            <form onSubmit={handleSubmit}>

              <label>
                Monitor Name

                <input
                  name="name"
                  type="text"
                  value={form.name}
                  onChange={handleChange}
                  minLength="2"
                  maxLength="100"
                  placeholder="Example: Payment API"
                  required
                />

              </label>


              <label>
                API URL

                <input
                  name="url"
                  type="url"
                  value={form.url}
                  onChange={handleChange}
                  placeholder="https://example.com/api"
                  required
                />

              </label>


              <label>
                Team access

                <select
                  name="team_id"
                  value={form.team_id}
                  onChange={handleChange}
                >
                  <option value="">Personal — only me</option>
                  {teams.map((team) => (
                    <option key={team.id} value={team.id}>
                      {team.name} ({team.role})
                    </option>
                  ))}
                </select>

                <small>Team members can view this monitor and its history; management actions remain role-restricted.</small>

              </label>


              <div className="form-grid">

                <label>
                  Monitoring Interval

                  <select
                    name="interval_seconds"
                    value={form.interval_seconds}
                    onChange={handleChange}
                  >
                    <option value="30">30 seconds</option>
                    <option value="60">60 seconds</option>
                    <option value="120">2 minutes</option>
                    <option value="300">5 minutes</option>
                    <option value="600">10 minutes</option>
                    <option value="1800">30 minutes</option>
                    <option value="3600">1 hour</option>
                  </select>

                </label>


                <label>
                  Request Timeout

                  <select
                    name="timeout_seconds"
                    value={form.timeout_seconds}
                    onChange={handleChange}
                  >
                    <option value="3">3 seconds</option>
                    <option value="5">5 seconds</option>
                    <option value="10">10 seconds</option>
                    <option value="15">15 seconds</option>
                    <option value="20">20 seconds</option>
                    <option value="30">30 seconds</option>
                    <option value="60">60 seconds</option>
                  </select>

                </label>

              </div>


              <label>
                Maximum Total Attempts

                <select
                  name="max_retries"
                  value={form.max_retries}
                  onChange={handleChange}
                >
                  <option value="1">1 attempt</option>
                  <option value="2">2 attempts</option>
                  <option value="3">3 attempts</option>
                  <option value="4">4 attempts</option>
                  <option value="5">5 attempts</option>
                </select>

                <small>
                  Includes the initial request.
                </small>

              </label>


              <label className="monitor-checkbox">

                <input
                  type="checkbox"
                  name="enabled"
                  checked={form.enabled}
                  onChange={handleChange}
                />

                Enable scheduled monitoring

              </label>


              <div className="modal-actions">

                <button
                  type="button"
                  className="modal-cancel"
                  onClick={() => setShowModal(false)}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="monitor-primary-button"
                  disabled={saving}
                >
                  {saving
                    ? "Saving..."
                    : editingId
                      ? "Save Changes"
                      : "Create Monitor"}
                </button>

              </div>

            </form>

          </div>

        </div>

      )}

    </div>

  );

}


export default Monitors;