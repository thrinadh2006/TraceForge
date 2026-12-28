import { useCallback, useEffect, useState } from "react";
import AdminLayout from "../components/AdminLayout";
import { useAuth } from "../context/AuthContext";
import {
  getAdminStats,
  getAdminUsers,
  updateUserRole,
  updateUserStatus,
} from "../services/api";

function AdminDashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [search, setSearch] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadAdminData = useCallback(async () => {
    setLoading(true);
    setError("");
    const results = await Promise.allSettled([
      getAdminStats(),
      getAdminUsers(appliedSearch, 100, 0),
    ]);
    const failures = [];
    if (results[0].status === "fulfilled") setStats(results[0].value);
    else failures.push(results[0].reason?.message || "Platform totals could not be loaded.");
    if (results[1].status === "fulfilled") setUsers(Array.isArray(results[1].value) ? results[1].value : []);
    else failures.push(results[1].reason?.message || "User records could not be loaded.");
    setError(failures.join(" "));
    setLoading(false);
  }, [appliedSearch]);

  useEffect(() => { loadAdminData(); }, [loadAdminData]);

  async function changeStatus(target) {
    try {
      await updateUserStatus(target.id, !target.is_active);
      setNotice(`Account ${target.is_active ? "deactivated" : "activated"}.`);
      await loadAdminData();
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  async function changeRole(target, role) {
    try {
      await updateUserRole(target.id, role);
      setNotice("Role updated. The change is enforced by the API.");
      await loadAdminData();
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  return (
    <AdminLayout title="Platform Administration">
      <div className="admin-intro"><div><h2>System overview</h2><p>Platform-wide operational totals. Access is checked by the backend.</p></div><button className="admin-primary-button" onClick={loadAdminData} disabled={loading}>{loading ? "Loading…" : "Refresh"}</button></div>
      {error && <div className="admin-error" role="alert">{error}</div>}
      {notice && <div className="admin-notice" role="status">{notice}</div>}
      <div className="admin-stat-grid">
        {[
          ["Total users", stats?.users],
          ["Active users", stats?.active_users],
          ["Monitors", stats?.monitors],
          ["Enabled monitors", stats?.enabled_monitors],
          ["Incidents", stats?.incidents],
          ["Open incidents", stats?.open_incidents],
          ["Alert events", stats?.alert_events],
          ["Queued email", stats?.pending_notifications],
        ].map(([label, value]) => <article className="admin-stat-card" key={label}><span>{label}</span><strong>{value === undefined ? "—" : Number(value).toLocaleString()}</strong></article>)}
      </div>
      <article className="admin-panel">
        <div className="admin-panel-heading"><div><h2>User management</h2><p>Search users, inspect account state, and manage roles.</p></div><form className="admin-search" onSubmit={(event) => { event.preventDefault(); setAppliedSearch(search); }}><input aria-label="Search users" placeholder="Name or email" value={search} onChange={(event) => setSearch(event.target.value)} /><button type="submit">Search</button></form></div>
        {loading ? <div className="admin-empty">Loading users…</div> : users.length ? <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>User</th><th>Role</th><th>Account</th><th>Joined</th><th>Actions</th></tr></thead><tbody>{users.map((target) => <tr key={target.id}><td><strong>{target.name}</strong><small>{target.email}</small></td><td><span className={`admin-role-badge ${target.role}`}>{target.role.replaceAll("_", " ")}</span></td><td>{target.is_active ? "Active" : "Inactive"}</td><td>{new Date(target.created_at).toLocaleDateString()}</td><td><div className="admin-actions"><button onClick={() => changeStatus(target)}>{target.is_active ? "Deactivate" : "Activate"}</button>{user?.role === "super_admin" && <select aria-label={`Set role for ${target.email}`} value={target.role} onChange={(event) => changeRole(target, event.target.value)}><option value="user">User</option><option value="admin">Admin</option><option value="super_admin">Super Admin</option></select>}</div></td></tr>)}</tbody></table></div> : <div className="admin-empty">No user accounts match this search.</div>}
      </article>
      <p className="admin-security-note">Role and account changes are authorized by server-side policies and recorded in the audit log. Super Admin bootstrap is an explicit local operator command; registration cannot assign privileged roles.</p>
    </AdminLayout>
  );
}

export default AdminDashboard;
