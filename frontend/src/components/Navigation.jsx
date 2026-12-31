import { useAuth } from "../context/AuthContext";
import Icon from "./Icon";

export default function Navigation({ activePage }) {
  const { user } = useAuth();
  const isEmployee = user.role === "employee";
  const links = isEmployee
    ? [
        ["employee-dashboard", "#/employee/dashboard", "Dashboard", "dashboard"],
        ["employee-tasks", "#/employee/tasks", "My tasks", "tasks"],
        ["projects", "#/", "My projects", "projects"],
        ["calendar", "#/calendar", "Calendar", "calendar"],
      ]
    : [
        ["dashboard", "#/dashboard", "Dashboard", "dashboard"],
        ["projects", "#/", "Projects", "projects"],
        ["employees", "#/employees", "Employees", "employees"],
        ["create-employee", "#/admin/create-employee", "Create employee", "addPerson"],
        ["create-admin", "#/admin/create-admin", "Create admin", "admin"],
        ["calendar", "#/calendar", "Calendar", "calendar"],
      ];
  return (
    <aside className="sidebar">
      <a href="#/" className="brand" aria-label="TaskFlow home">
        <span className="brand-mark">T</span>
        <span>taskflow<span className="brand-dot">.</span></span>
      </a>
      <p className="nav-label">WORKSPACE</p>
    <nav className="navigation" aria-label="Main navigation">
      {links.map(([page, href, label, icon]) => <a key={page} href={href} className={activePage === page ? "active" : ""} aria-current={activePage === page ? "page" : undefined}><Icon name={icon} />{label}</a>)}
    </nav>
      <div className="profile-chip"><span className="avatar">TF</span><span><strong>TaskFlow</strong><small>Plan, track and deliver</small></span></div>
    </aside>
  );
}
