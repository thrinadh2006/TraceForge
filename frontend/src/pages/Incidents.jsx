import {
  useEffect,
  useMemo,
  useState
} from "react";

import AdminLayout from "../components/AdminLayout";

import {
  getIncidents,
  getIncident,
  getMonitors,
  getIncidentStatistics,
  acknowledgeIncident,
  resolveIncident
} from "../services/api";

import "./Incidents.css";


function formatDate(value) {
  if (!value) return "--";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "--";

  return date.toLocaleString();
}


function getDuration(startedAt, resolvedAt) {
  if (!startedAt) return "--";

  const start = new Date(startedAt);

  const end = resolvedAt
    ? new Date(resolvedAt)
    : new Date();

  const difference = Math.max(0, end - start);

  const minutes = Math.floor(difference / 60000);

  const hours = Math.floor(minutes / 60);

  const days = Math.floor(hours / 24);

  if (days > 0) {
    return `${days}d ${hours % 24}h`;
  }

  if (hours > 0) {
    return `${hours}h ${minutes % 60}m`;
  }

  return `${minutes}m`;
}


function getSeverityClass(severity) {
  return `severity-badge ${severity || "medium"}`;
}


function Incidents() {

  const [incidents, setIncidents] = useState([]);

  const [monitors, setMonitors] = useState([]);

  const [statistics, setStatistics] = useState(null);

  const [selectedIncident, setSelectedIncident] = useState(null);

  const [statusFilter, setStatusFilter] = useState("all");

  const [severityFilter, setSeverityFilter] = useState("all");

  const [errorTypeFilter, setErrorTypeFilter] = useState("all");

  const [monitorFilter, setMonitorFilter] = useState("all");

  const [loading, setLoading] = useState(true);

  const [detailsLoading, setDetailsLoading] = useState(false);

  const [refreshing, setRefreshing] = useState(false);

  const [error, setError] = useState("");

  const [detailsError, setDetailsError] = useState("");


  // LOAD DATA

  async function loadData(isRefresh = false) {

    try {

      if (isRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      setError("");

      const [
        incidentData,
        monitorData,
        statisticsData
      ] = await Promise.all([
        getIncidents(),
        getMonitors(),
        getIncidentStatistics()
      ]);

      setIncidents(
        Array.isArray(incidentData)
          ? incidentData
          : []
      );

      setMonitors(
        Array.isArray(monitorData)
          ? monitorData
          : []
      );

      setStatistics(statisticsData);

    } catch (err) {

      setError(err.message);

    } finally {

      setLoading(false);

      setRefreshing(false);

    }
  }


  useEffect(() => {
    loadData();
  }, []);


  // FILTER INCIDENTS

  const filteredIncidents = useMemo(() => {

    return incidents.filter((incident) => {

      const matchesStatus =
        statusFilter === "all" ||
        incident.status === statusFilter;

      const matchesSeverity =
        severityFilter === "all" ||
        incident.severity === severityFilter;

      const matchesErrorType =
        errorTypeFilter === "all" ||
        incident.error_type === errorTypeFilter;

      const matchesMonitor =
        monitorFilter === "all" ||
        incident.monitor_id === monitorFilter;

      return (
        matchesStatus &&
        matchesSeverity &&
        matchesErrorType &&
        matchesMonitor
      );

    });

  }, [
    incidents,
    statusFilter,
    severityFilter,
    errorTypeFilter,
    monitorFilter
  ]);


  // MONITOR NAME

  function getMonitorName(monitorId) {

    const monitor = monitors.find(
      (item) => item.id === monitorId
    );

    return monitor?.name || "Unknown Monitor";
  }


  // OPEN DETAILS

  async function openIncident(incidentId) {

    try {

      setDetailsLoading(true);

      setDetailsError("");

      setSelectedIncident(null);

      const data = await getIncident(incidentId);

      setSelectedIncident(data);

    } catch (err) {

      setDetailsError(err.message);

    } finally {

      setDetailsLoading(false);

    }
  }


  // CLOSE DETAILS

  function closeDetails() {

    setSelectedIncident(null);

    setDetailsError("");

  }


  // UPDATE INCIDENT STATUS

  async function updateIncidentStatus(action) {

    if (!selectedIncident) return;

    try {

      setDetailsError("");

      setDetailsLoading(true);

      const updated = action === "resolve"
        ? await resolveIncident(selectedIncident.id)
        : await acknowledgeIncident(selectedIncident.id);

      setSelectedIncident(updated);

      await loadData(false);

    } catch (err) {

      setDetailsError(err.message);

    } finally {

      setDetailsLoading(false);

    }
  }


  // PAGE UI

  return (

    <AdminLayout title="Incident Intelligence">

      <section className="incidents-page">

        {/* INTRO */}

        <section className="incident-intro">

          <div>

            <h2>Incident Overview</h2>

            <p>
              Detect, classify and investigate API failures.
            </p>

          </div>

          <button
            className="incident-refresh-button"
            onClick={() => loadData(true)}
            disabled={refreshing}
          >
            {refreshing ? "Refreshing..." : "↻ Refresh"}
          </button>

        </section>


        {/* ERROR */}

        {error && (

          <div className="incident-error">

            <strong>Unable to load incidents</strong>

            <p>{error}</p>

            <button onClick={() => loadData(true)}>
              Try Again
            </button>

          </div>

        )}


        {/* STATISTICS */}

        <section className="incident-statistics">

          <div className="incident-stat-card">

            <div className="incident-stat-icon total-icon">
              ◉
            </div>

            <div>
              <p>Total Incidents</p>

              <h2>
                {loading ? "--" : statistics?.total_incidents ?? 0}
              </h2>
            </div>

          </div>


          <div className="incident-stat-card">

            <div className="incident-stat-icon open-icon">
              !
            </div>

            <div>
              <p>Open Incidents</p>

              <h2>
                {loading ? "--" : statistics?.open_incidents ?? 0}
              </h2>
            </div>

          </div>


          <div className="incident-stat-card">

            <div className="incident-stat-icon resolved-icon">
              ✓
            </div>

            <div>
              <p>Resolved Incidents</p>

              <h2>
                {loading ? "--" : statistics?.resolved_incidents ?? 0}
              </h2>
            </div>

          </div>


          <div className="incident-stat-card">

            <div className="incident-stat-icon failure-icon">
              ↯
            </div>

            <div>
              <p>Total Failures</p>

              <h2>
                {loading ? "--" : statistics?.total_failures ?? 0}
              </h2>
            </div>

          </div>

        </section>


        {/* SEVERITY SUMMARY */}

        <section className="severity-section">

          <div className="severity-heading">

            <h2>Severity Distribution</h2>

            <span>All recorded incidents</span>

          </div>


          <div className="severity-grid">

            {["critical", "high", "medium", "low"].map((level) => (

              <div
                key={level}
                className={`severity-card ${level}`}
              >

                <span>{level}</span>

                <strong>
                  {loading
                    ? "--"
                    : statistics?.severity_breakdown?.[level] ?? 0}
                </strong>

              </div>

            ))}

          </div>

        </section>


        {/* ERROR CATEGORY SUMMARY */}

        <section className="error-category-section">

          <h2>Failure Categories</h2>

          <div className="error-category-grid">

            {Object.entries(
              statistics?.error_type_breakdown || {}
            ).map(([type, count]) => (

              <button
                key={type}
                className="error-category-card"
                onClick={() => setErrorTypeFilter(
                  errorTypeFilter === type ? "all" : type
                )}
              >

                <span>
                  {type.replaceAll("_", " ")}
                </span>

                <strong>{count}</strong>

              </button>

            ))}

            {!loading &&
              Object.keys(
                statistics?.error_type_breakdown || {}
              ).length === 0 && (

                <p className="category-empty">
                  No failure categories recorded.
                </p>

              )}

          </div>

        </section>


        {/* INCIDENT TABLE */}

        <section className="incident-table-section">

          <div className="incident-table-heading">

            <div>

              <h2>Incident Records</h2>

              <p>
                Review failures and investigate their causes.
              </p>

            </div>


            <div className="incident-filters">

              <select
                value={statusFilter}
                onChange={(event) =>
                  setStatusFilter(event.target.value)
                }
              >
                <option value="all">All Statuses</option>
                <option value="open">Open</option>
                <option value="resolved">Resolved</option>
              </select>


              <select
                value={severityFilter}
                onChange={(event) =>
                  setSeverityFilter(event.target.value)
                }
              >
                <option value="all">All Severities</option>
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>


              <select
                value={errorTypeFilter}
                onChange={(event) =>
                  setErrorTypeFilter(event.target.value)
                }
              >
                <option value="all">All Error Types</option>
                <option value="server_error">Server Error</option>
                <option value="client_error">Client Error</option>
                <option value="timeout">Timeout</option>
                <option value="connection_error">Connection Error</option>
                <option value="request_error">Request Error</option>
                <option value="unknown">Unknown</option>
              </select>


              <select
                value={monitorFilter}
                onChange={(event) =>
                  setMonitorFilter(event.target.value)
                }
              >

                <option value="all">All Monitors</option>

                {monitors.map((monitor) => (

                  <option
                    key={monitor.id}
                    value={monitor.id}
                  >
                    {monitor.name}
                  </option>

                ))}

              </select>

            </div>

          </div>


          {loading ? (

            <div className="incident-empty-state">
              Loading incident records...
            </div>

          ) : !error && filteredIncidents.length === 0 ? (

            <div className="incident-empty-state">

              <h3>No incidents found</h3>

              <p>
                No incidents match your selected filters.
              </p>

            </div>

          ) : !error ? (

            <div className="incident-table-wrapper">

              <table className="incident-table">

                <thead>

                  <tr>
                    <th>INCIDENT</th>
                    <th>MONITOR</th>
                    <th>SEVERITY</th>
                    <th>ERROR TYPE</th>
                    <th>HTTP</th>
                    <th>STATUS</th>
                    <th>FAILURES</th>
                    <th>STARTED</th>
                    <th>ACTION</th>
                  </tr>

                </thead>


                <tbody>

                  {filteredIncidents.map((incident) => (

                    <tr key={incident.id}>

                      <td>

                        <div className="incident-title-cell">

                          <strong>{incident.title}</strong>

                          <span>
                            {incident.id.slice(0, 8)}...
                          </span>

                        </div>

                      </td>

                      <td>
                        {getMonitorName(incident.monitor_id)}
                      </td>

                      <td>

                        <span className={getSeverityClass(incident.severity)}>
                          {incident.severity}
                        </span>

                      </td>

                      <td>
                        {incident.error_type?.replaceAll("_", " ")}
                      </td>

                      <td>
                        {incident.status_code ?? "--"}
                      </td>

                      <td>

                        <span className={`incident-status ${incident.status}`}>
                          {incident.status}
                        </span>

                      </td>

                      <td>
                        {incident.failure_count}
                      </td>

                      <td>
                        {formatDate(incident.started_at)}
                      </td>

                      <td>

                        <button
                          className="incident-view-button"
                          onClick={() => openIncident(incident.id)}
                        >
                          Investigate →
                        </button>

                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

          ) : null}

        </section>


        {/* INCIDENT DETAILS PANEL */}

        {(detailsLoading || detailsError || selectedIncident) && (

          <div
            className="incident-details-overlay"
            onClick={(event) => {
              if (event.target === event.currentTarget) {
                closeDetails();
              }
            }}
          >

            <div className="incident-details-panel">

              <div className="incident-details-header">

                <div>

                  <p>INCIDENT INVESTIGATION</p>

                  <h2>Diagnostic Report</h2>

                </div>

                <button
                  className="incident-close-button"
                  onClick={closeDetails}
                >
                  ×
                </button>

              </div>


              {detailsLoading ? (

                <div className="incident-empty-state">
                  Loading diagnostic report...
                </div>

              ) : detailsError ? (

                <div className="incident-error">
                  {detailsError}
                </div>

              ) : selectedIncident ? (

                <div className="incident-details-content">

                  <div className="diagnostic-badges">

                    <span className={`incident-status ${selectedIncident.status}`}>
                      {selectedIncident.status}
                    </span>

                    <span className={getSeverityClass(selectedIncident.severity)}>
                      {selectedIncident.severity}
                    </span>

                  </div>


                  <div className="incident-detail-block">

                    <span>Incident Title</span>

                    <h3>{selectedIncident.title}</h3>

                  </div>


                  <div className="diagnostic-section">

                    <h3>Failure Diagnosis</h3>

                    <div className="diagnostic-grid">

                      <div>
                        <span>Error Type</span>

                        <strong>
                          {selectedIncident.error_type?.replaceAll("_", " ")}
                        </strong>
                      </div>


                      <div>
                        <span>HTTP Status</span>

                        <strong>
                          {selectedIncident.status_code ?? "Unavailable"}
                        </strong>
                      </div>


                      <div>
                        <span>Response Time</span>

                        <strong>
                          {selectedIncident.response_time_ms != null
                            ? `${selectedIncident.response_time_ms.toFixed(2)} ms`
                            : "Unavailable"}
                        </strong>
                      </div>


                      <div>
                        <span>Failure Count</span>

                        <strong>
                          {selectedIncident.failure_count}
                        </strong>
                      </div>

                    </div>

                  </div>


                  <div className="incident-detail-block">

                    <span>Error Description</span>

                    <p className="diagnostic-error-message">
                      {selectedIncident.description ||
                        "No error description available."}
                    </p>

                  </div>


                  <div className="diagnostic-section">

                    <h3>Incident Timeline</h3>

                    <div className="diagnostic-timeline">

                      <div>

                        <span className="timeline-dot"></span>

                        <section>

                          <strong>Incident Started</strong>

                          <p>
                            {formatDate(selectedIncident.started_at)}
                          </p>

                        </section>

                      </div>


                      <div>

                        <span className="timeline-dot"></span>

                        <section>

                          <strong>Last Failure</strong>

                          <p>
                            {formatDate(selectedIncident.last_failure_at)}
                          </p>

                        </section>

                      </div>


                      <div>

                        <span className="timeline-dot resolved-dot"></span>

                        <section>

                          <strong>Recovery</strong>

                          <p>
                            {formatDate(selectedIncident.resolved_at)}
                          </p>

                        </section>

                      </div>

                    </div>

                  </div>


                  <div className="diagnostic-section">

                    <h3>Monitor Information</h3>

                    <p>
                      {getMonitorName(selectedIncident.monitor_id)}
                    </p>

                    <small>
                      Monitor ID: {selectedIncident.monitor_id}
                    </small>

                  </div>


                  <div className="diagnostic-section">

                    <h3>Incident Duration</h3>

                    <strong>
                      {getDuration(
                        selectedIncident.started_at,
                        selectedIncident.resolved_at
                      )}
                    </strong>

                  </div>


                  <div className="incident-detail-block">

                    <span>Incident ID</span>

                    <code>{selectedIncident.id}</code>

                  </div>


                  {/* INCIDENT ACTIONS */}

                  <div className="incident-detail-actions">

                    {selectedIncident.status !== "resolved" && (

                      <button
                        type="button"
                        className="incident-action-secondary"
                        onClick={() => updateIncidentStatus("acknowledge")}
                        disabled={
                          detailsLoading ||
                          selectedIncident.status === "acknowledged"
                        }
                      >
                        {selectedIncident.status === "acknowledged"
                          ? "Acknowledged"
                          : "Acknowledge"}
                      </button>

                    )}


                    {selectedIncident.status !== "resolved" && (

                      <button
                        type="button"
                        className="incident-action-primary"
                        onClick={() => updateIncidentStatus("resolve")}
                        disabled={detailsLoading}
                      >
                        Resolve Incident
                      </button>

                    )}

                  </div>

                </div>

              ) : null}

            </div>

          </div>

        )}

      </section>

    </AdminLayout>

  );

}


export default Incidents;