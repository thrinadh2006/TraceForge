import { NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import SidebarToggle from "./SidebarToggle";
import "../pages/Admin.css";

const links = [
  ["/", "Dashboard"],
  ["/monitors", "Monitors"],
  ["/history", "History"],
  ["/analytics", "Analytics"],
  ["/availability", "Availability"],
  ["/incidents", "Incidents"],
  ["/alerts", "Alerts"],
  ["/notifications", "Notifications"],
  ["/teams", "Teams"],
  ["/reports", "Health Reports"],
];

function AdminLayout({ title, children }) {
  const { user, logout } = useAuth();
  const isAdmin = ["admin", "super_admin"].includes(user?.role);

  return (
    <div className="app-container admin-layout">
      <aside className="sidebar">
        <SidebarToggle />
        <div className="brand"><div className="brand-icon">T</div><div><h2>TraceForge</h2><p>API Intelligence</p></div></div>
        <nav className="navigation" aria-label="Workspace navigation">
          <p className="nav-heading">WORKSPACE</p>
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => isActive ? "nav-item active" : "nav-item"}>{label}</NavLink>
          ))}
          {isAdmin && <>
            <p className="nav-heading admin-nav-heading">ADMINISTRATION</p>
            <NavLink to="/admin" end className={({ isActive }) => isActive ? "nav-item active" : "nav-item"}>Admin Dashboard</NavLink>
            <NavLink to="/audit-logs" className={({ isActive }) => isActive ? "nav-item active" : "nav-item"}>Audit Logs</NavLink>
          </>}
        </nav>
        <div className="sidebar-footer"><div className="status-dot" /><span>{user?.email || "Workspace"}</span></div>
      </aside>
      <main className="main-content admin-main">
        <header className="topbar admin-topbar">
          <div><p className="breadcrumb">Workspace / Administration</p><h1>{title}</h1></div>
          <div className="topbar-right"><span className="environment-badge">{user?.role === "super_admin" ? "SUPER ADMIN" : user?.role === "admin" ? "ADMIN" : "USER"}</span><button className="logout-button" onClick={logout}>Logout</button></div>
        </header>
        <section className="admin-page">{children}</section>
      </main>
    </div>
  );
}

export default AdminLayout;
