
const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

async function request(endpoint, options = {}) {
  const cleanEndpoint = `/${endpoint.replace(/^\/+/, "")}`;

const response = await fetch(`${API_BASE_URL}${cleanEndpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      data.detail || data.message || `Request failed: ${response.status}`
    );
  }

  return data;
}

export const api = {
  health: () => request("/health"),

  sendAgentMessage: (message, conversationId = null) =>
    request("/agent/request", {
      method: "POST",
      body: JSON.stringify({
        message,
        conversation_id: conversationId,
        agent_id: "ascsentinel-agent",
      }),
    }),

  getApproval: (requestId) =>
  request(`/approvals/${requestId}`),

reviewApproval: (requestId, decision, reviewer, note = "") =>
  request(`/approvals/${requestId}/review`, {
    method: "POST",
    body: JSON.stringify({
      decision,
      reviewer,
      note,
    }),
  }),

executeApproval: (requestId) =>
  request(`/approvals/${requestId}/execute`, {
    method: "POST",
  }),

  getApprovals: (status = "") =>
    request(`/approvals${status ? `?status=${encodeURIComponent(status)}` : ""}`),

  getTools: () => request("/tools"),

  verifyAudit: () => request("/audit/verify"),

  archiveApprovals: (requestIds = [], archiveAllPending = false) =>
  request("/approvals/archive", {
    method: "POST",
    body: JSON.stringify({
      request_ids: requestIds,
      archive_all_pending: archiveAllPending,
      reviewer: "Admin Reviewer",
    }),
  }),

  getAuditEvents: (limit = 8) =>
  request(`/audit/events?limit=${limit}`),
  evaluateAction: (toolName, argumentsData, context) =>
  request("/security/evaluate", {
    method: "POST",
    body: JSON.stringify({
      tool_name: toolName,
      arguments: argumentsData,
      agent_id: "ascsentinel-agent",
      context,
    }),
  }),
};
