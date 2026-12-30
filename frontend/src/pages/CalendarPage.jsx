import { useEffect, useMemo, useState } from "react";

import { getCalendarTasks } from "../api/client";
import ErrorState from "../components/ErrorState";
import LoadingState from "../components/LoadingState";
import { statusClass, statusLabel } from "../taskStatus";

const iso = (date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
const monday = (date) => {
  const result = new Date(date.getFullYear(), date.getMonth(), date.getDate());
  result.setDate(result.getDate() - ((result.getDay() + 6) % 7));
  return result;
};

export default function CalendarPage({ onOpenProject }) {
  const [cursor, setCursor] = useState(() => new Date());
  const [view, setView] = useState("month");
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const range = useMemo(() => {
    if (view === "day") {
      const day = new Date(cursor.getFullYear(), cursor.getMonth(), cursor.getDate());
      return { start: day, count: 1 };
    }
    if (view === "week") return { start: monday(cursor), count: 7 };
    const first = monday(new Date(cursor.getFullYear(), cursor.getMonth(), 1));
    const last = new Date(cursor.getFullYear(), cursor.getMonth() + 1, 0);
    const end = monday(last);
    end.setDate(end.getDate() + 6);
    return { start: first, count: Math.round((end - first) / 86400000) + 1 };
  }, [cursor, view]);

  const days = useMemo(() => Array.from({ length: range.count }, (_, index) => {
    const date = new Date(range.start);
    date.setDate(date.getDate() + index);
    return date;
  }), [range]);
  const endDate = days[days.length - 1];

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    getCalendarTasks(iso(days[0]), iso(endDate))
      .then((data) => { if (active) setTasks(data); })
      .catch((requestError) => { if (active) setError(requestError.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [days, endDate]);

  function move(amount) {
    const next = new Date(cursor);
    if (view === "month") next.setMonth(next.getMonth() + amount, 1);
    else next.setDate(next.getDate() + amount * (view === "week" ? 7 : 1));
    setCursor(next);
  }

  const heading = view === "month"
    ? cursor.toLocaleDateString(undefined, { month: "long", year: "numeric" })
    : view === "week"
      ? `${days[0].toLocaleDateString(undefined, { month: "short", day: "numeric" })} – ${endDate.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })}`
      : cursor.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric", year: "numeric" });

  return <main>
    <header className="page-header"><div><p className="eyebrow">Planning</p><h1>Deadline calendar</h1><p>See what’s due and when your team needs to deliver.</p></div><div className="section-tools"><div className="view-switch">{["day", "week", "month"].map((item) => <button type="button" key={item} className={view === item ? "selected" : ""} onClick={() => setView(item)}>{item[0].toUpperCase() + item.slice(1)}</button>)}</div><button className="button-quiet" type="button" onClick={() => setCursor(new Date())}>Today</button></div></header>
    <section className="calendar-panel"><header className="calendar-heading"><button className="calendar-arrow" type="button" onClick={() => move(-1)} aria-label="Previous period">‹</button><h2>{heading}</h2><button className="calendar-arrow" type="button" onClick={() => move(1)} aria-label="Next period">›</button></header>
      {loading && <LoadingState label="Loading deadlines…" />}{!loading && error && <ErrorState message={error} onRetry={() => setCursor(new Date(cursor))} />}
      {!loading && !error && <><div className={`calendar-grid ${view === "day" ? "calendar-day" : ""}`}>{view !== "day" && ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((day) => <div key={day} className="calendar-weekday">{day}</div>)}{days.map((day) => {
        const dayTasks = tasks.filter((task) => task.due_date === iso(day));
        const outsideMonth = view === "month" && day.getMonth() !== cursor.getMonth();
        return <section key={iso(day)} className={`calendar-cell ${outsideMonth ? "outside-month" : ""} ${iso(day) === iso(new Date()) ? "is-today" : ""}`}><header><span className="calendar-date">{view === "day" ? day.toLocaleDateString(undefined, { weekday: "short", day: "numeric" }) : day.getDate()}</span>{dayTasks.length > 0 && <span className="calendar-count">{dayTasks.length}</span>}</header>{dayTasks.map((task) => <button type="button" key={task.id} className={`calendar-task task-${statusClass(task.status)}`} onClick={() => onOpenProject(task.project_id)} title={`${task.title} · ${statusLabel(task.status)}`}><span>{task.title}</span></button>)}{dayTasks.length === 0 && view === "day" && <span className="calendar-empty">Nothing due today</span>}</section>;
      })}</div><div className="calendar-legend"><span><i className="legend-todo"/>To Do</span><span><i className="legend-progress"/>In progress</span><span><i className="legend-review"/>Review</span><span><i className="legend-completed"/>Completed</span><span className="calendar-total">{tasks.length} deadlines in view</span></div></>}
    </section>
  </main>;
}
