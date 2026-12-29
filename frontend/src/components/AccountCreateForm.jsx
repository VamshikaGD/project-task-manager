import { useState } from "react";

import { createEmployee } from "../api/client";

const emptyForm = { name: "", email: "", password: "", department: "", designation: "" };

export default function AccountCreateForm({ role }) {
  const [form, setForm] = useState(emptyForm);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const label = role === "admin" ? "admin" : "employee";

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setSuccess("");
    try {
      await createEmployee({
        ...form,
        role,
        department: form.department || null,
        designation: form.designation || null,
      });
      setForm(emptyForm);
      setSuccess(`${label[0].toUpperCase()}${label.slice(1)} account created. They can sign in now.`);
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
      {success && <p className="success-banner">{success}</p>}
      <form className="employee-form" onSubmit={submit}>
        <label>Full name<input required maxLength="100" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })}/></label>
        <label>Email address<input type="text" required value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })}/></label>
        <label>Password<input type="password" required value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })}/></label>
        <label>Department<input value={form.department} onChange={(event) => setForm({ ...form, department: event.target.value })}/></label>
        <label>Designation<input value={form.designation} onChange={(event) => setForm({ ...form, designation: event.target.value })}/></label>
        <div className="employee-create-actions">
          <span>The account receives the {label} role and can log in with this email and password.</span>
          <button disabled={busy}>{busy ? "Creating…" : `Create ${label}`}</button>
        </div>
      </form>
    </section>
  );
}
