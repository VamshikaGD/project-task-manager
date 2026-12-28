import { useEffect, useState } from "react";

import ProjectDetailsPage from "./pages/ProjectDetailsPage";
import ProjectListPage from "./pages/ProjectListPage";

function projectIdFromHash() {
  const match = window.location.hash.match(/^#\/projects\/(\d+)$/);
  return match ? Number(match[1]) : null;
}

export default function App() {
  const [projectId, setProjectId] = useState(projectIdFromHash);

  useEffect(() => {
    const handleHashChange = () => setProjectId(projectIdFromHash());
    window.addEventListener("hashchange", handleHashChange);
    return () => window.removeEventListener("hashchange", handleHashChange);
  }, []);

  function openProject(id) {
    window.location.hash = `#/projects/${id}`;
  }

  function goToProjects() {
    window.location.hash = "#/";
  }

  return (
    <div className="app-shell">
      {projectId ? (
        <ProjectDetailsPage projectId={projectId} onBack={goToProjects} />
      ) : (
        <ProjectListPage onOpenProject={openProject} />
      )}
    </div>
  );
}
