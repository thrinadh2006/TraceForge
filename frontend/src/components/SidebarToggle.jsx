import { useState } from "react";
import { PanelLeftClose, PanelLeftOpen } from "lucide-react";

const COLLAPSED_CLASS = "tf-sidebar-collapsed";

function SidebarToggle() {
  const [collapsed, setCollapsed] = useState(() =>
    document.documentElement.classList.contains(COLLAPSED_CLASS)
  );

  function toggleSidebar() {
    const nextCollapsed = !collapsed;
    document.documentElement.classList.toggle(COLLAPSED_CLASS, nextCollapsed);
    setCollapsed(nextCollapsed);
  }

  return (
    <button
      className="sidebar-collapse-toggle"
      type="button"
      onClick={toggleSidebar}
      aria-label={collapsed ? "Expand navigation" : "Collapse navigation"}
      aria-expanded={!collapsed}
      title={collapsed ? "Expand navigation" : "Collapse navigation"}
    >
      {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
    </button>
  );
}

export default SidebarToggle;
