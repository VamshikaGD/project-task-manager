import { useState } from "react";

import { createEmployee } from "../api/client";
import PasswordInput from "./PasswordInput";
import { useToast } from "../context/ToastContext";

const emptyForm = { name: "", email: "", password: "", department: "", designation: "" };

export default function AccountCreateForm({ role }) {
  const showToast = useToast();
  const [form, setForm] = useState(emptyForm);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const label = role === "admin" ? "admin" : "employee";

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await createEmployee({
        ...form,
        role,
        department: form.department || null,
      });
      setForm(emptyForm);
      showToast(`${label[0].toUpperCase()}${label.slice(1)} account created. They can sign in now.`);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="form-panel employee-create">
      <h2>Create {label} account</h2>
      {error && <p className="login-error" role="alert">{error}</p>}
      <form className="employee-form" onSubmit={submit}>
        <label>Full name<input required maxLength="100" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })}/></label>
        <label>Email address<input type="text" required value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })}/></label>
        <label>Password (at least 8 characters)<PasswordInput autoComplete="new-password" required minLength="8" maxLength="200" value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })}/></label>
        <label>Department<input maxLength="100" value={form.department} onChange={(event) => setForm({ ...form, department: event.target.value })}/></label>
        <label>Designation<input required maxLength="100" value={form.designation} onChange={(event) => setForm({ ...form, designation: event.target.value })}/></label>
        <div className="employee-create-actions">
          <span>The account receives the {label} role and can log in with this email and password.</span>
          <button disabled={busy}>{busy ? "Creating…" : `Create ${label}`}</button>
        </div>
      </form>
    </section>
  );
}
