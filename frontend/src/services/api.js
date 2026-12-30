const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "/api/v1"
).replace(/\/$/, "");

const TOKEN_KEY = "traceforge_access_token";


// TOKEN MANAGEMENT

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}


// CENTRAL API REQUEST

export async function apiRequest(endpoint, options = {}) {
  const token = getToken();

  const headers = {
    ...options.headers,
  };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  if (options.body instanceof URLSearchParams) {
    headers["Content-Type"] = "application/x-www-form-urlencoded";
  } else if (options.body instanceof FormData) {
    delete headers["Content-Type"];
  } else if (options.body) {
    headers["Content-Type"] = "application/json";
  }

  const response = await fetch(
    `${API_BASE_URL}${endpoint}`,
    {
      ...options,
      headers,
    }
  );

  if (response.status === 401) {
    clearToken();
    window.dispatchEvent(new Event("traceforge:unauthorized"));
  }

  if (response.status === 204) {
    return null;
  }

  const text = await response.text();

  let data;

  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }

  if (!response.ok) {
    const message =
      data?.error?.message ||
      data?.detail ||
      data?.message ||
      "Something went wrong";

    throw new Error(
      typeof message === "string"
        ? message
        : JSON.stringify(message)
    );
  }

  return data;
}


// AUTHENTICATION

export async function registerUser(userData) {
  return apiRequest("/auth/register", {
    method: "POST",
    body: JSON.stringify(userData),
  });
}


export async function loginUser(email, password) {
  const formData = new URLSearchParams();

  formData.append("username", email);
  formData.append("password", password);

  const response = await apiRequest("/auth/login", {
    method: "POST",
    body: formData,
  });

  if (response?.access_token) {
    setToken(response.access_token);
  }

  return response;
}


// FORGOT PASSWORD

export async function requestPasswordReset(email) {
  return apiRequest("/auth/forgot-password", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}


// RESET PASSWORD

export async function resetPassword(token, newPassword) {
  return apiRequest("/auth/reset-password", {
    method: "POST",
    body: JSON.stringify({
      token,
      new_password: newPassword,
    }),
  });
}


export async function getCurrentUser() {
  if (!getToken()) {
    return null;
  }

  return apiRequest("/auth/me");
}


export function logoutUser() {
  clearToken();
}


// MONITOR MANAGEMENT

export async function getMonitors() {
  return apiRequest("/monitors/");
}


export async function getMonitor(monitorId) {
  return apiRequest(
    `/monitors/${encodeURIComponent(monitorId)}`
  );
}


export async function createMonitor(monitorData) {
  return apiRequest("/monitors/", {
    method: "POST",
    body: JSON.stringify(monitorData),
  });
}


export async function updateMonitor(monitorId, monitorData) {
  return apiRequest(
    `/monitors/${encodeURIComponent(monitorId)}`,
    {
      method: "PATCH",
      body: JSON.stringify(monitorData),
    }
  );
}


export async function deleteMonitor(monitorId) {
  return apiRequest(
    `/monitors/${encodeURIComponent(monitorId)}`,
    {
      method: "DELETE",
    }
  );
}


// MANUAL MONITORING

export async function checkMonitor(monitorId) {
  return apiRequest(
    `/monitors/${encodeURIComponent(monitorId)}/check`,
    {
      method: "POST",
    }
  );
}


// MONITORING HISTORY

export async function getMonitorHistory(
  monitorId,
  limit = 20
) {
  return apiRequest(
    `/monitors/${encodeURIComponent(monitorId)}/history?limit=${limit}`
  );
}


// MONITOR ANALYTICS

export async function getMonitorAnalytics(monitorId) {
  return apiRequest(
    `/monitors/${encodeURIComponent(monitorId)}/analytics`
  );
}


// INCIDENT MANAGEMENT

export async function getIncidents(filters = {}) {
  const params = new URLSearchParams();

  if (filters.status) {
    params.append("status", filters.status);
  }

  if (filters.monitor_id) {
    params.append("monitor_id", filters.monitor_id);
  }

  const query = params.toString();

  return apiRequest(
    `/incidents/${query ? `?${query}` : ""}`
  );
}


export async function getIncident(incidentId) {
  return apiRequest(
    `/incidents/${encodeURIComponent(incidentId)}`
  );
}


export async function getIncidentStatistics() {
  return apiRequest("/incidents/stats");
}


export async function acknowledgeIncident(incidentId) {
  return apiRequest(
    `/incidents/${encodeURIComponent(incidentId)}/acknowledge`,
    { method: "POST" }
  );
}


export async function resolveIncident(incidentId) {
  return apiRequest(
    `/incidents/${encodeURIComponent(incidentId)}/resolve`,
    { method: "POST" }
  );
}


// NOTIFICATION AND ALERT RULE MANAGEMENT

export async function getNotifications(status = null, limit = 50) {
  const params = new URLSearchParams({
    limit: String(limit),
  });

  if (status) {
    params.append("status", status);
  }

  return apiRequest(`/notifications/?${params.toString()}`);
}


export async function getAlertRules() {
  return apiRequest("/alerts/rules");
}


export async function getAvailability(periodDays = 30) {
  return apiRequest(
    `/availability/?period_days=${encodeURIComponent(periodDays)}`
  );
}


export async function getAlertEvents(limit = 100) {
  return apiRequest(
    `/alerts/events?limit=${encodeURIComponent(limit)}`
  );
}


export async function acknowledgeAlert(eventId) {
  return apiRequest(
    `/alerts/events/${encodeURIComponent(eventId)}/acknowledge`,
    { method: "POST" }
  );
}


export async function resolveAlert(eventId) {
  return apiRequest(
    `/alerts/events/${encodeURIComponent(eventId)}/resolve`,
    { method: "POST" }
  );
}


export async function createAlertRule(rule) {
  return apiRequest("/alerts/rules", {
    method: "POST",
    body: JSON.stringify(rule),
  });
}


export async function updateAlertRule(ruleId, rule) {
  return apiRequest(
    `/alerts/rules/${encodeURIComponent(ruleId)}`,
    {
      method: "PATCH",
      body: JSON.stringify(rule),
    }
  );
}


export async function deleteAlertRule(ruleId) {
  return apiRequest(
    `/alerts/rules/${encodeURIComponent(ruleId)}`,
    { method: "DELETE" }
  );
}


// RELIABILITY METRICS

export async function getReliabilityMetrics(periodDays = 30) {
  return apiRequest(
    `/incidents/reliability?period_days=${encodeURIComponent(periodDays)}`
  );
}


export async function getSystemHealth() {
  return apiRequest("/system/health");
}


export async function getAdminStats() {
  return apiRequest("/admin/stats");
}


export async function getAdminUsers(
  search = "",
  limit = 50,
  offset = 0
) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });

  if (search.trim()) {
    params.set("search", search.trim());
  }

  return apiRequest(`/admin/users?${params.toString()}`);
}


export async function updateUserStatus(userId, isActive) {
  return apiRequest(
    `/admin/users/${encodeURIComponent(userId)}/status`,
    {
      method: "PATCH",
      body: JSON.stringify({ is_active: isActive }),
    }
  );
}


export async function updateUserRole(userId, role) {
  return apiRequest(
    `/admin/users/${encodeURIComponent(userId)}/role`,
    {
      method: "PATCH",
      body: JSON.stringify({ role }),
    }
  );
}


export async function getAuditLogs(limit = 100, offset = 0) {
  return apiRequest(
    `/admin/audit-logs?limit=${encodeURIComponent(limit)}&offset=${encodeURIComponent(offset)}`
  );
}


// TEAM MANAGEMENT

export async function getTeams() {
  return apiRequest("/teams/");
}


export async function createTeam(name) {
  return apiRequest("/teams/", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}


export async function updateTeam(teamId, name) {
  return apiRequest(
    `/teams/${encodeURIComponent(teamId)}`,
    {
      method: "PATCH",
      body: JSON.stringify({ name }),
    }
  );
}


export async function deleteTeam(teamId) {
  return apiRequest(
    `/teams/${encodeURIComponent(teamId)}`,
    { method: "DELETE" }
  );
}


export async function getTeamMembers(teamId) {
  return apiRequest(
    `/teams/${encodeURIComponent(teamId)}/members`
  );
}


export async function addTeamMember(
  teamId,
  email,
  role = "member"
) {
  return apiRequest(
    `/teams/${encodeURIComponent(teamId)}/members`,
    {
      method: "POST",
      body: JSON.stringify({ email, role }),
    }
  );
}


export async function removeTeamMember(teamId, userId) {
  return apiRequest(
    `/teams/${encodeURIComponent(teamId)}/members/${encodeURIComponent(userId)}`,
    { method: "DELETE" }
  );
}


export async function updateTeamMemberRole(
  teamId,
  userId,
  role
) {
  return apiRequest(
    `/teams/${encodeURIComponent(teamId)}/members/${encodeURIComponent(userId)}`,
    {
      method: "PATCH",
      body: JSON.stringify({ role }),
    }
  );
}


// HEALTH REPORTS

export async function getHealthReport(periodDays = 30) {
  return apiRequest(
    `/reports/health?period_days=${encodeURIComponent(periodDays)}`
  );
}


export async function downloadHealthReportCsv(periodDays = 30) {
  const token = getToken();

  const response = await fetch(
    `${API_BASE_URL}/reports/health.csv?period_days=${encodeURIComponent(periodDays)}`,
    {
      headers: token
        ? { Authorization: `Bearer ${token}` }
        : {},
    }
  );

  if (response.status === 401) {
    clearToken();
    window.dispatchEvent(
      new Event("traceforge:unauthorized")
    );
  }

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));

    throw new Error(
      data?.detail ||
      "Unable to download the health report."
    );
  }

  return response.blob();
}