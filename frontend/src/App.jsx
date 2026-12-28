import { useEffect, useState } from "react";

import ProjectDetailsPage from "./pages/ProjectDetailsPage";
import ProjectListPage from "./pages/ProjectListPage";
import DashboardPage from "./pages/DashboardPage";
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

  useEffect(() => {
    const handleHashChange = () => {
      setProjectId(projectIdFromHash());
      setDashboard(isDashboardHash());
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

  const activePage = dashboard ? "dashboard" : "projects";

  return (
    <div className="app-shell">
      <Navigation activePage={activePage} />
      {dashboard ? (
        <DashboardPage onBack={goToProjects} />
      ) : projectId ? (
        <ProjectDetailsPage projectId={projectId} onBack={goToProjects} />
      ) : (
        <ProjectListPage onOpenProject={openProject} />
      )}
    </div>
  );
}
