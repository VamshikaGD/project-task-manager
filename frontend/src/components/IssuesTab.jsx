import { useEffect, useState } from "react";

import { createIssue, getEmployees, getProjectIssues, getProjectTasks } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { statusClass } from "../taskStatus";
import ErrorState from "./ErrorState";
import IssueForm from "./IssueForm";
import LoadingState from "./LoadingState";

export default function IssuesTab({ projectId, isArchived }) {
  const { user } = useAuth();
  const showToast = useToast();
  const [issues, setIssues] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  // The tasks and employees to choose from. Empty while the form is closed.
  const [choices, setChoices] = useState(null);

  async function loadIssues() {
    setLoading(true);
    setError("");
    try {
      setIssues(await getProjectIssues(projectId));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadIssues();
  }, [projectId]);

  async function openForm() {
    try {
      const [tasks, employees] = await Promise.all([
        getProjectTasks(projectId),
        user.role === "admin" ? getEmployees() : null,
      ]);
      setChoices({ tasks, employees });
    } catch (requestError) {
      showToast(requestError.message, "error");
    }
  }

  async function handleCreate(data) {
    await createIssue(projectId, data);
    setChoices(null);
    showToast("Issue raised");
    await loadIssues();
  }

  return (
    <section>
      <div className="section-header">
        <h2>Issues</h2>
        {!isArchived && <div className="section-tools">
          <button type="button" className="primary-button" onClick={openForm}>＋ Raise issue</button>
        </div>}
      </div>

      {choices && !isArchived && (
        <section className="form-panel">
          <h3>Raise issue</h3>
          <IssueForm tasks={choices.tasks} employees={choices.employees} onSubmit={handleCreate} />
          <button type="button" className="secondary-button" onClick={() => setChoices(null)}>Cancel</button>
        </section>
      )}

      {loading && <LoadingState label="Loading issues..." />}
      {!loading && error && <ErrorState message={error} onRetry={loadIssues} />}
      {!loading && !error && issues.length === 0 && <p className="state-message">This project has no issues yet.</p>}
      {!loading && !error && issues.length > 0 && (
        <div className="task-list issue-list">
          {issues.map((issue) => (
            <article key={issue.id} className="task-card">
              <div>
                <h3><a href={`#/issues/${issue.id}`}>{issue.title}</a></h3>
                <p>Raised by {issue.reporter_name} · {issue.assignee_name ? `Assigned to ${issue.assignee_name}` : "Unassigned"}</p>
                <span className={`priority-badge priority-${issue.severity.toLowerCase()}`}>{issue.severity} severity</span>
              </div>
              <span className={`status status-${statusClass(issue.status)}`}>{issue.status}</span>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
