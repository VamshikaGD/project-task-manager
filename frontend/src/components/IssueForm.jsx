import { useState } from "react";

import { ISSUE_SEVERITIES } from "../issues";
import AssigneeOptions from "./AssigneeOptions";

// employees is only given to admins, because only they can assign issues.
export default function IssueForm({ tasks, employees, onSubmit }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [severity, setSeverity] = useState("Medium");
  const [taskId, setTaskId] = useState("");
  const [assigneeId, setAssigneeId] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    if (!title.trim()) {
      setError("Issue title cannot be blank.");
      return;
    }

    setSaving(true);
    setError("");
    try {
      await onSubmit({
        title: title.trim(),
        description: description.trim() || null,
        severity,
        task_id: taskId ? Number(taskId) : null,
        assignee_id: assigneeId ? Number(assigneeId) : null,
      });
    } catch (requestError) {
      setError(requestError.message);
      setSaving(false);
    }
  }

  return (
    <form className="task-form" onSubmit={handleSubmit}>
      <label>
        Issue title
        <input value={title} maxLength="150" onChange={(event) => setTitle(event.target.value)} disabled={saving} />
      </label>
      <label>
        Description
        <textarea value={description} onChange={(event) => setDescription(event.target.value)} disabled={saving} rows="3" />
      </label>
      <div className="form-row">
        <label>
          Severity
          <select value={severity} onChange={(event) => setSeverity(event.target.value)} disabled={saving}>
            {ISSUE_SEVERITIES.map((item) => <option key={item}>{item}</option>)}
          </select>
        </label>
        <label>
          Linked task (optional)
          <select value={taskId} onChange={(event) => setTaskId(event.target.value)} disabled={saving}>
            <option value="">No task</option>
            {tasks.map((task) => <option key={task.id} value={task.id}>{task.title}</option>)}
          </select>
        </label>
        {employees && <label>
          Assignee
          <select value={assigneeId} onChange={(event) => setAssigneeId(event.target.value)} disabled={saving}>
            <option value="">Unassigned</option>
            <AssigneeOptions employees={employees} />
          </select>
        </label>}
      </div>
      {error && <p className="form-error" role="alert">{error}</p>}
      <button type="submit" disabled={saving}>{saving ? "Saving..." : "Raise issue"}</button>
    </form>
  );
}
