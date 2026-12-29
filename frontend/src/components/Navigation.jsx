export default function Navigation({ activePage }) {
  const isEmployee = activePage.startsWith("employee-");
  const links = isEmployee
    ? [
        ["employee-dashboard", "#/employee/dashboard", "Dashboard"],
        ["employee-tasks", "#/employee/tasks", "My tasks"],
        ["projects", "#/", "My projects"],
        ["calendar", "#/calendar", "Calendar"],
      ]
    : [
        ["dashboard", "#/dashboard", "Dashboard"],
        ["projects", "#/", "Projects"],
        ["employees", "#/employees", "Employees"],
        ["create-employee", "#/admin/create-employee", "Create employee"],
        ["create-admin", "#/admin/create-admin", "Create admin"],
        ["calendar", "#/calendar", "Calendar"],
      ];
  return (
    <aside className="sidebar">
      <a href="#/" className="brand" aria-label="TaskFlow home">
        <span className="brand-mark">T</span>
        <span>taskflow<span className="brand-dot">.</span></span>
      </a>
      <p className="nav-label">WORKSPACE</p>
    <nav className="navigation" aria-label="Main navigation">
      {links.map(([page, href, label]) => <a key={page} href={href} className={activePage === page ? "active" : ""} aria-current={activePage === page ? "page" : undefined}>{label}</a>)}
    </nav>
      <div className="sidebar-foot"><span className="online-dot" /> All systems operational</div>
      <div className="profile-chip"><span className="avatar">TF</span><span><strong>TaskFlow</strong><small>Secure workspace</small></span></div>
    </aside>
  );
}
