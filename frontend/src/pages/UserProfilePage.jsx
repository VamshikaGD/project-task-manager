import { useState } from "react";

import { updateProfile } from "../api/client";
import ChangePasswordForm from "../components/ChangePasswordForm";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function UserProfilePage() {
  const { user, setUser } = useAuth();
  const showToast = useToast();
  const [name, setName] = useState(user.name);
  const [department, setDepartment] = useState(user.department || "");
  const [designation, setDesignation] = useState(user.designation || "");
  const [busy, setBusy] = useState(false);
  const initials = user.name
    .split(/\s+/)
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  async function saveProfile(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const updated = await updateProfile({
        name,
        department: department || null,
        designation,
      });
      setUser(updated);
      showToast("Profile updated");
    } catch (requestError) {
      showToast(requestError.message, "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <header className="page-header">
        <div>
          <p className="eyebrow">ACCOUNT</p>
          <h1>My profile</h1>
          <p>Manage the information attached to your account.</p>
        </div>
      </header>
      <div className="profile-layout">
        <section className="profile-card">
          <div className="profile-initials">{initials}</div>
          <h2>{user.name}</h2>
          <p>{user.designation}</p>
          <dl>
            <div><dt>Email</dt><dd>{user.email}</dd></div>
            <div><dt>Department</dt><dd>{user.department || "Not set"}</dd></div>
            <div><dt>Role</dt><dd><span className={`role-pill role-${user.role}`}>{user.role === "admin" ? "Administrator" : "Employee"}</span></dd></div>
          </dl>
        </section>
        <section className="profile-edit-card">
          <form className="profile-form" onSubmit={saveProfile}>
            <div>
              <h2>Personal details</h2>
              <p>Update details shown to your team.</p>
            </div>
            <label>
              Full name
              <input
                value={name}
                onChange={(event) => setName(event.target.value)}
                required
                maxLength="100"
              />
            </label>
            <div className="profile-form-row">
              <label>
                Designation
                <input
                  value={designation}
                  onChange={(event) => setDesignation(event.target.value)}
                  required
                  maxLength="100"
                />
              </label>
              <label>
                Department (optional)
                <input
                  value={department}
                  onChange={(event) => setDepartment(event.target.value)}
                  maxLength="100"
                />
              </label>
            </div>
            <button disabled={busy}>Save profile</button>
          </form>
          <ChangePasswordForm />
        </section>
      </div>
    </main>
  );
}
