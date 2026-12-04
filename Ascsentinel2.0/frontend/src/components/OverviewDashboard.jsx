
import { useEffect, useState } from "react";
import {
  Activity,
  ShieldCheck,
  ShieldAlert,
  ClipboardCheck,
  Wrench,
  RefreshCw,
  Bot,
  LockKeyhole,
  FileCheck,
} from "lucide-react";
import { api } from "../services/api";

function getEventInfo(event) {
  let details = {};

  try {
    details = JSON.parse(event.details || "{}");
  } catch {
    details = {};
  }

  const tool = details.tool_name;
  const decision = details.decision;
  const execution = details.execution_status;

  let summary = "";

  if (tool) {
    summary = `Tool: ${tool.replaceAll("_", " ")}`;
  } else if (event.details) {
    summary = event.details;
  }

  if (decision) {
    summary += ` · Decision: ${decision}`;
  }

  if (execution) {
    summary += ` · Execution: ${execution}`;
  }

  return summary || "Security event recorded";
}

function getEventStatus(eventType) {
  if (
    eventType.includes("EXECUTED") &&
    !eventType.includes("FAILED")
  ) return "success";

  if (
    eventType.includes("BLOCKED") ||
    eventType.includes("INTEGRITY_VERIFICATION_FAILED")
  ) return "danger";

  if (eventType.includes("FAILED")) return "danger";

  if (
    eventType.includes("APPROVAL") ||
    eventType.includes("REQUEST_CREATED")
  ) return "warning";

  return "neutral";
}

function formatTimestamp(timestamp) {
  if (!timestamp) return "Time unavailable";

  const date = new Date(
    timestamp.replace(" ", "T") + "Z"
  );

  if (Number.isNaN(date.getTime())) return timestamp;

  return date.toLocaleString();
}

function OverviewDashboard() {
  const [data, setData] = useState({
    backend: "Checking...",
    tools: null,
    approvals: null,
    audit: null,
    events: [],
    eventsError: false,
  });

  const [loading, setLoading] = useState(true);

  async function loadDashboard() {
    setLoading(true);

    const results = await Promise.allSettled([
      api.health(),
      api.getTools(),
      api.getApprovals("PENDING"),
      api.verifyAudit(),
      api.getAuditEvents(8),
    ]);

    setData({
      backend:
        results[0].status === "fulfilled" ? "Connected" : "Unavailable",

      tools:
        results[1].status === "fulfilled"
          ? results[1].value.tools?.length ?? 0
          : null,

      approvals:
        results[2].status === "fulfilled"
          ? results[2].value.requests?.length ?? 0
          : null,

      audit:
        results[3].status === "fulfilled"
          ? results[3].value
          : null,

      events:
        results[4].status === "fulfilled"
          ? results[4].value.events ?? []
          : [],

      eventsError: results[4].status === "rejected",
    });

    setLoading(false);
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  const stats = [
    {
      label: "Registered Tools",
      value: data.tools ?? "—",
      description: "Available in the tool registry",
      icon: Wrench,
    },
    {
      label: "Pending Approvals",
      value: data.approvals ?? "—",
      description: "Requests awaiting review",
      icon: ClipboardCheck,
    },
    {
      label: "Verified Audit Events",
      value: data.audit?.verified_events ?? "—",
      description: "Events checked across audit chains",
      icon: FileCheck,
    },
    {
      label: "Audit Integrity",
      value: data.audit
        ? data.audit.valid ? "VALID" : "FAILED"
        : "—",
      description: "Hash-chain verification result",
      icon: data.audit?.valid ? ShieldCheck : ShieldAlert,
    },
  ];

  return (
    <div className="overview-page">
      <div className="welcome">
        <div>
          <p className="eyebrow">SECURITY CONTROL CENTER</p>
          <h1>Security Overview</h1>
          <p>
            Monitor AI agent operations, policy enforcement and audit integrity.
          </p>
        </div>

        <div className="overview-actions">
          <div className="system-status">
            <span
              className={`status-dot ${
                data.backend === "Connected" ? "" : "status-offline"
              }`}
            />
            {data.backend}
          </div>

          <button
            className="refresh-button"
            onClick={loadDashboard}
            disabled={loading}
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </div>
      </div>

      <div className="section-heading">
        <h2>System Overview</h2>
        <span>
          {loading ? "Refreshing data..." : "Backend-connected metrics"}
        </span>
      </div>

      <div className="stats-grid">
        {stats.map((stat) => {
          const Icon = stat.icon;

          return (
            <div className="stat-card" key={stat.label}>
              <div className="stat-top">
                <span>{stat.label}</span>
                <Icon size={20} />
              </div>

              <h2>{loading ? "..." : stat.value}</h2>
              <p>{stat.description}</p>
            </div>
          );
        })}
      </div>

      <div className="overview-workflow panel">
        <div className="overview-panel-heading">
          <div>
            <h3>Runtime Security Workflow</h3>
            <p>How AscSentinel protects AI agent actions</p>
          </div>
          <span className="workflow-label">CORE ARCHITECTURE</span>
        </div>

        <div className="workflow-steps">
          <div className="workflow-step">
            <Bot size={23} />
            <strong>AI Agent</strong>
            <span>Proposes action</span>
          </div>

          <div className="workflow-arrow">→</div>

          <div className="workflow-step">
            <ShieldCheck size={23} />
            <strong>Gateway</strong>
            <span>Intercepts request</span>
          </div>

          <div className="workflow-arrow">→</div>

          <div className="workflow-step">
            <LockKeyhole size={23} />
            <strong>Policy Engine</strong>
            <span>Evaluates risk</span>
          </div>

          <div className="workflow-arrow">→</div>

          <div className="workflow-step">
            <ClipboardCheck size={23} />
            <strong>Decision</strong>
            <span>Allow / Block / Approval</span>
          </div>
        </div>
      </div>

      <div className="bottom-grid">
        <div className="panel">
          <h3>Security Verification</h3>
          <p className="panel-description">
            Current integrity status of the platform audit ledgers.
          </p>

          {data.audit ? (
            <>
              <div className="status-row">
                <span>Overall Audit Chain</span>
                <strong className={data.audit.valid ? "online" : "pending"}>
                  {data.audit.valid ? "Verified" : "Integrity Error"}
                </strong>
              </div>

              <div className="status-row">
                <span>Approval Events</span>
                <strong>
                  {data.audit.ledgers?.approval_events?.verified_events ?? "—"}
                </strong>
              </div>

              <div className="status-row">
                <span>Agent Events</span>
                <strong>
                  {data.audit.ledgers?.agent_events?.verified_events ?? "—"}
                </strong>
              </div>
            </>
          ) : (
            <div className="empty-state">
              <ShieldAlert size={27} />
              <span>Audit verification data unavailable</span>
            </div>
          )}
        </div>

        <div className="panel">
          <h3>Platform Status</h3>
          <p className="panel-description">
            Availability of the main application components.
          </p>

          <div className="status-row">
            <span>React Frontend</span>
            <strong className="online">Running</strong>
          </div>

          <div className="status-row">
            <span>FastAPI Backend</span>
            <strong className={data.backend === "Connected" ? "online" : "pending"}>
              {data.backend}
            </strong>
          </div>

          <div className="status-row">
            <span>Registered Tools</span>
            <strong>{data.tools ?? "Unavailable"}</strong>
          </div>

          <div className="status-row">
            <span>Audit Verification</span>
            <strong className={data.audit?.valid ? "online" : "pending"}>
              {data.audit ? (data.audit.valid ? "Valid" : "Failed") : "Unavailable"}
            </strong>
          </div>
        </div>
      </div>

      <div className="panel overview-activity">
        <div className="overview-panel-heading">
          <div>
            <h3>Recent Security Activity</h3>
            <p className="panel-description">
              Latest events retrieved from the audit ledgers.
            </p>
          </div>
          <span className="workflow-label">
            {data.events.length} RECENT EVENTS
          </span>
        </div>

        {data.eventsError ? (
          <div className="empty-state">
            <ShieldAlert size={27} />
            <span>Could not load audit events. Check the backend connection.</span>
          </div>
        ) : data.events.length === 0 ? (
          <div className="empty-state">
            <Activity size={27} />
            <span>No audit events available yet.</span>
          </div>
        ) : (
          <div className="activity-list">
            {data.events.map((event) => {
              const status = getEventStatus(event.event_type);

              return (
                <div
                  className="activity-item"
                  key={`${event.source}-${event.id}`}
                >
                  <span className={`activity-indicator ${status}`} />

                  <div className="activity-content">
                    <div className="activity-title-row">
                      <strong>
                        {event.event_type.replaceAll("_", " ")}
                      </strong>
                      <span className={`activity-badge ${status}`}>
                        {event.source}
                      </span>
                    </div>

                    <p>{getEventInfo(event)}</p>

                    <span className="activity-time">
                      {formatTimestamp(event.created_at)}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

export default OverviewDashboard;
