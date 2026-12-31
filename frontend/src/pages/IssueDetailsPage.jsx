import { useEffect, useState } from "react";

import { addIssueComment, getEmployees, getIssue, getProjectMembers, reopenIssue, updateIssue } from "../api/client";
import AssigneeOptions from "../components/AssigneeOptions";
import CommentForm from "../components/CommentForm";
import ErrorState from "../components/ErrorState";
import LoadingState from "../components/LoadingState";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { ISSUE_STATUSES } from "../issues";
import { statusClass } from "../taskStatus";

const formatTime = (value) => new Date(value).toLocaleString();

export default function IssueDetailsPage({ issueId }) {
  const { user } = useAuth();
  const showToast = useToast();
  const [issue, setIssue] = useState(null);
  const [members, setMembers] = useState([]);
  const [employees, setEmployees] = useState([]);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function loadIssue() {
    setError("");
    try {
      const loaded = await getIssue(issueId);
      // An assignee from outside the project may not see its member list.
      if (loaded.is_project_member) setMembers(await getProjectMembers(loaded.project_id));
      if (user.role === "admin") setEmployees(await getEmployees());
      setIssue(loaded);
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  useEffect(() => {
    loadIssue();
  }, [issueId]);

  // Every change returns the whole issue, with its new history.
  async function save(request, message) {
    setSaving(true);
    try {
      setIssue(await request);
      showToast(message);
    } catch (requestError) {
      showToast(requestError.message, "error");
    } finally {
      setSaving(false);
    }
  }

  async function handleComment(body) {
    setIssue(await addIssueComment(issueId, body));
    showToast("Comment added");
  }

  if (error) return <main><ErrorState message={error} onRetry={loadIssue} /></main>;
  if (!issue) return <main><LoadingState label="Loading issue..." /></main>;

  const isAdmin = user.role === "admin";
  const isAssignee = issue.assignee_id === user.id;
  const canChangeStatus = !issue.is_archived && (isAdmin || isAssignee);
  const canReopen = !issue.is_archived
    && ["Resolved", "Closed"].includes(issue.status)
    && (isAdmin || isAssignee || issue.reporter_id === user.id);
  // The assignee can be mentioned too, even from outside the project.
  const canMention = issue.is_project_member && issue.assignee_id && !members.some((member) => member.id === issue.assignee_id)
    ? [...members, { id: issue.assignee_id, name: issue.assignee_name }]
    : members;

  return (
    <main>
      {issue.is_project_member && <a className="issue-back" href={`#/projects/${issue.project_id}/issues`}>&larr; Back to {issue.project_name}</a>}
      <header className="page-header detail-header">
        <div>
          <p className="eyebrow">Issue #{issue.id}</p>
          <h1>{issue.title}</h1>
        </div>
        {canReopen && <div className="header-actions">
          <button type="button" onClick={() => save(reopenIssue(issueId), "Issue reopened")} disabled={saving}>Reopen issue</button>
        </div>}
      </header>

      {issue.is_archived && <p className="archive-banner" role="status"><strong>This project is archived and read-only.</strong></p>}

      <section className="form-panel">
        <p className="plain-text">{issue.description || "No description provided."}</p>
        <dl className="issue-facts">
          <div>
            <dt>Status</dt>
            <dd>{canChangeStatus
              ? <select className={`status status-${statusClass(issue.status)}`} aria-label="Issue status" value={issue.status} disabled={saving} onChange={(event) => save(updateIssue(issueId, { status: event.target.value }), `Issue moved to ${event.target.value}`)}>
                  {ISSUE_STATUSES.map((status) => <option key={status}>{status}</option>)}
                </select>
              : <span className={`status status-${statusClass(issue.status)}`}>{issue.status}</span>}</dd>
          </div>
          <div><dt>Severity</dt><dd><span className={`priority-badge priority-${issue.severity.toLowerCase()}`}>{issue.severity}</span></dd></div>
          <div>
            <dt>Assignee</dt>
            <dd>{isAdmin && !issue.is_archived
              ? <select className="assignee-select" aria-label="Issue assignee" value={issue.assignee_id || ""} disabled={saving} onChange={(event) => save(updateIssue(issueId, { assignee_id: event.target.value ? Number(event.target.value) : null }), "Assignee updated")}>
                  <option value="">Unassigned</option>
                  <AssigneeOptions employees={employees} currentId={issue.assignee_id} />
                </select>
              : issue.assignee_name || "Unassigned"}</dd>
          </div>
          <div><dt>Reporter</dt><dd>{issue.reporter_name}</dd></div>
          <div><dt>Linked task</dt><dd>{issue.task_title || (issue.task_id ? "Another member's task" : "None")}</dd></div>
          <div><dt>Created</dt><dd>{formatTime(issue.created_at)}</dd></div>
          <div><dt>Updated</dt><dd>{formatTime(issue.updated_at)}</dd></div>
        </dl>
      </section>

      <section className="form-panel">
        <h2>Comments</h2>
        {issue.comments.length === 0 && <p className="plain-text">No comments yet.</p>}
        {issue.comments.map((comment) => (
          <article key={comment.id} className="issue-comment">
            <strong>{comment.author_name}</strong> <time>{formatTime(comment.created_at)}</time>
            <p className="plain-text">{comment.body}</p>
          </article>
        ))}
        {!issue.is_archived && <CommentForm members={canMention} onSubmit={handleComment} />}
      </section>

      <section className="form-panel">
        <h2>History</h2>
        {issue.activities.map((item) => (
          <div className="timeline-entry" key={item.id}>
            <span className="timeline-dot" />
            <div><strong>{item.details}</strong><time>{item.actor_name} · {formatTime(item.created_at)}</time></div>
          </div>
        ))}
      </section>
    </main>
  );
}
