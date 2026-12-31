import { useAuth } from "../context/AuthContext";

export default function Unauthorized() {
  const { user } = useAuth();
  const dashboard = user?.role === "admin" ? "#/dashboard" : "#/employee/dashboard";
  return <main className="unauthorized-page"><div className="unauthorized-icon">!</div><p className="eyebrow">403 · ACCESS RESTRICTED</p><h1>You don’t have access to this area</h1><p>This page is reserved for another TaskFlow role. Your account and session are still active.</p><a href={dashboard}>Return to my dashboard</a></main>;
}
