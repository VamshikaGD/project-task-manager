export default function ProjectCard({ project, onOpen }) {
  return (
    <article className="project-card">
      <h2>{project.name}</h2>
      <p>{project.description || "No description provided."}</p>
      {project.archived_at && <p className="archived-note">Archived by {project.archived_by_name} on {new Date(project.archived_at).toLocaleDateString()}</p>}
      <button type="button" onClick={() => onOpen(project.id)}>
        View project
      </button>
    </article>
  );
}
