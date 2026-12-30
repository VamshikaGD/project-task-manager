import { useState } from "react";

import { changePassword } from "../api/client";
import { useToast } from "../context/ToastContext";
import PasswordInput from "./PasswordInput";

const emptyForm = { current: "", next: "", confirm: "" };

export default function ChangePasswordForm() {
  const showToast = useToast();
  const [form, setForm] = useState(emptyForm);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    if (form.next !== form.confirm) {
      setError("The new passwords do not match.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await changePassword({ current_password: form.current, new_password: form.next });
      setForm(emptyForm);
      showToast("Password changed. Your other sessions were logged out.");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="profile-form password-form" onSubmit={submit}>
      <div>
        <h2>Change password</h2>
        <p>Use at least 8 characters. Your other sessions will be logged out.</p>
      </div>
      <label>
        Current password
        <PasswordInput
          autoComplete="current-password"
          value={form.current}
          onChange={(event) => setForm({ ...form, current: event.target.value })}
          required
        />
      </label>
      <div className="profile-form-row">
        <label>
          New password
          <PasswordInput
            autoComplete="new-password"
            value={form.next}
            onChange={(event) => setForm({ ...form, next: event.target.value })}
            required
            minLength="8"
            maxLength="200"
          />
        </label>
        <label>
          Confirm new password
          <PasswordInput
            autoComplete="new-password"
            value={form.confirm}
            onChange={(event) => setForm({ ...form, confirm: event.target.value })}
            required
          />
        </label>
      </div>
      {error && <p className="form-error" role="alert">{error}</p>}
      <button disabled={busy}>{busy ? "Changing…" : "Change password"}</button>
    </form>
  );
}
