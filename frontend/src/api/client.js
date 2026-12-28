const API_URL = "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      message = body.detail || message;
    } catch {
      // Keep the status-based message when the response is not JSON.
    }
    throw new Error(message);
  }

  if (response.status === 204) {
    return null;
  }
  return response.json();
}

export function getProjects() {
  return request("/projects");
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

export function deleteTask(taskId) {
  return request(`/tasks/${taskId}`, { method: "DELETE" });
}

export function getDashboard() {
  return request("/dashboard");
}

export function getTaskActivity(taskId) {
  return request(`/tasks/${taskId}/activity`);
}

export function getCalendarTasks(fromDate, toDate) {
  const params = new URLSearchParams({ from: fromDate, to: toDate });
  return request(`/tasks/calendar?${params}`);
}
