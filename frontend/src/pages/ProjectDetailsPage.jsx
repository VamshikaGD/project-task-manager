import { useEffect, useState } from "react";

import {
  archiveProject,
  createTask,
  deleteTask,
  deleteProject,
  getEmployees,
  getProject,
  getProjectTasks,
  getTaskActivity,
  restoreProject,
  updateProject,
  updateTask,
} from "../api/client";
import ErrorState from "../components/ErrorState";
import LoadingState from "../components/LoadingState";
import ProjectForm from "../components/ProjectForm";
import TaskForm from "../components/TaskForm";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function ProjectDetailsPage({ projectId, onBack }) {
  const { user } = useAuth();
  const showToast = useToast();
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [archiving, setArchiving] = useState(false);
  const [employees, setEmployees] = useState([]);
  const [showTaskForm, setShowTaskForm] = useState(false);
  const [editingTask, setEditingTask] = useState(null);
  const [filters, setFilters] = useState({
    status: "",
    assignee_id: "",
    search: "",
    sort_by: "created_at",
    sort_order: "desc",
  });
  const [tasks, setTasks] = useState([]);
  const [taskLoading, setTaskLoading] = useState(false);
  const [taskError, setTaskError] = useState("");
  const [statusUpdatingId, setStatusUpdatingId] = useState(null);
  const [view, setView] = useState("list");
  const [draggingId, setDraggingId] = useState(null);
  const [expandedTimelineId, setExpandedTimelineId] = useState(null);
  const [activityByTask, setActivityByTask] = useState({});

  const isArchived = Boolean(project?.archived_at);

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

  async function loadTasks(nextFilters = filters) {
    setTaskLoading(true);
    setTaskError("");
    try {
      setTasks(await getProjectTasks(projectId, nextFilters));
    } catch (requestError) {
      setTaskError(requestError.message);
    } finally {
      setTaskLoading(false);
    }
  }

  useEffect(() => {
    loadProject();
    if (user.role === "admin") getEmployees().then(setEmployees).catch((requestError) => showToast(requestError.message, "error"));
    loadTasks();
  }, [projectId]);

  async function handleUpdate(data) {
    await updateProject(projectId, data);
    setEditing(false);
    showToast("Project updated");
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
    try {
      await deleteProject(projectId);
      showToast("Project deleted");
      onBack();
    } catch (requestError) {
      showToast(requestError.message, "error");
    } finally {
      setDeleting(false);
    }
  }

  async function handleArchive() {
    if (!window.confirm("Archive this project? It becomes read-only until you restore it. Nothing is deleted.")) return;
    setArchiving(true);
    try {
      await archiveProject(projectId);
      setEditing(false);
      setShowTaskForm(false);
      setEditingTask(null);
      showToast("Project archived");
      await loadProject();
    } catch (requestError) {
      showToast(requestError.message, "error");
    } finally {
      setArchiving(false);
    }
  }

  async function handleRestore() {
    setArchiving(true);
    try {
      await restoreProject(projectId);
      showToast("Project restored");
      await loadProject();
    } catch (requestError) {
      showToast(requestError.message, "error");
    } finally {
      setArchiving(false);
    }
  }

  async function handleCreateTask(data) {
    await createTask(projectId, data);
    setShowTaskForm(false);
    showToast("Task created");
    await loadTasks();
  }

  async function handleUpdateTask(data) {
    await updateTask(editingTask.id, data);
    setEditingTask(null);
    showToast("Task updated");
    await loadTasks();
  }

  function updateFilter(key, value) {
    const nextFilters = { ...filters, [key]: value };
    setFilters(nextFilters);
    loadTasks(nextFilters);
  }

  async function handleQuickStatus(taskId, status) {
    setStatusUpdatingId(taskId);
    try {
      await updateTask(taskId, { status });
      showToast(`Task moved to ${status}`);
      await loadTasks();
    } catch (requestError) {
      showToast(requestError.message, "error");
    } finally {
      setStatusUpdatingId(null);
    }
  }

  async function handleDeleteTask(task) {
    if (!window.confirm(`Delete “${task.title}”? This cannot be undone.`)) return;
    try {
      await deleteTask(task.id);
      showToast("Task deleted");
      await loadTasks();
    } catch (requestError) {
      showToast(requestError.message, "error");
    }
  }

  async function handleDrop(status) {
    if (!draggingId) return;
    const task = tasks.find((item) => item.id === draggingId);
    setDraggingId(null);
    if (task && task.status !== status) await handleQuickStatus(task.id, status);
  }

  async function toggleTimeline(taskId) {
    if (expandedTimelineId === taskId) {
      setExpandedTimelineId(null);
      return;
    }
    setExpandedTimelineId(taskId);
    if (!activityByTask[taskId]) {
      try {
        const activity = await getTaskActivity(taskId);
        setActivityByTask((current) => ({ ...current, [taskId]: activity }));
      } catch (requestError) {
        setExpandedTimelineId(null);
        showToast(requestError.message, "error");
      }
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
          {user.role === "admin" && isArchived && <div className="header-actions">
              <button type="button" onClick={handleRestore} disabled={archiving}>
                {archiving ? "Restoring..." : "Restore project"}
              </button>
          </div>}
          {user.role === "admin" && !isArchived && <div className="header-actions">
              <button type="button" onClick={() => setEditing(true)}>
                Edit project
              </button>
              <button type="button" className="button-quiet" onClick={handleArchive} disabled={archiving}>
                {archiving ? "Archiving..." : "Archive project"}
              </button>
              <button
                type="button"
                className="danger-button"
                onClick={handleDelete}
                disabled={deleting}
              >
                {deleting ? "Deleting..." : "Delete project"}
              </button>
          </div>}
          </header>

          {isArchived && (
            <p className="archive-banner" role="status">
              <strong>This project is archived and read-only.</strong>{" "}
              Archived by {project.archived_by_name} on {new Date(project.archived_at).toLocaleString()}.
              {user.role === "admin" && " Restore it to make changes."}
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
            <div className="section-header">
              <h2>Tasks</h2>
              <div className="section-tools"><div className="view-switch"><button type="button" className={view === "list" ? "selected" : ""} onClick={() => setView("list")}>☷ List</button><button type="button" className={view === "board" ? "selected" : ""} onClick={() => setView("board")}>▦ Board</button></div>{user.role === "admin" && !isArchived && <button type="button" className="primary-button" onClick={() => setShowTaskForm(true)}>
                ＋ New task
              </button>}
              </div>
            </div>

            {showTaskForm && (
              <section className="form-panel">
                <h3>Create task</h3>
                <TaskForm
                  employees={employees}
                  submitLabel="Create task"
                  onSubmit={handleCreateTask}
                />
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => setShowTaskForm(false)}
                >
                  Cancel
                </button>
              </section>
            )}

            {editingTask && (
              <section className="form-panel">
                <h3>Edit task</h3>
                <TaskForm
                  employees={employees}
                  initialTask={editingTask}
                  submitLabel="Save task"
                  onSubmit={handleUpdateTask}
                />
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => setEditingTask(null)}
                >
                  Cancel
                </button>
              </section>
            )}

            <div className="task-controls">
              <label>
                Status
                <select
                  value={filters.status}
                  onChange={(event) =>
                    updateFilter("status", event.target.value)
                  }
                >
                  <option value="">All statuses</option>
                  <option value="Todo">Todo</option>
                  <option value="In Progress">In Progress</option>
                  <option value="Completed">Completed</option>
                </select>
              </label>
              {user.role === "admin" && <label>
                Assignee
                <select
                  value={filters.assignee_id}
                  onChange={(event) =>
                    updateFilter("assignee_id", event.target.value)
                  }
                >
                  <option value="">All employees</option>
                  {employees.map((employee) => (
                    <option key={employee.id} value={employee.id}>
                      {employee.name}
                    </option>
                  ))}
                </select>
              </label>}
              <label>
                Search
                <input
                  value={filters.search}
                  onChange={(event) =>
                    updateFilter("search", event.target.value)
                  }
                  placeholder="Title or keyword"
                />
              </label>
              <label>
                Sort
                <select
                  value={`${filters.sort_by}:${filters.sort_order}`}
                  onChange={(event) => {
                    const [sortBy, sortOrder] = event.target.value.split(":");
                    const nextFilters = {
                      ...filters,
                      sort_by: sortBy,
                      sort_order: sortOrder,
                    };
                    setFilters(nextFilters);
                    loadTasks(nextFilters);
                  }}
                >
                  <option value="created_at:desc">Newest first</option>
                  <option value="created_at:asc">Oldest first</option>
                  <option value="due_date:asc">Deadline: soonest</option>
                  <option value="due_date:desc">Deadline: latest</option>
                  <option value="priority:desc">Priority: high to low</option>
                  <option value="priority:asc">Priority: low to high</option>
                </select>
              </label>
            </div>

            {taskLoading && <LoadingState label="Loading tasks..." />}
            {!taskLoading && taskError && (
              <ErrorState message={taskError} onRetry={() => loadTasks()} />
            )}
            {!taskLoading && !taskError && tasks.length === 0 && (
              <p className="state-message">This project has no tasks yet.</p>
            )}
            {!taskLoading && !taskError && tasks.length > 0 && view === "list" && (
              <div className="task-list">
                {tasks.map((task) => (
                  <article key={task.id} className="task-card">
                    <div>
                      <h3>{task.title}</h3>
                      <p>{task.description || "No description provided."}</p>
                      {task.due_date && <span className="due-date">◷ Due {new Date(`${task.due_date}T00:00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric" })}</span>}
                      <span
                        className={`priority-badge priority-${task.priority.toLowerCase()}`}
                      >
                        {task.priority} priority
                      </span>
                    </div>
                    <div className="task-actions">
                      <select
                        className={`status status-${task.status.toLowerCase().replace(" ", "-")}`}
                        value={task.status}
                        disabled={isArchived || statusUpdatingId === task.id}
                        aria-label={`Status for ${task.title}`}
                        onChange={(event) =>
                          handleQuickStatus(task.id, event.target.value)
                        }
                      >
                        <option value="Todo">Todo</option>
                        <option value="In Progress">In Progress</option>
                        <option value="Completed">Completed</option>
                      </select>
                      {user.role === "admin" && !isArchived && <button
                        type="button"
                        onClick={() => setEditingTask(task)}
                      >
                        Edit
                      </button>}
                      <button type="button" onClick={() => toggleTimeline(task.id)}>{expandedTimelineId === task.id ? "Hide history" : "History"}</button>
                      {user.role === "admin" && !isArchived && <button type="button" className="delete-task" aria-label={`Delete ${task.title}`} onClick={() => handleDeleteTask(task)}>×</button>}
                    </div>
                    {expandedTimelineId === task.id && <div className="task-timeline">{!activityByTask[task.id] ? <span>Loading activity…</span> : activityByTask[task.id].length === 0 ? <span>No activity recorded yet.</span> : activityByTask[task.id].map((item) => <div className="timeline-entry" key={item.id}><span className="timeline-dot"/><div><strong>{item.details}</strong><time>{new Date(item.created_at).toLocaleString()}</time></div></div>)}</div>}
                  </article>
                ))}
              </div>
            )}
            {!taskLoading && !taskError && tasks.length > 0 && view === "board" && <div className="kanban-board">{["Todo", "In Progress", "Completed"].map((status) => <section key={status} className="kanban-column" onDragOver={(event) => event.preventDefault()} onDrop={() => handleDrop(status)}><header><span className={`column-dot dot-${status.toLowerCase().replace(" ", "-")}`} />{status}<span className="column-count">{tasks.filter((task) => task.status === status).length}</span></header>{tasks.filter((task) => task.status === status).map((task) => <article className={`kanban-card ${draggingId === task.id ? "is-dragging" : ""}`} key={task.id} draggable={!isArchived} onDragStart={() => setDraggingId(task.id)} onDragEnd={() => setDraggingId(null)}><span className={`priority-badge priority-${task.priority.toLowerCase()}`}>{task.priority}</span><h3>{task.title}</h3><p>{task.description || "No description provided."}</p>{task.due_date && <small className="due-date">◷ {new Date(`${task.due_date}T00:00:00`).toLocaleDateString()}</small>}<footer><span className="task-assignee">{task.assignee_name ? task.assignee_name.split(" ").map((part) => part[0]).join("").slice(0, 2) : "—"}</span>{user.role === "admin" && !isArchived && <button type="button" className="delete-task" aria-label={`Delete ${task.title}`} onClick={() => handleDeleteTask(task)}>×</button>}</footer></article>)}</section>)}</div>}
          </section>
        </>
      )}
    </main>
  );
}
