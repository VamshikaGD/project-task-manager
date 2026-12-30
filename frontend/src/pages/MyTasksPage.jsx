import { useEffect, useState } from "react";
import { getProjects, getProjectTasks, updateTask } from "../api/client";
import LoadingState from "../components/LoadingState";
import { useToast } from "../context/ToastContext";

export default function MyTasksPage() {
  const showToast = useToast();
  const [tasks, setTasks] = useState([]);
  const [projects, setProjects] = useState([]);
  const [filter, setFilter] = useState("All");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  async function load() {
    setLoading(true); setError("");
    try { const projectRows = await getProjects(); setProjects(projectRows); const results = await Promise.all(projectRows.map(async (project) => (await getProjectTasks(project.id)).map((task) => ({ ...task, project_name: project.name })))); setTasks(results.flat()); }
    catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }
  useEffect(() => { load(); }, []);
  async function changeStatus(taskId, status) {
    try { await updateTask(taskId, { status }); setTasks((current) => current.map((task) => task.id === taskId ? { ...task, status } : task)); showToast(`Task moved to ${status}`); }
    catch (requestError) { showToast(requestError.message, "error"); }
  }
  const visible = tasks.filter((task) => (filter === "All" || task.status === filter) && `${task.title} ${task.project_name}`.toLowerCase().includes(search.toLowerCase()));
  return <main><header className="page-header"><div><p className="eyebrow">YOUR WORK</p><h1>My tasks</h1><p>Update the status of work assigned to you.</p></div><span className="result-count">{tasks.filter((task) => task.status === "Completed").length} of {tasks.length} complete</span></header><div className="task-controls"><label>Search<input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Find a task…"/></label><label>Status<select value={filter} onChange={(event) => setFilter(event.target.value)}><option>All</option><option>Todo</option><option>In Progress</option><option>Completed</option></select></label></div>{error && <p className="form-error" role="alert">{error}</p>}{loading ? <LoadingState label="Loading your tasks…"/> : visible.length ? <div className="task-list">{visible.map((task) => <article className="task-card my-task-card" key={task.id}><div><span className="eyebrow">{task.project_name}</span><h3>{task.title}</h3><p>{task.description || "No description provided."}</p>{task.due_date && <span className="due-date">◷ Due {new Date(`${task.due_date}T00:00:00`).toLocaleDateString()}</span>}</div><div className="task-actions"><span className={`priority-badge priority-${task.priority.toLowerCase()}`}>{task.priority}</span><select className={`status status-${task.status.toLowerCase().replace(" ", "-")}`} value={task.status} onChange={(event) => changeStatus(task.id, event.target.value)} aria-label={`Status for ${task.title}`}><option>Todo</option><option>In Progress</option><option>Completed</option></select></div></article>)}</div> : <p className="state-message">No tasks match this view.</p>}</main>;
}
