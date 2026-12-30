import { useEffect, useState } from "react";

import { getDashboard } from "../api/client";
import ErrorState from "../components/ErrorState";
import LoadingState from "../components/LoadingState";

export default function DashboardPage({ onBack }) {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadDashboard() {
    setLoading(true);
    setError("");
    try {
      setDashboard(await getDashboard());
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  return (
    <main>
      <button type="button" className="back-button" onClick={onBack}>
        &larr; Back to projects
      </button>
      <header className="page-header">
        <div>
          <p className="eyebrow">Overview</p>
          <h1>Dashboard</h1>
        </div>
        <button type="button" onClick={loadDashboard} disabled={loading}>
          Refresh
        </button>
      </header>

      {loading && <LoadingState label="Loading dashboard..." />}
      {!loading && error && (
        <ErrorState message={error} onRetry={loadDashboard} />
      )}
      {!loading && !error && dashboard && (
        <>
          <section className="dashboard-grid" aria-label="Task totals">
            <article>
              <span>Total projects</span>
              <strong>{dashboard.total_projects}</strong>
            </article>
            <article>
              <span>Total tasks</span>
              <strong>{dashboard.total_tasks}</strong>
            </article>
            <article>
              <span>Completed</span>
              <strong>{dashboard.completed_tasks}</strong>
            </article>
            <article>
              <span>Pending</span>
              <strong>{dashboard.pending_tasks}</strong>
            </article>
            <article>
              <span>In progress</span>
              <strong>{dashboard.in_progress_tasks}</strong>
            </article>
            <article>
              <span>Review</span>
              <strong>{dashboard.review_tasks}</strong>
            </article>
          </section>

          <section className="employee-section">
            <div className="section-header workload-heading"><div><p className="eyebrow">Team capacity</p><h2>Employee workload</h2></div><span className="capacity-note">Open tasks per teammate</span></div>
            {dashboard.tasks_per_employee.length === 0 ? (
              <p className="state-message">No employees have been added.</p>
            ) : (
              <div className="workload-list">
                {dashboard.tasks_per_employee.map((employee) => (
                  <article className="workload-card" key={employee.employee_id}>
                    <span className="workload-avatar">{employee.employee_name.split(" ").map((part) => part[0]).join("").slice(0, 2)}</span>
                    <div className="workload-main"><strong>{employee.employee_name}</strong><div className="workload-track"><span style={{ width: `${Math.min(100, employee.open_tasks * 12.5)}%` }} /></div><small>{employee.open_tasks} open · {employee.completed_tasks} completed{employee.overdue_tasks ? ` · ${employee.overdue_tasks} overdue` : ""}</small></div>
                    <span className={`workload-level ${employee.open_tasks >= 8 ? "workload-high" : employee.open_tasks >= 5 ? "workload-medium" : "workload-normal"}`}>{employee.open_tasks >= 8 ? "High load" : employee.open_tasks >= 5 ? "Busy" : "Balanced"}</span>
                  </article>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </main>
  );
}
