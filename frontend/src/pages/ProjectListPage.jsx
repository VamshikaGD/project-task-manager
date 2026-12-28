import { useEffect, useState } from "react";

import { createProject, getProjects } from "../api/client";
import ErrorState from "../components/ErrorState";
import LoadingState from "../components/LoadingState";
import ProjectCard from "../components/ProjectCard";
import ProjectForm from "../components/ProjectForm";

export default function ProjectListPage({ onOpenProject }) {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showCreateForm, setShowCreateForm] = useState(false);

  async function loadProjects() {
    setLoading(true);
    setError("");
    try {
      setProjects(await getProjects());
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadProjects();
  }, []);

  async function handleCreate(data) {
    await createProject(data);
    setShowCreateForm(false);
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
          <button type="button" onClick={loadProjects} disabled={loading}>
            Refresh
          </button>
          <button type="button" onClick={() => setShowCreateForm(true)}>
            Create project
          </button>
        </div>
      </header>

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
        <p className="state-message">No projects have been created yet.</p>
      )}
      {!loading && !error && projects.length > 0 && (
        <section className="project-grid" aria-label="Projects">
          {projects.map((project) => (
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
