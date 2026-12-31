import { useEffect, useState } from "react";

import { getDashboard } from "../api/client";
import AdminDashboard from "../components/AdminDashboard";
import EmployeeDashboard from "../components/EmployeeDashboard";
import ErrorState from "../components/ErrorState";
import LoadingState from "../components/LoadingState";
import { useAuth } from "../context/AuthContext";
import { iso } from "../dates";

export default function DashboardPage() {
  const { user } = useAuth();
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadDashboard() {
    setLoading(true);
    setError("");
    try {
      setDashboard(await getDashboard(iso(new Date())));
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
      <header className="page-header">
        <div>
          <p className="eyebrow">Overview</p>
          <h1>{user.role === "admin" ? "Dashboard" : `Hello, ${user.name}!`}</h1>
          <p>{user.role === "admin" ? "Active projects at a glance." : "Here is your work at a glance."}</p>
        </div>
        <button type="button" onClick={loadDashboard} disabled={loading}>
          Refresh
        </button>
      </header>

      {loading && <LoadingState label="Loading dashboard..." />}
      {!loading && error && <ErrorState message={error} onRetry={loadDashboard} />}
      {!loading && !error && dashboard && (user.role === "admin"
        ? <AdminDashboard data={dashboard} />
        : <EmployeeDashboard data={dashboard} />)}
    </main>
  );
}
