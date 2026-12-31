import { useState } from "react";

import { iso } from "../dates";
import StatusOptions from "./StatusOptions";

export default function TaskForm({
  employees,
  initialTask,
  submitLabel,
  onSubmit,
}) {
  const [title, setTitle] = useState(initialTask?.title || "");
  const [description, setDescription] = useState(
    initialTask?.description || "",
  );
  const [assigneeId, setAssigneeId] = useState(
    initialTask?.assignee_id?.toString() || "",
  );
  const [status, setStatus] = useState(initialTask?.status || "Todo");
  const [priority, setPriority] = useState(initialTask?.priority || "Medium");
  const [dueDate, setDueDate] = useState(initialTask?.due_date || "");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const today = iso(new Date());

  async function handleSubmit(event) {
    event.preventDefault();
    if (!title.trim()) {
      setError("Task title cannot be blank.");
      return;
    }
    if (event.target.elements.dueDate.validity.badInput) {
      setError("Enter a complete due date.");
      return;
    }
    // An overdue task keeps its old date, so check only a new or changed one.
    if (dueDate && dueDate !== initialTask?.due_date && dueDate < today) {
      setError("The due date cannot be before today.");
      return;
    }

    setSaving(true);
    setError("");
    try {
      await onSubmit({
        title: title.trim(),
        description: description.trim() || null,
        assignee_id: assigneeId ? Number(assigneeId) : null,
        status,
        priority,
        due_date: dueDate || null,
      });
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="task-form" onSubmit={handleSubmit} noValidate>
      <label>
        Task title
        <input
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          disabled={saving}
        />
      </label>
      <label>
        Description
        <textarea
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          disabled={saving}
          rows="3"
        />
      </label>
      <div className="form-row">
        <label>
          Assignee
          <select
            value={assigneeId}
            onChange={(event) => setAssigneeId(event.target.value)}
            disabled={saving}
          >
            <option value="">Unassigned</option>
            {employees.map((employee) => (
              <option key={employee.id} value={employee.id}>
                {employee.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Status
          <select
            value={status}
            onChange={(event) => setStatus(event.target.value)}
            disabled={saving}
          >
            <StatusOptions />
          </select>
        </label>
        <label>
          Priority
          <select
            value={priority}
            onChange={(event) => setPriority(event.target.value)}
            disabled={saving}
          >
            <option value="Low">Low</option>
            <option value="Medium">Medium</option>
            <option value="High">High</option>
          </select>
        </label>
        <label>
          Due date
          <input type="date" name="dueDate" min={today} value={dueDate} onChange={(event) => setDueDate(event.target.value)} disabled={saving} />
        </label>
      </div>
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      <button type="submit" disabled={saving}>
        {saving ? "Saving..." : submitLabel}
      </button>
    </form>
  );
}
