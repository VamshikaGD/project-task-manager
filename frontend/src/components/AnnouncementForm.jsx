import { useEffect, useState } from "react";

import { getEmployees, sendAnnouncement } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const MAX_LENGTH = 300;

export default function AnnouncementForm({ onSent }) {
  const { user } = useAuth();
  const showToast = useToast();
  const [message, setMessage] = useState("");
  const [everyone, setEveryone] = useState(true);
  const [people, setPeople] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    getEmployees()
      .then((employees) => setPeople(employees.filter((person) => person.is_active && person.id !== user.id)))
      .catch((requestError) => setError(requestError.message));
  }, []);

  const visible = people.filter((person) => `${person.name} ${person.designation || ""}`.toLowerCase().includes(search.trim().toLowerCase()));

  function togglePerson(id) {
    setSelectedIds((current) => (current.includes(id) ? current.filter((item) => item !== id) : [...current, id]));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!message.trim()) {
      setError("Message cannot be blank.");
      return;
    }
    if (!everyone && selectedIds.length === 0) {
      setError("Select at least one person.");
      return;
    }

    setSaving(true);
    setError("");
    try {
      const { sent } = await sendAnnouncement({ message: message.trim(), everyone, user_ids: everyone ? [] : selectedIds });
      showToast(`Sent to ${sent} ${sent === 1 ? "person" : "people"}`);
      onSent();
    } catch (requestError) {
      setError(requestError.message);
      setSaving(false);
    }
  }

  return (
    <form className="task-form" onSubmit={handleSubmit}>
      <label>
        Message
        <textarea value={message} onChange={(event) => setMessage(event.target.value)} maxLength={MAX_LENGTH} rows="3" disabled={saving} />
      </label>
      <p className="file-details">{message.length} of {MAX_LENGTH} characters</p>
      <label>
        Send to
        <select value={everyone ? "everyone" : "people"} onChange={(event) => setEveryone(event.target.value === "everyone")} disabled={saving}>
          <option value="everyone">Everyone</option>
          <option value="people">Specific people</option>
        </select>
      </label>
      {!everyone && (
        <>
          <label>
            Search people
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name or designation" disabled={saving} />
          </label>
          <div className="people-list">
            {visible.map((person) => (
              <label key={person.id}>
                <input type="checkbox" checked={selectedIds.includes(person.id)} onChange={() => togglePerson(person.id)} disabled={saving} />
                {person.designation ? `${person.name} (${person.designation})` : person.name}
              </label>
            ))}
            {visible.length === 0 && <p className="file-details">No people found.</p>}
          </div>
          <p className="file-details">{selectedIds.length} selected</p>
        </>
      )}
      {error && <p className="form-error" role="alert">{error}</p>}
      <button type="submit" disabled={saving}>{saving ? "Sending..." : "Send"}</button>
    </form>
  );
}
