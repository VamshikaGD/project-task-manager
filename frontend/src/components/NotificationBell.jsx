import { useEffect, useState } from "react";

import { getUnreadCount } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { REFRESH_MS, onNotificationsChanged } from "../notifications";

export default function NotificationBell() {
  const { user } = useAuth();
  const [unread, setUnread] = useState(0);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const result = await getUnreadCount();
        if (active) setUnread(result.unread);
      } catch {
        // Keep the old count. The next refresh tries again.
      }
    }
    load();
    const timer = setInterval(load, REFRESH_MS);
    const stopListening = onNotificationsChanged(load);
    return () => {
      active = false;
      clearInterval(timer);
      stopListening();
    };
  }, [user.id]);

  return (
    <a href="#/notifications" className="notification-bell" aria-label={`Notifications, ${unread} unread`} title="Notifications">
      <svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M6 9a6 6 0 0 1 12 0c0 6 2 7 2 8H4c0-1 2-2 2-8" />
        <path d="M10 21h4" />
      </svg>
      {unread > 0 && <span className="notification-count">{unread > 99 ? "99+" : unread}</span>}
    </a>
  );
}
