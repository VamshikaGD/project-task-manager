// "6 of 10 tasks done", with a bar.
export default function ProgressBar({ completed, total }) {
  const percent = total ? Math.round((completed / total) * 100) : 0;
  return (
    <>
      <span className="bar-text">{total ? `${completed} of ${total} tasks done` : "No tasks yet"}</span>
      <span className="bar-track"><span className="bar-good" style={{ width: `${percent}%` }} /></span>
    </>
  );
}
