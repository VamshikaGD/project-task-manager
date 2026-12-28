import { useState } from "react";

import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { signIn, signUp } = useAuth();
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("employee");
  const [rememberMe, setRememberMe] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setError("");

    if (!email.trim()) {
      setError("Enter an email address to continue.");
      return;
    }
    if (!password) {
      setError("Enter a password to continue.");
      return;
    }
    if (mode === "register" && !name.trim()) {
      setError("Enter a name for your account.");
      return;
    }

    setLoading(true);
    try {
      const user =
        mode === "register"
          ? await signUp({
              name: name.trim(),
              email: email.trim(),
              password,
              role,
            })
          : await signIn({
              email: email.trim(),
              password,
              remember_me: rememberMe,
            });
      window.location.hash =
        user.role === "admin" ? "#/dashboard" : "#/employee/dashboard";
    } catch (requestError) {
      setError(requestError.message || "Unable to continue with that account.");
    } finally {
      setLoading(false);
    }
  }

  function switchMode(nextMode) {
    setMode(nextMode);
    setError("");
  }

  return (
    <main className="login-screen">
      <section className="login-card">
        <a className="login-brand" href="#/login">
          <span className="brand-mark">T</span>
          taskflow<span className="brand-dot">.</span>
        </a>
        <div className="login-intro">
          <p className="eyebrow">EMAIL AUTHENTICATION</p>
          <h1>{mode === "login" ? "Welcome back" : "Create an account"}</h1>
          <p>
            {mode === "login"
              ? "Enter the email address you used when creating your account."
              : "Choose a role and create your account."}
          </p>
        </div>

        <form onSubmit={submit} className="login-form">
          {mode === "register" && (
            <label>
              Name
              <input
                type="text"
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="Your name"
                required
              />
            </label>
          )}
          <label>
            Email address
            <input
              type="text"
              autoComplete="off"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="Enter your email address"
              required
            />
          </label>
          <label>
            Password
            <input
              type="password"
              autoComplete={
                mode === "login" ? "current-password" : "new-password"
              }
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Enter your password"
              required
            />
          </label>
          {mode === "register" && (
            <label>
              Account role
              <select
                value={role}
                onChange={(event) => setRole(event.target.value)}
              >
                <option value="employee">Employee</option>
                <option value="admin">Admin</option>
              </select>
            </label>
          )}
          {mode === "login" && (
            <label className="remember-option">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(event) => setRememberMe(event.target.checked)}
              />
              Remember this session
            </label>
          )}
          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}
          <button className="login-submit" disabled={loading}>
            {loading
              ? "Please wait..."
              : mode === "login"
                ? "Sign in"
                : "Create account"}
          </button>
        </form>

        <div className="login-options">
          {mode === "login" ? (
            <button
              type="button"
              className="text-button"
              onClick={() => switchMode("register")}
            >
              Create an account
            </button>
          ) : (
            <button
              type="button"
              className="text-button"
              onClick={() => switchMode("login")}
            >
              Back to sign in
            </button>
          )}
        </div>
        <p className="login-secure">Email and password are required.</p>
      </section>
      <aside className="login-aside">
        <div className="login-aside-copy">
          <p>
            Make space for
            <br />
            <strong>great work.</strong>
          </p>
          <span>Use your email address to try the Admin or Employee workspace.</span>
        </div>
      </aside>
    </main>
  );
}
