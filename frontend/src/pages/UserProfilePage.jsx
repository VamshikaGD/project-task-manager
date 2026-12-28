import { useState } from "react";

import { API_URL, updateProfile, uploadProfilePicture } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function UserProfilePage() {
  const { user, setUser } = useAuth();
  const [name, setName] = useState(user.name);
  const [department, setDepartment] = useState(user.department || "");
  const [designation, setDesignation] = useState(user.designation || "");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const initials = user.name
    .split(/\s+/)
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  async function saveProfile(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const updated = await updateProfile({
        name,
        department: department || null,
        designation: designation || null,
      });
      setUser(updated);
      setNotice("Profile updated.");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function upload(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const updated = await uploadProfilePicture(file);
      setUser(updated);
      setNotice("Profile picture updated.");
    } catch (requestError) {
      setError(requestError.message);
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
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      {notice && <p className="success-banner">{notice}</p>}
      <div className="profile-layout">
        <section className="profile-card">
          <div className="profile-picture-large">
            {user.profile_picture ? (
              <img src={`${API_URL}${user.profile_picture}`} alt="Profile" />
            ) : (
              initials
            )}
          </div>
          <label className="upload-picture">
            Upload picture
            <input
              type="file"
              accept="image/png,image/jpeg,image/webp"
              onChange={upload}
              disabled={busy}
            />
          </label>
          <h2>{user.name}</h2>
          <p>{user.email}</p>
          <span className={`role-pill role-${user.role}`}>{user.role}</span>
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
            <label>
              Email address
              <input value={user.email} disabled />
            </label>
            <div className="profile-form-row">
              <label>
                Department
                <input
                  value={department}
                  onChange={(event) => setDepartment(event.target.value)}
                  maxLength="100"
                />
              </label>
              <label>
                Designation
                <input
                  value={designation}
                  onChange={(event) => setDesignation(event.target.value)}
                  maxLength="100"
                />
              </label>
            </div>
            <label>
              Role
              <input
                value={user.role === "admin" ? "Administrator" : "Employee"}
                disabled
              />
            </label>
            <button disabled={busy}>Save profile</button>
          </form>
        </section>
      </div>
    </main>
  );
}
