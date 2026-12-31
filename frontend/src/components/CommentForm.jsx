import { useRef, useState } from "react";

// Typing "@" shows the people who can be mentioned. The API finds the "@Name" in the saved text.
export default function CommentForm({ members, onSubmit }) {
  const [body, setBody] = useState("");
  const [search, setSearch] = useState(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const textarea = useRef(null);

  const matches = search === null
    ? []
    : members.filter((member) => member.name.toLowerCase().startsWith(search.toLowerCase()));

  function handleChange(event) {
    const { value, selectionStart } = event.target;
    setBody(value);
    // The text between the last "@" and the cursor, if there is one.
    const typed = value.slice(0, selectionStart).match(/(?:^|\s)@([^@\n]*)$/);
    setSearch(typed ? typed[1] : null);
  }

  function pick(member) {
    const cursor = textarea.current.selectionStart;
    const start = body.slice(0, cursor).lastIndexOf("@");
    setBody(`${body.slice(0, start)}@${member.name} ${body.slice(cursor)}`);
    setSearch(null);
    textarea.current.focus();
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!body.trim()) {
      setError("Comment cannot be blank.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      await onSubmit(body.trim());
      setBody("");
      setSearch(null);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="task-form" onSubmit={handleSubmit}>
      <label>
        Add a comment
        <textarea ref={textarea} value={body} onChange={handleChange} disabled={saving} maxLength="2000" rows="3" placeholder={members.length > 0 ? "Type @ to mention someone" : ""} />
      </label>
      {matches.length > 0 && (
        <div className="mention-list" aria-label="People to mention">
          {matches.map((member) => <button type="button" key={member.id} onClick={() => pick(member)}>@{member.name}</button>)}
        </div>
      )}
      {error && <p className="form-error" role="alert">{error}</p>}
      <button type="submit" disabled={saving}>{saving ? "Saving..." : "Add comment"}</button>
    </form>
  );
}
