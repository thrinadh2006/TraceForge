import { useCallback, useEffect, useState } from "react";
import AdminLayout from "../components/AdminLayout";
import { getAuditLogs } from "../services/api";

function AuditLogs() {
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadLogs = useCallback(async () => {
    setLoading(true);
    setError("");
    try { setEntries(await getAuditLogs(200, 0)); }
    catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { loadLogs(); }, [loadLogs]);

  return (
    <AdminLayout title="Audit Logs">
      <div className="admin-intro"><div><h2>Administrative activity</h2><p>Append-only application records for tracked user, monitor, alert, team and incident actions.</p></div><button className="admin-primary-button" onClick={loadLogs} disabled={loading}>Refresh</button></div>
      {error && <div className="admin-error" role="alert">{error}</div>}
      {loading ? <div className="admin-empty">Loading audit history…</div> : entries.length ? <article className="admin-panel"><div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Resource</th><th>Request ID</th><th>Details</th></tr></thead><tbody>{entries.map((entry) => <tr key={entry.id}><td>{new Date(entry.created_at).toLocaleString()}</td><td>{entry.actor_email || "System / unauthenticated"}</td><td>{entry.action}</td><td>{entry.resource_type}{entry.resource_id ? ` · ${entry.resource_id}` : ""}</td><td>{entry.request_id || "—"}</td><td><code>{entry.metadata_json || "—"}</code></td></tr>)}</tbody></table></div></article> : <div className="admin-empty">No audit records have been recorded yet.</div>}
      <p className="admin-security-note">Records are append-only through the application API, but the database owner can still alter them. This is application-level auditability, not tamper-proof storage.</p>
    </AdminLayout>
  );
}

export default AuditLogs;
