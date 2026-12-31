import DonutChart from "./DonutChart";
import ProgressBar from "./ProgressBar";
import StatCard from "./StatCard";

// 8 open tasks fill the bar.
const FULL_LOAD = 8;

// Green, amber from 5 and red from 8.
function workloadColor(openTasks) {
  if (openTasks >= FULL_LOAD) return "bar-critical";
  return openTasks >= 5 ? "bar-medium" : "bar-good";
}

export default function AdminDashboard({ data }) {
  const mostIssues = Math.max(...data.open_issues_by_severity.map((row) => row.count));

  return (
    <>
      <section className="stat-grid" aria-label="Totals">
        <StatCard label="Active projects" value={data.active_projects} icon="projects" color="violet" href="#/" />
        <StatCard label="Total tasks" value={data.total_tasks} icon="tasks" color="teal" href="#/" />
        <StatCard label="Overdue tasks" value={data.overdue_tasks} icon="overdue" color="red" href="#/calendar" />
        <StatCard label="Open issues" value={data.open_issues} icon="issues" color="amber" href="#/" />
      </section>

      <div className="dashboard-panels">
        <section className="dashboard-panel">
          <h2>Tasks by status</h2>
          {data.total_tasks === 0
            ? <p className="dashboard-empty">No tasks yet. Add one to a project to see the chart.</p>
            : <DonutChart rows={data.tasks_by_status} />}
        </section>

        <section className="dashboard-panel">
          <h2>Open issues by severity</h2>
          {data.open_issues === 0
            ? <p className="dashboard-empty">No open issues. Everything is running smoothly!</p>
            : <ul className="severity-bars">
                {data.open_issues_by_severity.map((row) => (
                  <li key={row.severity}>
                    <span>{row.severity}</span>
                    <span className="bar-track"><span className={`bar-${row.severity.toLowerCase()}`} style={{ width: `${(row.count / mostIssues) * 100}%` }} /></span>
                    <strong>{row.count}</strong>
                  </li>
                ))}
              </ul>}
        </section>

        <section className="dashboard-panel">
          <h2>Project progress</h2>
          {data.projects.length === 0
            ? <p className="dashboard-empty">No active projects yet. Create one to get started.</p>
            : <ul className="dashboard-list">
                {data.projects.map((project) => (
                  <li key={project.id}>
                    <a href={`#/projects/${project.id}`}>
                      <strong>{project.name}</strong>
                      <ProgressBar completed={project.completed_tasks} total={project.total_tasks} />
                    </a>
                  </li>
                ))}
              </ul>}
        </section>

        <section className="dashboard-panel">
          <h2>Team workload</h2>
          <ul className="dashboard-list">
            {data.workload.map((person) => {
              const percent = Math.min(100, Math.round((person.open_tasks / FULL_LOAD) * 100));
              return (
                <li key={person.id} className="dashboard-row">
                  <strong>{person.name}</strong>
                  <span className="bar-text">{person.open_tasks} open {person.open_tasks === 1 ? "task" : "tasks"} · {percent}%</span>
                  <span className="bar-track"><span className={workloadColor(person.open_tasks)} style={{ width: `${percent}%` }} /></span>
                </li>
              );
            })}
          </ul>
        </section>
      </div>
    </>
  );
}
