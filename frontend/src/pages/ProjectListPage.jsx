import { useEffect, useState } from "react";

import { createProject, getProjects } from "../api/client";
import ErrorState from "../components/ErrorState";
import LoadingState from "../components/LoadingState";
import ProjectCard from "../components/ProjectCard";
import ProjectForm from "../components/ProjectForm";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function ProjectListPage({ onOpenProject }) {
  const { user } = useAuth();
  const showToast = useToast();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [search, setSearch] = useState("");
  const [showArchived, setShowArchived] = useState(false);

  async function loadProjects() {
    setLoading(true);
    setError("");
    try {
      setProjects(await getProjects(showArchived));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadProjects();
  }, [showArchived]);

  function changeTab(archived) {
    setShowArchived(archived);
    setShowCreateForm(false);
  }

  async function handleCreate(data) {
    await createProject(data);
    setShowCreateForm(false);
    showToast("Project created");
    await loadProjects();
  }

  return (
    <main>
      <header className="page-header">
        <div>
          <p className="eyebrow">Workspace</p>
          <h1>Projects</h1>
        </div>
        <div className="header-actions">
          <button className="button-quiet icon-button" type="button" onClick={loadProjects} disabled={loading} aria-label="Refresh projects">
            ↻
          </button>
          {user.role === "admin" && !showArchived && <button type="button" className="primary-button" onClick={() => setShowCreateForm(true)}><span>＋</span> New project</button>}
        </div>
      </header>

      <div className="view-switch project-tabs">
        <button type="button" className={showArchived ? "" : "selected"} aria-pressed={!showArchived} onClick={() => changeTab(false)} disabled={loading}>Active</button>
        <button type="button" className={showArchived ? "selected" : ""} aria-pressed={showArchived} onClick={() => changeTab(true)} disabled={loading}>Archived</button>
      </div>

      <div className="project-toolbar"><label className="search-box"><span>⌕</span><input aria-label="Search projects" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search projects..." /></label><span className="result-count">{projects.filter((project) => `${project.name} ${project.description || ""}`.toLowerCase().includes(search.toLowerCase())).length} projects</span></div>

      {showCreateForm && (
        <section className="form-panel">
          <h2>Create project</h2>
          <ProjectForm
            submitLabel="Create project"
            onSubmit={handleCreate}
          />
          <button
            type="button"
            className="secondary-button"
            onClick={() => setShowCreateForm(false)}
          >
            Cancel
          </button>
        </section>
      )}

      {loading && <LoadingState label="Loading projects..." />}
      {!loading && error && (
        <ErrorState message={error} onRetry={loadProjects} />
      )}
      {!loading && !error && projects.length === 0 && (
        <p className="state-message">{showArchived ? "No archived projects." : user.role === "admin" ? "No projects yet. Create your first project to get started." : "No projects are assigned to you yet."}</p>
      )}
      {!loading && !error && projects.length > 0 && projects.filter((project) => `${project.name} ${project.description || ""}`.toLowerCase().includes(search.toLowerCase())).length === 0 && <p className="state-message">No projects match “{search}”.</p>}
      {!loading && !error && projects.length > 0 && (
        <section className="project-grid" aria-label="Projects">
          {projects.filter((project) => `${project.name} ${project.description || ""}`.toLowerCase().includes(search.toLowerCase())).map((project) => (
            <ProjectCard
              key={project.id}
              project={project}
              onOpen={onOpenProject}
            />
          ))}
        </section>
      )}
    </main>
  );
}
