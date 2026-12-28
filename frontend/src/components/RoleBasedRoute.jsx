import { useAuth } from "../context/AuthContext";
import Unauthorized from "../pages/Unauthorized";

export default function RoleBasedRoute({ role, children }) {
  const { user } = useAuth();
  return user?.role === role ? children : <Unauthorized />;
}
