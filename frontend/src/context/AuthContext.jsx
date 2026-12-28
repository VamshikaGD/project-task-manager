import { createContext, useContext, useEffect, useMemo, useState } from "react";
import * as api from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    api.getMe().then(setUser).catch(() => setUser(null)).finally(() => active && setLoading(false));
    const expired = () => {
      setUser(null);
      window.history.replaceState(null, "", `${window.location.pathname}#/login`);
    };
    window.addEventListener("taskflow:session-expired", expired);
    return () => {
      active = false;
      window.removeEventListener("taskflow:session-expired", expired);
    };
  }, []);

  async function signIn(credentials) {
    const result = await api.login(credentials);
    setUser(result.user);
    return result.user;
  }

  async function signUp(details) {
    const result = await api.register(details);
    setUser(result.user);
    return result.user;
  }

  async function signOut() {
    try { await api.logout(); } finally {
      setUser(null);
      window.history.replaceState(null, "", `${window.location.pathname}#/login`);
    }
  }

  async function changeUser(credentials) {
    const result = await api.switchUser(credentials);
    setUser(null);
    await Promise.resolve();
    setUser(result.user);
    return result.user;
  }

  const value = useMemo(() => ({ user, loading, signIn, signUp, signOut, changeUser, setUser }), [user, loading]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
