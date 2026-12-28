export default function ProjectCard({ project, onOpen }) {
  return (
    <article className="project-card">
      <h2>{project.name}</h2>
      <p>{project.description || "No description provided."}</p>
      <button type="button" onClick={() => onOpen(project.id)}>
        View project
      </button>
    </article>
  );
}
