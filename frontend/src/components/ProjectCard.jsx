export default function ProjectCard({ project, onOpen }) {
  const { total_tasks: total, completed_tasks: completed } = project;
  const percent = total ? Math.round((completed / total) * 100) : 0;

  return (
    <article className="project-card">
      <h2>{project.name}</h2>
      <p>{project.description || "No description provided."}</p>
      {project.archived_at && <p className="archived-note">Archived by {project.archived_by_name} on {new Date(project.archived_at).toLocaleDateString()}</p>}
      <div className="project-progress">
        <span>{total ? `${completed} of ${total} tasks done` : "No tasks yet"}</span>
        <div className="progress-track"><span style={{ width: `${percent}%` }} /></div>
      </div>
      <button type="button" onClick={() => onOpen(project.id)}>
        View project
      </button>
    </article>
  );
}
