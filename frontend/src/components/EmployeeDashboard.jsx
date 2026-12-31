import { markNotificationRead } from "../api/client";
import { useToast } from "../context/ToastContext";
import { announceNotificationsChanged } from "../notifications";
import { statusClass } from "../taskStatus";
import DeadlineLabel from "./DeadlineLabel";
import ProgressBar from "./ProgressBar";
import StatCard from "./StatCard";

export default function EmployeeDashboard({ data }) {
  const showToast = useToast();
  const deadlines = [...data.overdue_tasks, ...data.due_soon_tasks];
  const percent = data.total_tasks ? Math.round((data.completed_tasks / data.total_tasks) * 100) : 0;

  // The same as on the Notifications page: mark it as read, then follow its link.
  async function openNotification(item) {
    try {
      if (!item.read_at) {
        await markNotificationRead(item.id);
        announceNotificationsChanged();
      }
      window.location.hash = item.link;
    } catch (requestError) {
      showToast(requestError.message, "error");
    }
  }

  return (
    <>
      <section className="stat-grid" aria-label="My totals">
        <StatCard label="My projects" value={data.active_projects} icon="projects" color="violet" href="#/" />
        <StatCard label="My tasks" value={data.total_tasks} icon="tasks" color="teal" href="#/employee/tasks" />
        <StatCard label="Overdue" value={data.overdue_tasks.length} icon="overdue" color="red" href="#/employee/tasks" />
        <StatCard label="Due soon" value={data.due_soon_tasks.length} icon="dueSoon" color="amber" href="#/employee/tasks" />
      </section>

      <div className="dashboard-panels">
        <section className="dashboard-panel">
          <h2>My progress</h2>
          {data.total_tasks === 0
            ? <p className="dashboard-empty">You have no tasks yet. New ones will show up here.</p>
            : <div className="my-progress">
                <strong>{percent}%</strong>
                <ProgressBar completed={data.completed_tasks} total={data.total_tasks} />
              </div>}
        </section>

        <section className="dashboard-panel">
          <h2>Overdue and due soon</h2>
          {deadlines.length === 0
            ? <p className="dashboard-empty">Nothing is overdue or due soon. You are on track!</p>
            : <ul className="dashboard-list">
                {deadlines.map((task) => (
                  <li key={task.id}>
                    <a href={`#/projects/${task.project_id}`}>
                      <strong>{task.title}</strong>
                      <span className="bar-text">{task.project_name}</span>
                      <DeadlineLabel task={task} />
                    </a>
                  </li>
                ))}
              </ul>}
        </section>

        <section className="dashboard-panel">
          <h2>Issues assigned to me</h2>
          {data.assigned_issues.length === 0
            ? <p className="dashboard-empty">No open issues are assigned to you.</p>
            : <ul className="dashboard-list">
                {data.assigned_issues.map((issue) => (
                  <li key={issue.id}>
                    <a href={`#/issues/${issue.id}`}>
                      <strong>{issue.title}</strong>
                      <span className="dashboard-badges">
                        <span className={`priority-badge priority-${issue.severity.toLowerCase()}`}>{issue.severity} severity</span>
                        <span className={`status status-${statusClass(issue.status)}`}>{issue.status}</span>
                      </span>
                    </a>
                  </li>
                ))}
              </ul>}
        </section>

        <section className="dashboard-panel">
          <h2>Recent notifications</h2>
          {data.recent_notifications.length === 0
            ? <p className="dashboard-empty">You have no notifications yet.</p>
            : <ul className="dashboard-list">
                {data.recent_notifications.map((item) => (
                  <li key={item.id}>
                    <a href={item.link} onClick={(event) => { event.preventDefault(); openNotification(item); }}>
                      <strong>{item.message}</strong>
                      <span className="bar-text">{!item.read_at && <b>New · </b>}{new Date(item.created_at).toLocaleString()}</span>
                    </a>
                  </li>
                ))}
              </ul>}
        </section>
      </div>
    </>
  );
}
