import { useState } from "react";

import { updateProfile } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function CompleteProfilePage() {
  const { user, setUser, signOut } = useAuth();
  const [designation, setDesignation] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      setUser(await updateProfile({ name: user.name, department: user.department, designation }));
    } catch (requestError) {
      setError(requestError.message);
      setBusy(false);
    }
  }

  return (
    <main className="complete-profile">
      <section className="form-panel">
        <p className="eyebrow">ONE LAST STEP</p>
        <h1>Welcome, {user.name}</h1>
        <p>Add your designation (job title) to continue.</p>
        <form className="login-form" onSubmit={submit}>
          <label>
            Designation
            <input
              value={designation}
              onChange={(event) => setDesignation(event.target.value)}
              placeholder="For example, Product Designer"
              required
              maxLength="100"
              autoFocus
            />
          </label>
          {error && <p className="login-error" role="alert">{error}</p>}
          <div className="modal-actions">
            <button type="button" className="button-quiet" onClick={signOut}>Log out</button>
            <button disabled={busy}>{busy ? "Saving…" : "Save and continue"}</button>
          </div>
        </form>
      </section>
    </main>
  );
}
