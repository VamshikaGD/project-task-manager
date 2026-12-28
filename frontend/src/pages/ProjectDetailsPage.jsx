import { useEffect, useState } from "react";

import { deleteProject, getProject, updateProject } from "../api/client";
import ErrorState from "../components/ErrorState";
import LoadingState from "../components/LoadingState";
import ProjectForm from "../components/ProjectForm";

export default function ProjectDetailsPage({ projectId, onBack }) {
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);
  const [actionError, setActionError] = useState("");
  const [deleting, setDeleting] = useState(false);

  async function loadProject() {
    setLoading(true);
    setError("");
    try {
      setProject(await getProject(projectId));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadProject();
  }, [projectId]);

  async function handleUpdate(data) {
    await updateProject(projectId, data);
    setEditing(false);
    await loadProject();
  }

  async function handleDelete() {
    const confirmed = window.confirm(
      "Delete this project? Its tasks will also be deleted. This cannot be undone.",
    );
    if (!confirmed) {
      return;
    }

    setDeleting(true);
    setActionError("");
    try {
      await deleteProject(projectId);
      onBack();
    } catch (requestError) {
      setActionError(requestError.message);
    } finally {
      setDeleting(false);
    }
  }

  return (
    <main>
      <button type="button" className="back-button" onClick={onBack}>
        &larr; Back to projects
      </button>

      {loading && <LoadingState label="Loading project..." />}
      {!loading && error && (
        <ErrorState message={error} onRetry={loadProject} />
      )}
      {!loading && !error && project && (
        <>
          <header className="page-header detail-header">
            <div>
              <p className="eyebrow">Project details</p>
              <h1>{project.name}</h1>
              <p>{project.description || "No description provided."}</p>
            </div>
            <div className="header-actions">
              <button type="button" onClick={() => setEditing(true)}>
                Edit project
              </button>
              <button
                type="button"
                className="danger-button"
                onClick={handleDelete}
                disabled={deleting}
              >
                {deleting ? "Deleting..." : "Delete project"}
              </button>
            </div>
          </header>

          {actionError && (
            <p className="form-error" role="alert">
              {actionError}
            </p>
          )}

          {editing && (
            <section className="form-panel">
              <h2>Edit project</h2>
              <ProjectForm
                initialName={project.name}
                initialDescription={project.description || ""}
                submitLabel="Save changes"
                onSubmit={handleUpdate}
              />
              <button
                type="button"
                className="secondary-button"
                onClick={() => setEditing(false)}
              >
                Cancel
              </button>
            </section>
          )}

          <section>
            <h2>Tasks</h2>
            {project.tasks.length === 0 ? (
              <p className="state-message">This project has no tasks yet.</p>
            ) : (
              <div className="task-list">
                {project.tasks.map((task) => (
                  <article key={task.id} className="task-card">
                    <div>
                      <h3>{task.title}</h3>
                      <p>{task.description || "No description provided."}</p>
                    </div>
                    <span className={`status status-${task.status.toLowerCase().replace(" ", "-")}`}>
                      {task.status}
                    </span>
                  </article>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </main>
  );
}
