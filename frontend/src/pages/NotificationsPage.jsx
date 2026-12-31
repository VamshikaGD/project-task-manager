import { useEffect, useState } from "react";

import { getNotifications, markAllNotificationsRead, markNotificationRead } from "../api/client";
import AnnouncementForm from "../components/AnnouncementForm";
import ErrorState from "../components/ErrorState";
import LoadingState from "../components/LoadingState";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { REFRESH_MS, announceNotificationsChanged } from "../notifications";

const PAGE_SIZE = 50;

export default function NotificationsPage() {
  const { user } = useAuth();
  const showToast = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [hasOlder, setHasOlder] = useState(false);
  const [showForm, setShowForm] = useState(false);

  async function loadFirstPage() {
    setLoading(true);
    setError("");
    try {
      const newest = await getNotifications();
      setItems(newest);
      setHasOlder(newest.length === PAGE_SIZE);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  // Put new notifications on top and keep the older pages already shown.
  async function refresh() {
    try {
      const newest = await getNotifications();
      const newestIds = newest.map((item) => item.id);
      setItems((current) => [...newest, ...current.filter((item) => !newestIds.includes(item.id))]);
    } catch {
      // The next refresh tries again.
    }
  }

  useEffect(() => {
    loadFirstPage();
    const timer = setInterval(refresh, REFRESH_MS);
    return () => clearInterval(timer);
  }, []);

  async function loadOlder() {
    try {
      const older = await getNotifications(items[items.length - 1].id);
      setItems((current) => [...current, ...older]);
      setHasOlder(older.length === PAGE_SIZE);
    } catch (requestError) {
      showToast(requestError.message, "error");
    }
  }

  async function markRead(item) {
    if (item.read_at) return;
    try {
      const updated = await markNotificationRead(item.id);
      setItems((current) => current.map((row) => (row.id === item.id ? updated : row)));
      announceNotificationsChanged();
    } catch (requestError) {
      showToast(requestError.message, "error");
    }
  }

  async function open(item) {
    await markRead(item);
    window.location.hash = item.link;
  }

  async function markAllRead() {
    try {
      await markAllNotificationsRead();
      const now = new Date().toISOString();
      setItems((current) => current.map((item) => ({ ...item, read_at: item.read_at || now })));
      await refresh();
      announceNotificationsChanged();
    } catch (requestError) {
      showToast(requestError.message, "error");
    }
  }

  return (
    <main>
      <header className="page-header">
        <div>
          <p className="eyebrow">Updates</p>
          <h1>Notifications</h1>
          <p>Open a notification to go to its project or issue.</p>
        </div>
        <div className="header-actions">
          <button type="button" className="button-quiet" onClick={markAllRead} disabled={items.length === 0}>
            Mark all as read
          </button>
          {user.role === "admin" && <button type="button" onClick={() => setShowForm(true)}>Send notification</button>}
        </div>
      </header>

      {showForm && user.role === "admin" && (
        <section className="form-panel">
          <h2>Send notification</h2>
          <AnnouncementForm onSent={() => setShowForm(false)} />
          <button type="button" className="secondary-button" onClick={() => setShowForm(false)}>Cancel</button>
        </section>
      )}

      {loading && <LoadingState label="Loading notifications..." />}
      {!loading && error && <ErrorState message={error} onRetry={loadFirstPage} />}
      {!loading && !error && items.length === 0 && <p className="state-message">You have no notifications yet.</p>}
      {!loading && !error && items.length > 0 && (
        <div className="notification-list">
          {items.map((item) => (
            <article key={item.id} className={`notification-item ${item.read_at ? "" : "is-unread"}`}>
              <button type="button" className="notification-open" onClick={() => open(item)}>
                <strong>{item.message}</strong>
                <time>{new Date(item.created_at).toLocaleString()}</time>
              </button>
              {!item.read_at && <button type="button" className="button-quiet" onClick={() => markRead(item)}>Mark as read</button>}
            </article>
          ))}
          {hasOlder && <button type="button" className="secondary-button" onClick={loadOlder}>Show older</button>}
        </div>
      )}
    </main>
  );
}
