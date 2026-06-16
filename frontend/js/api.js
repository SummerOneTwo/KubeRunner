const API_BASE = "";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `HTTP ${response.status}`);
  }
  if (response.status === 204) return null;
  return response.json();
}

export async function createTask(payload) {
  return request("/api/tasks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function listTasks(page = 1, size = 20) {
  return request(`/api/tasks?page=${page}&size=${size}`);
}

export async function getTask(taskId) {
  return request(`/api/tasks/${taskId}`);
}

export async function deleteTask(taskId) {
  return request(`/api/tasks/${taskId}`, { method: "DELETE" });
}
