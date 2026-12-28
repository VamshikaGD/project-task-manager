import { useAuth } from "../context/AuthContext";

export default function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="auth-loading"><span className="spinner"/>Restoring your session…</div>;
  if (!user) {
    window.history.replaceState(null, "", `${window.location.pathname}#/login`);
    return null;
  }
  return children;
}
