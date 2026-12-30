import { useState } from "react";

import PasswordInput from "../components/PasswordInput";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { signIn } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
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

    setLoading(true);
    try {
      const user = await signIn({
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

  return (
    <main className="login-screen">
      <section className="login-card">
        <a className="login-brand" href="#/login">
          <span className="brand-mark">T</span>
          taskflow<span className="brand-dot">.</span>
        </a>
        <div className="login-intro">
          <p className="eyebrow">EMAIL AUTHENTICATION</p>
          <h1>Welcome back</h1>
          <p>Enter the email address and password provided by your administrator.</p>
        </div>

        <form onSubmit={submit} className="login-form">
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
            <PasswordInput
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Enter your password"
              required
            />
          </label>
          <label className="remember-option">
            <input
              type="checkbox"
              checked={rememberMe}
              onChange={(event) => setRememberMe(event.target.checked)}
            />
            Remember this session
          </label>
          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}
          <button className="login-submit" disabled={loading}>
            {loading ? "Please wait..." : "Sign in"}
          </button>
        </form>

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
