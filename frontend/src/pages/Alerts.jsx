import { useCallback, useEffect, useState } from "react";

import {
  AlertTriangle,
  CheckCircle,
  Clock,
  Activity,
  ShieldCheck,
  RefreshCw,
} from "lucide-react";

import AdminLayout from "../components/AdminLayout";

import {
  acknowledgeAlert,
  createAlertRule,
  deleteAlertRule,
  getAlertEvents,
  getAlertRules,
  getMonitors,
  resolveAlert,
  updateAlertRule,
} from "../services/api";

import "./Alerts.css";

function Alerts() {
  const [events, setEvents] = useState([]);
  const [rules, setRules] = useState([]);
  const [monitors, setMonitors] = useState([]);

  const [ruleForm, setRuleForm] = useState({
    monitor_id: "",
    name: "Failure alert",
    failure_threshold: 1,
    response_time_threshold_ms: "",
    cooldown_minutes: 15,
    notify_on_recovery: true,
  });

  const [savingRule, setSavingRule] = useState(false);
  const [editingRuleId, setEditingRuleId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedStatus, setSelectedStatus] = useState("all");
  const [refreshing, setRefreshing] = useState(false);

  const fetchAlerts = useCallback(async () => {
    try {
      setError("");
      setRefreshing(true);

      const [eventsData, rulesData, monitorsData] = await Promise.all([
        getAlertEvents(100),
        getAlertRules(),
        getMonitors(),
      ]);

      setEvents(Array.isArray(eventsData) ? eventsData : []);
      setRules(Array.isArray(rulesData) ? rulesData : []);
      setMonitors(Array.isArray(monitorsData) ? monitorsData : []);

      setRuleForm((current) => ({
        ...current,
        monitor_id: current.monitor_id || monitorsData[0]?.id || "",
      }));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchAlerts();
  }, [fetchAlerts]);

  const updateAlert = async (eventId, action) => {
    try {
      if (action === "acknowledge") {
        await acknowledgeAlert(eventId);
      } else if (action === "resolve") {
        await resolveAlert(eventId);
      } else {
        throw new Error("Unsupported alert action.");
      }

      await fetchAlerts();
    } catch (err) {
      setError(err.message);
    }
  };

  const createRule = async (event) => {
    event.preventDefault();

    setSavingRule(true);
    setError("");

    const payload = {
      monitor_id: ruleForm.monitor_id,
      name: ruleForm.name.trim(),
      enabled: editingRuleId
        ? rules.find((rule) => rule.id === editingRuleId)?.enabled ?? true
        : true,
      failure_threshold: Number(ruleForm.failure_threshold),
      response_time_threshold_ms: ruleForm.response_time_threshold_ms
        ? Number(ruleForm.response_time_threshold_ms)
        : null,
      cooldown_minutes: Number(ruleForm.cooldown_minutes),
      notify_on_recovery: ruleForm.notify_on_recovery,
    };

    try {
      if (editingRuleId) {
        await updateAlertRule(editingRuleId, payload);
      } else {
        await createAlertRule(payload);
      }

      setEditingRuleId(null);

      setRuleForm((current) => ({
        ...current,
        name: "Failure alert",
      }));

      await fetchAlerts();
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingRule(false);
    }
  };

  const toggleRule = async (rule) => {
    try {
      const updatedRule = await updateAlertRule(rule.id, {
        enabled: !rule.enabled,
      });

      setRules((current) =>
        current.map((item) =>
          item.id === updatedRule.id ? updatedRule : item
        )
      );
    } catch (err) {
      setError(err.message);
    }
  };

  const startEditingRule = (rule) => {
    setEditingRuleId(rule.id);

    setRuleForm({
      monitor_id: rule.monitor_id,
      name: rule.name,
      failure_threshold: rule.failure_threshold,
      response_time_threshold_ms: rule.response_time_threshold_ms ?? "",
      cooldown_minutes: rule.cooldown_minutes,
      notify_on_recovery: rule.notify_on_recovery,
    });
  };

  const cancelEditingRule = () => {
    setEditingRuleId(null);

    setRuleForm((current) => ({
      ...current,
      name: "Failure alert",
    }));
  };

  const removeRule = async (rule) => {
    const confirmed = window.confirm(
      `Delete "${rule.name}"? The backend also deletes this rule's alert events and linked notification history.`
    );

    if (!confirmed) return;

    try {
      setError("");

      await deleteAlertRule(rule.id);

      if (editingRuleId === rule.id) {
        cancelEditingRule();
      }

      await fetchAlerts();
    } catch (err) {
      setError(err.message);
    }
  };

  const filteredEvents = events.filter((event) => {
    if (selectedStatus === "all") {
      return true;
    }

    return event.status === selectedStatus;
  });

  const activeCount = events.filter(
    (event) => event.status === "active"
  ).length;

  const acknowledgedCount = events.filter(
    (event) => event.status === "acknowledged"
  ).length;

  const resolvedCount = events.filter(
    (event) => event.status === "resolved"
  ).length;

  const formatDate = (value) => {
    if (!value) return "N/A";

    return new Date(value).toLocaleString();
  };

  return (
    <AdminLayout title="Alert Management">
      <section className="alerts-page">
        <div className="alerts-heading">
          <div>
            <span className="alerts-eyebrow">
              MONITORING INTELLIGENCE
            </span>

            <p>
              Monitor failures, performance warnings, and recovery events.
            </p>
          </div>

          <button
            className="alerts-refresh"
            onClick={fetchAlerts}
            disabled={refreshing}
            type="button"
          >
            <RefreshCw size={16} />

            {refreshing ? "Refreshing..." : "Refresh"}
          </button>
        </div>

        {error && (
          <div className="alerts-error" role="alert">
            {error}
          </div>
        )}

        {loading ? (
          <div className="alerts-loading">
            Loading alert management...
          </div>
        ) : (
          <>
            <div className="alerts-stat-grid">
              <div className="alerts-stat-card">
                <div className="alerts-stat-icon active-icon">
                  <AlertTriangle size={20} />
                </div>

                <div>
                  <span>Active Alerts</span>
                  <h2>{activeCount}</h2>
                  <small>Require attention</small>
                </div>
              </div>

              <div className="alerts-stat-card">
                <div className="alerts-stat-icon acknowledged-icon">
                  <Clock size={20} />
                </div>

                <div>
                  <span>Acknowledged</span>
                  <h2>{acknowledgedCount}</h2>
                  <small>Being investigated</small>
                </div>
              </div>

              <div className="alerts-stat-card">
                <div className="alerts-stat-icon resolved-icon">
                  <CheckCircle size={20} />
                </div>

                <div>
                  <span>Resolved</span>
                  <h2>{resolvedCount}</h2>
                  <small>Successfully recovered</small>
                </div>
              </div>

              <div className="alerts-stat-card">
                <div className="alerts-stat-icon total-icon">
                  <Activity size={20} />
                </div>

                <div>
                  <span>Total Events</span>
                  <h2>{events.length}</h2>
                  <small>Recorded alert events</small>
                </div>
              </div>
            </div>

            <div className="alerts-content alert-rules-content">
              <div className="alerts-content-header">
                <div>
                  <h2>Alert Rules</h2>

                  <p>
                    Rules are evaluated after each saved monitoring result.
                    Incidents do not create alert events unless a rule matches.
                  </p>
                </div>
              </div>

              {monitors.length === 0 ? (
                <div className="alerts-empty">
                  No monitors are available for alert rules.
                </div>
              ) : (
                <form className="alert-rule-form" onSubmit={createRule}>
                  <label>
                    Monitor

                    <select
                      value={ruleForm.monitor_id}
                      onChange={(event) =>
                        setRuleForm((current) => ({
                          ...current,
                          monitor_id: event.target.value,
                        }))
                      }
                      required
                    >
                      {monitors.map((monitor) => (
                        <option key={monitor.id} value={monitor.id}>
                          {monitor.name}
                        </option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Rule name

                    <input
                      value={ruleForm.name}
                      onChange={(event) =>
                        setRuleForm((current) => ({
                          ...current,
                          name: event.target.value,
                        }))
                      }
                      minLength={2}
                      maxLength={150}
                      required
                    />
                  </label>

                  <label>
                    Consecutive failures

                    <input
                      type="number"
                      min="1"
                      max="100"
                      value={ruleForm.failure_threshold}
                      onChange={(event) =>
                        setRuleForm((current) => ({
                          ...current,
                          failure_threshold: event.target.value,
                        }))
                      }
                      required
                    />
                  </label>

                  <label>
                    Slow response threshold (ms, optional)

                    <input
                      type="number"
                      min="1"
                      value={ruleForm.response_time_threshold_ms}
                      onChange={(event) =>
                        setRuleForm((current) => ({
                          ...current,
                          response_time_threshold_ms: event.target.value,
                        }))
                      }
                    />
                  </label>

                  <label>
                    Cooldown (minutes)

                    <input
                      type="number"
                      min="1"
                      max="1440"
                      value={ruleForm.cooldown_minutes}
                      onChange={(event) =>
                        setRuleForm((current) => ({
                          ...current,
                          cooldown_minutes: event.target.value,
                        }))
                      }
                      required
                    />
                  </label>

                  <label className="alert-rule-recovery-option">
                    <input
                      type="checkbox"
                      checked={ruleForm.notify_on_recovery}
                      onChange={(event) =>
                        setRuleForm((current) => ({
                          ...current,
                          notify_on_recovery: event.target.checked,
                        }))
                      }
                    />

                    Email on recovery
                  </label>

                  <div className="alert-rule-form-actions">
                    <button
                      className="alert-rule-submit"
                      type="submit"
                      disabled={savingRule || !ruleForm.monitor_id}
                    >
                      {savingRule
                        ? "Saving rule..."
                        : editingRuleId
                          ? "Save changes"
                          : "Add alert rule"}
                    </button>

                    {editingRuleId && (
                      <button
                        className="alert-rule-cancel"
                        type="button"
                        onClick={cancelEditingRule}
                      >
                        Cancel edit
                      </button>
                    )}
                  </div>
                </form>
              )}

              {rules.length === 0 ? (
                <div className="alerts-empty alert-rules-empty">
                  No alert rules are configured. Add a rule above; events are
                  created only when a later monitoring result meets its
                  condition.
                </div>
              ) : (
                <div className="alerts-table-wrapper">
                  <table className="alerts-table alert-rules-table">
                    <thead>
                      <tr>
                        <th>Rule</th>
                        <th>Monitor</th>
                        <th>Condition</th>
                        <th>Cooldown</th>
                        <th>Status</th>
                        <th>Action</th>
                      </tr>
                    </thead>

                    <tbody>
                      {rules.map((rule) => (
                        <tr key={rule.id}>
                          <td>{rule.name}</td>

                          <td>
                            {monitors.find(
                              (monitor) => monitor.id === rule.monitor_id
                            )?.name || rule.monitor_id}
                          </td>

                          <td>
                            {rule.failure_threshold} consecutive failure(s)

                            {rule.response_time_threshold_ms
                              ? ` or response ≥ ${rule.response_time_threshold_ms} ms`
                              : ""}
                          </td>

                          <td>{rule.cooldown_minutes} min</td>

                          <td>
                            <span
                              className={`alert-status ${
                                rule.enabled ? "active" : "disabled"
                              }`}
                            >
                              {rule.enabled ? "Enabled" : "Disabled"}
                            </span>
                          </td>

                          <td>
                            <div className="alert-actions">
                              <button
                                type="button"
                                onClick={() => startEditingRule(rule)}
                              >
                                Edit
                              </button>

                              <button
                                type="button"
                                onClick={() => toggleRule(rule)}
                              >
                                {rule.enabled ? "Disable" : "Enable"}
                              </button>

                              <button
                                type="button"
                                className="alert-rule-delete"
                                onClick={() => removeRule(rule)}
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
            </div>

            <div className="alerts-content">
              <div className="alerts-content-header">
                <div>
                  <h2>Alert History</h2>

                  <p>
                    Review and manage monitoring alerts.
                  </p>
                </div>

                <select
                  value={selectedStatus}
                  onChange={(event) =>
                    setSelectedStatus(event.target.value)
                  }
                  aria-label="Filter alert history by status"
                >
                  <option value="all">All Alerts</option>
                  <option value="active">Active</option>
                  <option value="acknowledged">Acknowledged</option>
                  <option value="resolved">Resolved</option>
                </select>
              </div>

              {filteredEvents.length === 0 ? (
                <div className="alerts-empty">
                  <ShieldCheck size={42} />

                  <h3>No alerts found</h3>

                  <p>
                    No alert events match your selected filter.
                  </p>
                </div>
              ) : (
                <div className="alerts-table-wrapper">
                  <table className="alerts-table">
                    <thead>
                      <tr>
                        <th>Alert</th>
                        <th>Type</th>
                        <th>Severity</th>
                        <th>Status</th>
                        <th>Triggered</th>
                        <th>Actions</th>
                      </tr>
                    </thead>

                    <tbody>
                      {filteredEvents.map((event) => (
                        <tr key={event.id}>
                          <td>
                            <div className="alert-message">
                              {event.message}
                            </div>

                            <small>
                              Monitor ID: {event.monitor_id}
                            </small>
                          </td>

                          <td>
                            {event.event_type.replaceAll("_", " ")}
                          </td>

                          <td>
                            <span
                              className={`alert-severity ${event.severity}`}
                            >
                              {event.severity}
                            </span>
                          </td>

                          <td>
                            <span
                              className={`alert-status ${event.status}`}
                            >
                              {event.status}
                            </span>
                          </td>

                          <td>{formatDate(event.triggered_at)}</td>

                          <td>
                            <div className="alert-actions">
                              {event.status === "active" && (
                                <button
                                  type="button"
                                  onClick={() =>
                                    updateAlert(event.id, "acknowledge")
                                  }
                                >
                                  Acknowledge
                                </button>
                              )}

                              {event.status !== "resolved" && (
                                <button
                                  type="button"
                                  className="resolve-action"
                                  onClick={() =>
                                    updateAlert(event.id, "resolve")
                                  }
                                >
                                  Resolve
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </>
        )}
      </section>
    </AdminLayout>
  );
}

export default Alerts;