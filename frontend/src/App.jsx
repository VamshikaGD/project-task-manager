import { useEffect, useState } from "react";

import IssueDetailsPage from "./pages/IssueDetailsPage";
import ProjectDetailsPage from "./pages/ProjectDetailsPage";
import ProjectListPage from "./pages/ProjectListPage";
import DashboardPage from "./pages/DashboardPage";
import CalendarPage from "./pages/CalendarPage";
import Navigation from "./components/Navigation";
import UserProfileDropdown from "./components/UserProfileDropdown";
import NotificationBell from "./components/NotificationBell";
import ThemeToggle from "./components/ThemeToggle";
import ProtectedRoute from "./components/ProtectedRoute";
import RoleBasedRoute from "./components/RoleBasedRoute";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import Login from "./pages/Login";
import Unauthorized from "./pages/Unauthorized";
import EmployeesPage from "./pages/EmployeesPage";
import UserProfilePage from "./pages/UserProfilePage";
import CompleteProfilePage from "./pages/CompleteProfilePage";
import NotificationsPage from "./pages/NotificationsPage";
import MyTasksPage from "./pages/MyTasksPage";
import CreateEmployeePage from "./pages/CreateEmployeePage";
import CreateAdminPage from "./pages/CreateAdminPage";

// "#/projects/5" opens the Tasks tab, "#/projects/5/board" and "#/projects/5/issues" the others.
function projectFromHash() {
  const match = window.location.hash.match(/^#\/projects\/(\d+)(?:\/(board|issues))?$/);
  return match ? { projectId: Number(match[1]), tab: match[2] || "tasks" } : {};
}

function issueIdFromHash() {
  const match = window.location.hash.match(/^#\/issues\/(\d+)$/);
  return match ? Number(match[1]) : null;
}

function AppContent() {
  const { user, loading } = useAuth();
  const [hash, setHash] = useState(window.location.hash || "#/");

  useEffect(() => {
    const handleHashChange = () => {
      setHash(window.location.hash || "#/");
    };
    window.addEventListener("hashchange", handleHashChange);
    return () => window.removeEventListener("hashchange", handleHashChange);
  }, []);

  function openProject(id) {
    window.location.hash = `#/projects/${id}`;
  }

  function goToProjects() {
    window.location.hash = "#/";
  }

  const { projectId, tab } = projectFromHash();
  const issueId = issueIdFromHash();
  const isDashboard = hash === "#/dashboard" || hash === "#/employee/dashboard";
  const isCalendar = hash === "#/calendar";
  const isEmployees = hash === "#/employees";
  const isCreateEmployee = hash === "#/admin/create-employee";
  const isCreateAdmin = hash === "#/admin/create-admin";
  const isProfile = hash.startsWith("#/profile");
  const isNotifications = hash === "#/notifications";
  const isTasks = hash === "#/employee/tasks";
  const activePage = isProfile ? "profile" : isNotifications ? "notifications" : user?.role === "employee"
    ? (isDashboard ? "employee-dashboard" : isTasks ? "employee-tasks" : isCalendar ? "calendar" : "projects")
    : isEmployees ? "employees" : isCreateEmployee ? "create-employee" : isCreateAdmin ? "create-admin" : isDashboard ? "dashboard" : isCalendar ? "calendar" : "projects";

  const isWrongDashboard = user?.role === "employee" && hash === "#/dashboard";

  useEffect(() => {
    if (!user) return;
    if (hash === "#/login" || hash === "#") {
      window.location.hash = user.role === "admin" ? "#/dashboard" : "#/employee/dashboard";
    } else if (isWrongDashboard) {
      // replace() keeps the admin link out of the history, so Back still works.
      window.location.replace("#/employee/dashboard");
    }
  }, [hash, user]);

  if (loading) return <div className="auth-loading"><span className="spinner"/>Checking your TaskFlow session…</div>;
  if (!user) {
    if (hash !== "#/login") window.history.replaceState(null, "", `${window.location.pathname}#/login`);
    return <Login/>;
  }
  if (!user.designation) return <CompleteProfilePage/>;
  if (hash === "#/login" || hash === "#" || isWrongDashboard) return <div className="auth-loading"><span className="spinner"/>Opening your dashboard…</div>;

  const isEmployeeRoute = hash.startsWith("#/employee/");
  const isAdminRoute = hash === "#/dashboard" || hash.startsWith("#/admin") || isEmployees;
  if ((user.role === "employee" && isAdminRoute) || (user.role === "admin" && isEmployeeRoute)) {
    return <ProtectedRoute><Unauthorized/></ProtectedRoute>;
  }

  let page;
  if (isProfile) page = <UserProfilePage />;
  else if (isNotifications) page = <NotificationsPage />;
  else if (isEmployees) page = <RoleBasedRoute role="admin"><EmployeesPage/></RoleBasedRoute>;
  else if (isCreateEmployee) page = <RoleBasedRoute role="admin"><CreateEmployeePage/></RoleBasedRoute>;
  else if (isCreateAdmin) page = <RoleBasedRoute role="admin"><CreateAdminPage/></RoleBasedRoute>;
  else if (isTasks) page = <RoleBasedRoute role="employee"><MyTasksPage/></RoleBasedRoute>;
  else if (isCalendar) page = <CalendarPage onOpenProject={(id) => { window.location.hash = `#/projects/${id}`; }}/>
  else if (issueId) page = <IssueDetailsPage key={issueId} issueId={issueId}/>
  else if (projectId) page = <ProjectDetailsPage projectId={projectId} tab={tab} onBack={() => { window.location.hash = user.role === "admin" ? "#/" : "#/"; }}/>
  else if (hash === "#/dashboard" || hash === "#/employee/dashboard") page = <DashboardPage onBack={() => { window.location.hash = "#/"; }}/>
  else page = <ProjectListPage onOpenProject={(id) => { window.location.hash = `#/projects/${id}`; }}/>;

  return (
    <ProtectedRoute><div className="app-shell"><Navigation activePage={activePage}/><div className="main-shell"><div className="topbar">    <span>Workspace <b>/</b> {isProfile ? "Account" : isNotifications ? "Notifications" : isEmployees ? "People" : isCreateEmployee ? "Create employee" : isCreateAdmin ? "Create admin" : isTasks ? "My tasks" : isDashboard ? "Overview" : isCalendar ? "Calendar" : projectId ? "Project details" : issueId ? "Issue details" : user.role === "employee" ? "My projects" : "Projects"}</span><span className="topbar-right"><span className="today-label">{user.role === "admin" ? "ADMIN WORKSPACE" : "EMPLOYEE WORKSPACE"}</span><NotificationBell/><ThemeToggle/><UserProfileDropdown/></span></div>{page}</div></div></ProtectedRoute>
  );
}

export default function App() {
  return <ToastProvider><AuthProvider><AppContent/></AuthProvider></ToastProvider>;
}
