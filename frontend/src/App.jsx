import { useEffect, useState } from "react";

import ProjectDetailsPage from "./pages/ProjectDetailsPage";
import ProjectListPage from "./pages/ProjectListPage";
import DashboardPage from "./pages/DashboardPage";
import CalendarPage from "./pages/CalendarPage";
import Navigation from "./components/Navigation";

function projectIdFromHash() {
  const match = window.location.hash.match(/^#\/projects\/(\d+)$/);
  return match ? Number(match[1]) : null;
}

function isDashboardHash() {
  return window.location.hash === "#/dashboard";
}

export default function App() {
  const [projectId, setProjectId] = useState(projectIdFromHash);
  const [dashboard, setDashboard] = useState(isDashboardHash);
  const [calendar, setCalendar] = useState(window.location.hash === "#/calendar");

  useEffect(() => {
    const handleHashChange = () => {
      setProjectId(projectIdFromHash());
      setDashboard(isDashboardHash());
      setCalendar(window.location.hash === "#/calendar");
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

  const activePage = dashboard ? "dashboard" : calendar ? "calendar" : "projects";

  return (
    <div className="app-shell">
      <Navigation activePage={activePage} />
      <div className="main-shell"><div className="topbar"><span>Workspace <b>/</b> {dashboard ? "Overview" : calendar ? "Calendar" : projectId ? "Project details" : "Projects"}</span><span className="topbar-right"><span className="today-label">YOUR WORKSPACE</span><span className="topbar-avatar">JD</span></span></div>
      {calendar ? <CalendarPage onOpenProject={openProject} /> : dashboard ? (
        <DashboardPage onBack={goToProjects} />
      ) : projectId ? (
        <ProjectDetailsPage projectId={projectId} onBack={goToProjects} />
      ) : (
        <ProjectListPage onOpenProject={openProject} />
      )}
      </div>
    </div>
  );
}
