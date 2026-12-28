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
          </section>

          <section className="employee-section">
            <h2>Tasks per employee</h2>
            {dashboard.tasks_per_employee.length === 0 ? (
              <p className="state-message">No employees have been added.</p>
            ) : (
              <div className="employee-list">
                {dashboard.tasks_per_employee.map((employee) => (
                  <article key={employee.employee_id}>
                    <span>{employee.employee_name}</span>
                    <strong>{employee.task_count}</strong>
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
