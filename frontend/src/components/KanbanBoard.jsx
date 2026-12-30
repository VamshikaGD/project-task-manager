import { useState } from "react";

import { TASK_STATUSES, statusClass } from "../taskStatus";

// The card under the mouse, or null when the mouse is below the last card.
function findBeforeId(column, mouseY) {
  const cards = [...column.querySelectorAll(".kanban-card:not(.is-dragging)")];
  const card = cards.find((item) => {
    const box = item.getBoundingClientRect();
    return mouseY < box.top + box.height / 2;
  });
  return card ? Number(card.dataset.id) : null;
}

export default function KanbanBoard({ tasks, canDrag, canDelete, onMove, onDelete }) {
  const [draggingId, setDraggingId] = useState(null);
  const [target, setTarget] = useState(null);

  function columnTasks(status) {
    return tasks
      .filter((task) => task.status === status)
      .sort((a, b) => a.position - b.position || a.id - b.id);
  }

  function handleDragOver(event, status) {
    if (!draggingId) return;
    event.preventDefault();
    const beforeId = findBeforeId(event.currentTarget, event.clientY);
    if (target?.status !== status || target.beforeId !== beforeId) setTarget({ status, beforeId });
  }

  function endDrag() {
    setDraggingId(null);
    setTarget(null);
  }

  function handleDrop(event, status) {
    event.preventDefault();
    const task = tasks.find((item) => item.id === draggingId);
    endDrag();
    if (!task) return;
    const beforeId = findBeforeId(event.currentTarget, event.clientY);
    const column = columnTasks(status);
    const nextId = column[column.indexOf(task) + 1]?.id ?? null;
    // Dropped where it already was: nothing to save.
    if (task.status === status && nextId === beforeId) return;
    onMove(task, status, beforeId);
  }

  return (
    <div className="kanban-board">
      {TASK_STATUSES.map(({ value, label }) => {
        const cards = columnTasks(value);
        const isTarget = target?.status === value;
        return (
          <section
            key={value}
            className={`kanban-column ${isTarget && target.beforeId === null ? "drop-at-end" : ""}`}
            aria-label={label}
            onDragOver={(event) => handleDragOver(event, value)}
            onDrop={(event) => handleDrop(event, value)}
          >
            <header>
              <span className={`column-dot dot-${statusClass(value)}`} />
              {label}
              <span className="column-count">{cards.length}</span>
            </header>
            {cards.map((task) => (
              <article
                key={task.id}
                data-id={task.id}
                className={`kanban-card ${draggingId === task.id ? "is-dragging" : ""} ${isTarget && target.beforeId === task.id ? "drop-before" : ""}`}
                draggable={canDrag}
                onDragStart={(event) => {
                  event.dataTransfer.setData("text/plain", String(task.id));
                  setDraggingId(task.id);
                }}
                onDragEnd={endDrag}
              >
                <span className={`priority-badge priority-${task.priority.toLowerCase()}`}>{task.priority}</span>
                <h3>{task.title}</h3>
                <p>{task.description || "No description provided."}</p>
                {task.due_date && <small className="due-date">◷ {new Date(`${task.due_date}T00:00:00`).toLocaleDateString()}</small>}
                <footer>
                  <span className="task-assignee" title={task.assignee_name || "Unassigned"}>
                    {task.assignee_name ? task.assignee_name.split(" ").map((part) => part[0]).join("").slice(0, 2) : "—"}
                  </span>
                  {canDelete && <button type="button" className="delete-task" aria-label={`Delete ${task.title}`} onClick={() => onDelete(task)}>×</button>}
                </footer>
              </article>
            ))}
          </section>
        );
      })}
    </div>
  );
}
