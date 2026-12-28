import { useEffect, useState } from "react";
import { createEmployee, getEmployees, updateEmployee } from "../api/client";
import ErrorState from "../components/ErrorState";
import LoadingState from "../components/LoadingState";

const emptyForm = { name: "", email: "", password: "", department: "", designation: "" };

export default function EmployeesPage() {
  const [employees, setEmployees] = useState([]);
  const [form, setForm] = useState(emptyForm);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function load() {
    setLoading(true); setError("");
    try { setEmployees(await getEmployees()); } catch (requestError) { setError(requestError.message); }
    finally { setLoading(false); }
  }
  useEffect(() => { load(); }, []);

  async function submit(event) {
    event.preventDefault(); setBusyId("new"); setError(""); setSuccess("");
    try { await createEmployee({ ...form, department: form.department || null, designation: form.designation || null }); setForm(emptyForm); setShowForm(false); setSuccess("Employee account created."); await load(); }
    catch (requestError) { setError(requestError.message); }
    finally { setBusyId(null); }
  }

  async function update(employee, values) {
    setBusyId(employee.id); setError(""); setSuccess("");
    try { await updateEmployee(employee.id, values); setSuccess(`${employee.name}’s account was updated.`); await load(); }
    catch (requestError) { setError(requestError.message); }
    finally { setBusyId(null); }
  }

  const visible = employees.filter((employee) => `${employee.name} ${employee.email} ${employee.department || ""} ${employee.designation || ""}`.toLowerCase().includes(search.toLowerCase()));
  return <main><header className="page-header"><div><p className="eyebrow">PEOPLE</p><h1>Employees</h1><p>Manage workspace accounts and access.</p></div><button className="primary-button" onClick={() => setShowForm((value) => !value)}>{showForm ? "Close form" : "＋ Add employee"}</button></header>{error && <ErrorState message={error} onRetry={load}/ >}{success && <p className="success-banner">{success}</p>}{showForm && <section className="form-panel employee-create"><h2>Create employee account</h2><form className="employee-form" onSubmit={submit}><label>Full name<input required maxLength="100" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })}/></label><label>Email address<input type="text" required value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })}/></label><label>Password<input type="password" required value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })}/></label><label>Department<input value={form.department} onChange={(event) => setForm({ ...form, department: event.target.value })}/></label><label>Designation<input value={form.designation} onChange={(event) => setForm({ ...form, designation: event.target.value })}/></label><div className="employee-create-actions"><span>New accounts receive the Employee role.</span><button disabled={busyId === "new"}>{busyId === "new" ? "Creating…" : "Create account"}</button></div></form></section>}<div className="project-toolbar"><label className="search-box"><span>⌕</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search employees…"/></label><span className="result-count">{visible.length} people</span></div>{loading ? <LoadingState label="Loading employees…"/> : <section className="employee-table-wrap"><table className="employee-table"><thead><tr><th>Employee</th><th>Department</th><th>Role</th><th>Account</th><th>Actions</th></tr></thead><tbody>{visible.map((employee) => <tr key={employee.id}><td><div className="employee-identity"><span className="workload-avatar">{employee.name.split(/\s+/).map((part) => part[0]).join("").slice(0,2)}</span><div><strong>{employee.name}</strong><small>{employee.email}</small></div></div></td><td>{employee.department || "—"}<small className="table-subtext">{employee.designation || ""}</small></td><td><select aria-label={`Role for ${employee.name}`} value={employee.role} disabled={busyId === employee.id} onChange={(event) => update(employee, { role: event.target.value })}><option value="employee">Employee</option><option value="admin">Admin</option></select></td><td><span className={`account-state ${employee.is_active ? "account-active" : "account-inactive"}`}>{employee.is_active ? "Active" : "Deactivated"}</span></td><td><button className="button-quiet" disabled={busyId === employee.id} onClick={() => update(employee, { is_active: !employee.is_active })}>{employee.is_active ? "Deactivate" : "Reactivate"}</button></td></tr>)}</tbody></table>{visible.length === 0 && <p className="state-message">No employees match this search.</p>}</section>}</main>;
}
