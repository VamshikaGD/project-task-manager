export const REFRESH_MS = 30000;

const CHANGED_EVENT = "taskflow:notifications-changed";

// The notifications page calls this so the bell updates its count at once.
export function announceNotificationsChanged() {
  window.dispatchEvent(new Event(CHANGED_EVENT));
}

export function onNotificationsChanged(callback) {
  window.addEventListener(CHANGED_EVENT, callback);
  return () => window.removeEventListener(CHANGED_EVENT, callback);
}
