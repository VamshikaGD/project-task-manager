const DAY = 24 * 60 * 60 * 1000;
const DUE_SOON_DAYS = 3;

// Shows the due date, plus "Overdue" or "Due soon" while the task is not completed.
export default function DeadlineLabel({ task }) {
  if (!task.due_date) return null;
  const due = new Date(`${task.due_date}T00:00:00`);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const daysLeft = Math.round((due - today) / DAY);
  const isOpen = task.status !== "Completed";

  return (
    <span className="deadline">
      <span className="due-date">◷ Due {due.toLocaleDateString(undefined, { month: "short", day: "numeric" })}</span>
      {isOpen && daysLeft < 0 && <span className="deadline-badge overdue">Overdue</span>}
      {isOpen && daysLeft >= 0 && daysLeft <= DUE_SOON_DAYS && <span className="deadline-badge due-soon">Due soon</span>}
    </span>
  );
}
