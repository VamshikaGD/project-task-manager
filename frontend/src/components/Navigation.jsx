export default function Navigation({ activePage }) {
  return (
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
    </nav>
  );
}
