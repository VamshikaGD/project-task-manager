export const API_URL = import.meta.env.VITE_API_URL || `http://localhost:8000`;

// A 401 from these means wrong details or no session, so refreshing cannot help.
const NO_REFRESH_PATHS = ["/auth/login", "/auth/switch-user", "/auth/logout"];

let refreshRequest = null;

// Each refresh replaces the refresh token, so requests that fail at the same
// time must share one refresh instead of each sending the old token.
function refreshSession() {
  if (!refreshRequest) {
    refreshRequest = fetch(`${API_URL}/auth/refresh`, { method: "POST", credentials: "include" })
      .finally(() => { refreshRequest = null; });
  }
  return refreshRequest;
}

// Sends a request, refreshes an expired session once, and turns failures into errors.
async function send(path, options = {}) {
  const headers = { ...options.headers };
  if (typeof options.body === "string") headers["Content-Type"] = "application/json";
  const run = () => fetch(`${API_URL}${path}`, { ...options, credentials: "include", headers });
  let response = await run();
  if (response.status === 401 && !NO_REFRESH_PATHS.includes(path)) {
    await refreshSession();
    // Try again even if the refresh failed: another tab may have just refreshed.
    response = await run();
    if (response.status === 401) window.dispatchEvent(new Event("taskflow:session-expired"));
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      // Validation errors arrive as a list, other errors as plain text.
      message = Array.isArray(body.detail)
        ? body.detail.map((item) => item.msg.replace("Value error, ", "")).join(". ")
        : body.detail || message;
    } catch {
      // Keep the status-based message when the response is not JSON.
    }
    throw new Error(message);
  }

  return response;
}

async function request(path, options) {
  const response = await send(path, options);
  if (response.status === 204) {
    return null;
  }
  return response.json();
}

export function login(data) {
  return request("/auth/login", { method: "POST", body: JSON.stringify(data) });
}

export function switchUser(data) {
  return request("/auth/switch-user", { method: "POST", body: JSON.stringify(data) });
}

export function logout() {
  return request("/auth/logout", { method: "POST" });
}

export function getMe() {
  return request("/auth/me");
}

export function updateProfile(data) {
  return request("/auth/me", { method: "PATCH", body: JSON.stringify(data) });
}

export function changePassword(data) {
  return request("/auth/change-password", { method: "POST", body: JSON.stringify(data) });
}

export function updateEmployee(id, data) {
  return request(`/employees/${id}`, { method: "PATCH", body: JSON.stringify(data) });
}

export function createEmployee(data) {
  return request("/employees", { method: "POST", body: JSON.stringify(data) });
}

export function getProjects(archived = false) {
  return request(`/projects${archived ? "?archived=true" : ""}`);
}

export function getProject(projectId) {
  return request(`/projects/${projectId}`);
}

export function createProject(data) {
  return request("/projects", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function updateProject(projectId, data) {
  return request(`/projects/${projectId}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function archiveProject(projectId) {
  return request(`/projects/${projectId}/archive`, { method: "POST" });
}

export function restoreProject(projectId) {
  return request(`/projects/${projectId}/restore`, { method: "POST" });
}

export function deleteProject(projectId) {
  return request(`/projects/${projectId}`, {
    method: "DELETE",
  });
}

export function getEmployees() {
  return request("/employees");
}

export function getProjectTasks(projectId, filters = {}) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== "" && value !== null && value !== undefined) {
      params.set(key, value);
    }
  });
  const query = params.toString();
  return request(`/projects/${projectId}/tasks${query ? `?${query}` : ""}`);
}

export function createTask(projectId, data) {
  return request(`/projects/${projectId}/tasks`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function updateTask(taskId, data) {
  return request(`/tasks/${taskId}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function moveTask(taskId, data) {
  return request(`/tasks/${taskId}/move`, { method: "POST", body: JSON.stringify(data) });
}

export function deleteTask(taskId) {
  return request(`/tasks/${taskId}`, { method: "DELETE" });
}

// today is the local date, so "overdue" matches the labels on tasks.
export function getDashboard(today) {
  return request(`/dashboard?today=${today}`);
}

// Only the id and name of each project member.
export function getProjectMembers(projectId) {
  return request(`/projects/${projectId}/members`);
}

export function getProjectIssues(projectId) {
  return request(`/projects/${projectId}/issues`);
}

export function createIssue(projectId, data) {
  return request(`/projects/${projectId}/issues`, { method: "POST", body: JSON.stringify(data) });
}

export function getIssue(issueId) {
  return request(`/issues/${issueId}`);
}

export function updateIssue(issueId, data) {
  return request(`/issues/${issueId}`, { method: "PATCH", body: JSON.stringify(data) });
}

export function reopenIssue(issueId) {
  return request(`/issues/${issueId}/reopen`, { method: "POST" });
}

export function addIssueComment(issueId, body) {
  return request(`/issues/${issueId}/comments`, { method: "POST", body: JSON.stringify({ body }) });
}

// owner is "projects/5" or "tasks/7".
export function getFiles(owner) {
  return request(`/${owner}/attachments`);
}

// The request body is the file itself.
export function uploadFile(owner, file) {
  return request(`/${owner}/attachments?name=${encodeURIComponent(file.name)}`, { method: "POST", body: file });
}

export async function downloadFile(fileId) {
  const response = await send(`/attachments/${fileId}/download`);
  return response.blob();
}

export function deleteFile(fileId) {
  return request(`/attachments/${fileId}`, { method: "DELETE" });
}

// Without beforeId this is the newest page. With it, the page before that one.
export function getNotifications(beforeId) {
  return request(`/notifications${beforeId ? `?before_id=${beforeId}` : ""}`);
}

export function getUnreadCount() {
  return request("/notifications/unread-count");
}

export function markNotificationRead(notificationId) {
  return request(`/notifications/${notificationId}/read`, { method: "POST" });
}

export function markAllNotificationsRead() {
  return request("/notifications/read-all", { method: "POST" });
}

export function sendAnnouncement(data) {
  return request("/notifications/announcements", { method: "POST", body: JSON.stringify(data) });
}

export function getTaskActivity(taskId) {
  return request(`/tasks/${taskId}/activity`);
}

export function getCalendarTasks(fromDate, toDate) {
  const params = new URLSearchParams({ from: fromDate, to: toDate });
  return request(`/tasks/calendar?${params}`);
}
