export default function Navigation({ activePage }) {
  return (
    <aside className="sidebar">
      <a href="#/" className="brand" aria-label="TaskFlow home">
        <span className="brand-mark">T</span>
        <span>taskflow<span className="brand-dot">.</span></span>
      </a>
      <p className="nav-label">WORKSPACE</p>
    <nav className="navigation" aria-label="Main navigation">
      <a
        href="#/"
        className={activePage === "projects" ? "active" : ""}
        aria-current={activePage === "projects" ? "page" : undefined}
      >
        Projects
      </a>
      <a
        href="#/dashboard"
        className={activePage === "dashboard" ? "active" : ""}
        aria-current={activePage === "dashboard" ? "page" : undefined}
      >
        Dashboard
      </a>
      <a href="#/calendar" className={activePage === "calendar" ? "active" : ""} aria-current={activePage === "calendar" ? "page" : undefined}>Calendar</a>
    </nav>
      <div className="sidebar-foot"><span className="online-dot" /> All systems operational</div>
      <div className="profile-chip"><span className="avatar">JD</span><span><strong>Jordan Davis</strong><small>Workspace admin</small></span><span className="profile-more">···</span></div>
    </aside>
  );
}
