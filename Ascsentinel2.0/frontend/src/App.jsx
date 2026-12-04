import SecurityDecisions from "./components/SecurityDecisions";
import OverviewDashboard from "./components/OverviewDashboard";
import Approvals from "./components/Approvals";
import { useEffect, useState } from "react";
import {
  ShieldCheck,
  LayoutDashboard,
  Bot,
  ShieldAlert,
  ClipboardCheck,
  FileText,
  Wrench,
  Settings,
  Bell,
  Search,
  Activity,
  Send,
  Plus,
  Loader2,
} from "lucide-react";

import { api } from "./services/api";
import "./App.css";

const navigation = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "AI Agent", icon: Bot },
  { name: "Security Decisions", icon: ShieldAlert },
  { name: "Approvals", icon: ClipboardCheck },
  { name: "Audit Logs", icon: FileText },
  { name: "Tool Registry", icon: Wrench },
];

function App() {
  const [backendStatus, setBackendStatus] = useState("Checking...");
  const [activePage, setActivePage] = useState("Overview");
  const [auditEvents, setAuditEvents] = useState([]);
  const [auditLoading, setAuditLoading] = useState(false);
  const [auditError, setAuditError] = useState("");
  const [registeredTools, setRegisteredTools] = useState([]);
  const [toolsLoading, setToolsLoading] = useState(false);
  const [toolsError, setToolsError] = useState("");

  const [message, setMessage] = useState("");
  const [chatMessages, setChatMessages] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [isSending, setIsSending] = useState(false);
  const [agentError, setAgentError] = useState("");

  useEffect(() => {
    api.health()
      .then((data) => {
        setBackendStatus(
          data.status === "healthy" ? "Connected" : "Unhealthy"
        );
      })
      .catch(() => {
        setBackendStatus("Connection failed");
      });
  }, []);

  useEffect(() => {
  if (activePage !== "Audit Logs") return;

  setAuditLoading(true);
  setAuditError("");

  api.getAuditEvents(50)
    .then((data) => {
      const events = Array.isArray(data)
        ? data
        : data.events || data.items || data.audit_events || [];

      setAuditEvents(events);
    })
    .catch((error) => setAuditError(error.message))
    .finally(() => setAuditLoading(false));
  }, [activePage]);

  useEffect(() => {
  if (activePage !== "Tool Registry") return;

  setToolsLoading(true);
  setToolsError("");

  api.getTools()
    .then((data) => {
      const tools = Array.isArray(data)
        ? data
        : data.tools || data.items || [];

      setRegisteredTools(tools);
    })
    .catch((error) => setToolsError(error.message))
    .finally(() => setToolsLoading(false));
}, [activePage]);

  async function handleSendMessage(event) {
    event.preventDefault();

    const userMessage = message.trim();

    if (!userMessage || isSending) return;

    setChatMessages((previous) => [
      ...previous,
      { type: "user", text: userMessage },
    ]);

    setMessage("");
    setAgentError("");
    setIsSending(true);

    try {
      const response = await api.sendAgentMessage(
        userMessage,
        conversationId
      );

    console.log("AGENT RESPONSE FROM BACKEND:", response);

      if (response.conversation_id) {
        setConversationId(response.conversation_id);
      }

      setChatMessages((previous) => [
        ...previous,
        { type: "agent", data: response },
      ]);
    } catch (error) {
      setAgentError(error.message || "Something went wrong.");
    } finally {
      setIsSending(false);
    }
  }

  function startNewConversation() {
    if (isSending) return;

    setChatMessages([]);
    setConversationId(null);
    setAgentError("");
    setMessage("");
  }

  

function renderAgentResponse(response) {
  const status = response.status || response.decision;

  if (
    status === "ALLOW" &&
    response.execution?.status === "SUCCESS"
  ) {
    const result = response.execution.result;

    return (
      <div className="agent-response">
        <p>I've successfully completed your request.</p>

        {result && (
          <div className="customer-result">
            <h4>Retrieved Information</h4>

            {Object.entries(result).map(([key, value]) => (
              <div className="customer-result-row" key={key}>
                <span>
                  {key.replaceAll("_", " ").replace(/\b\w/g, letter => letter.toUpperCase())}
                </span>
                <strong>{String(value)}</strong>
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }

  if (status === "APPROVAL") {
    return (
      <div className="agent-response">
        <p>
          This action requires authorization. I've submitted it for review.
        </p>
        <div className="user-status approval-status">
          Awaiting authorization
        </div>
      </div>
    );
  }

  if (status === "BLOCK") {
    return (
      <div className="agent-response">
        <p>
          Sorry, I can't proceed with this request because it violates
          the company's security rules.
        </p>
      </div>
    );
  }

  if (status === "NEEDS_CLARIFICATION") {
    return (
      <div className="agent-response">
        <p>
          I need a little more information before I can proceed.
        </p>
        <p>
          {response.clarification_question || response.question}
        </p>
      </div>
    );
  }

    if (status === "APPROVAL" || status === "PENDING") {
    return (
      <div className="agent-response">
        <p>
          This action requires human approval before execution.
        </p>
        <p>
          Approval Request: {response.approval_request_id || "Created"}
        </p>
        <p>
          Visit Approval Center to review this request.
        </p>
        <small>Status: PENDING — Not executed</small>
      </div>
    );
  }

  return (
    <div className="agent-response">
      <p>
        I couldn't complete that request. Please try again or contact
        your administrator.
      </p>
      <small>Received status: {String(status || "UNKNOWN")}</small>
    </div>
  );
}


  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <ShieldCheck size={30} />
          <div>
            <h2>AscSentinel</h2>
            <span>AI SECURITY PLATFORM</span>
          </div>
        </div>

        <p className="nav-label">WORKSPACE</p>

        <nav>
          {navigation.map(({ name, icon: Icon }) => (
            <button
              className={`nav-item ${activePage === name ? "active" : ""}`}
              key={name}
              onClick={() => setActivePage(name)}
            >
              <Icon size={19} />
              <span>{name}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <Settings size={18} />
          <span>Settings</span>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <span className="breadcrumb">Workspace / </span>
            <strong>{activePage}</strong>
          </div>

          <div className="top-actions">
            <Search size={19} />
            <Bell size={19} />
            <div className="avatar">A</div>
          </div>
        </header>

        <section className="content">
          {activePage === "Overview" ? (
            <OverviewDashboard />
          ) : activePage === "AI Agent" ? (
            <div className="agent-page">
              <div className="agent-heading">
                <div>
                  <p className="eyebrow">INTELLIGENT ACTION INTERFACE</p>
                  <h1>AI Agent</h1>
                  <p>
                    Submit a request. AscSentinel will evaluate it before execution.
                  </p>
                </div>

                <button
                  className="new-chat-button"
                  onClick={startNewConversation}
                  disabled={isSending}
                >
                  <Plus size={17} />
                  New Chat
                </button>
              </div>

              <div className="chat-panel">
                <div className="chat-header">
                  <div className="chat-avatar">
                    <Bot size={22} />
                  </div>
                  <div>
                    <strong>AscSentinel Agent</strong>
                    <span>Connected to security gateway</span>
                  </div>
                  <div className="chat-online">Online</div>
                </div>

                <div className="chat-messages">
                  {chatMessages.length === 0 ? (
                    <div className="chat-empty">
                      <div className="chat-empty-icon">
                        <Bot size={34} />
                      </div>
                      <h2>How can I help you?</h2>
                      <p>
                        Describe an action in natural language. The security
                        gateway will inspect it before execution.
                      </p>

                      <div className="suggestion-list">
                        <button
                          onClick={() =>
                            setMessage("Show me the customer details for customer C999")
                          }
                        >
                          Show customer C999
                        </button>

                        <button
                          onClick={() =>
                            setMessage("Send an email to the customer")
                          }
                        >
                          Request an email
                        </button>

                        <button
                          onClick={() =>
                            setMessage("Issue a refund of 500 to customer C999")
                          }
                        >
                          Request a refund
                        </button>
                      </div>
                    </div>
                  ) : (
                    chatMessages.map((item, index) => (
                      <div
                        className={`chat-message ${item.type}`}
                        key={index}
                      >
                        {item.type === "user" ? (
                          <div className="user-bubble">{item.text}</div>
                        ) : (
                          <div className="agent-bubble">
                            <div className="agent-message-title">
                              <Bot size={17} />
                              <strong>Security Gateway Response</strong>
                            </div>
                            {renderAgentResponse(item.data)}
                          </div>
                        )}
                      </div>
                    ))
                  )}

                  {isSending && (
                    <div className="sending-indicator">
                      <Loader2 size={17} />
                      Agent is processing your request...
                    </div>
                  )}

                  {agentError && (
                    <div className="agent-error">
                      Request failed: {agentError}
                    </div>
                  )}
                </div>

                <form className="chat-input-area" onSubmit={handleSendMessage}>
                  <textarea
                    value={message}
                    onChange={(event) => setMessage(event.target.value)}
                    placeholder="Describe an action for the AI agent..."
                    rows={2}
                    disabled={isSending}
                  />

                  <button
                    type="submit"
                    disabled={!message.trim() || isSending}
                    aria-label="Send message"
                  >
                    <Send size={19} />
                  </button>
                </form>

                <p className="chat-disclaimer">
                  All enterprise actions are subject to AscSentinel security policies.
                </p>
              </div>
            </div>
                   
) : activePage === "Security Decisions" ? (
  <SecurityDecisions />
) : activePage === "Approvals" ? (
  <Approvals />
) : activePage === "Audit Logs" ? (
  <div className="welcome" style={{ display: "block" }}>
    <h1>Audit Logs</h1>
    <p>Security gateway activity and event history</p>

    {auditLoading && <p>Loading audit events...</p>}
    {auditError && <p>Unable to load events: {auditError}</p>}

    {!auditLoading && !auditError && (
      <>
        <h3>{auditEvents.length} Recorded Events</h3>

        {auditEvents.length === 0 ? (
          <p>No audit events returned by the backend.</p>
        ) : (
          auditEvents.map((event, index) => (
            <div
              key={event.id || event.event_id || index}
              style={{
                padding: "16px",
                margin: "12px 0",
                background: "#211a16",
                border: "1px solid #493326",
                borderRadius: "10px",
              }}
            >
              <strong>
                {event.event_type || event.action || event.type || "Audit Event"}
              </strong>
              <p>{event.timestamp || event.created_at || "Timestamp unavailable"}</p>
              <pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>
                {JSON.stringify(event, null, 2)}
              </pre>
            </div>
          ))
        )}
      </>
    )}
  </div>
) : activePage === "Tool Registry" ? (
  <div className="welcome" style={{ display: "block" }}>
    <h1>Tool Registry</h1>
    <p>Registered enterprise tools available to AscSentinel.</p>

    {toolsLoading && <p>Loading registered tools...</p>}
    {toolsError && <p>Error: {toolsError}</p>}

    {!toolsLoading && !toolsError && (
      <>
        <h3>{registeredTools.length} Registered Tools</h3>

        {registeredTools.map((tool, index) => (
          <div
            key={tool.name || tool.tool_name || index}
            style={{
              padding: "16px",
              margin: "12px 0",
              background: "#211a16",
              border: "1px solid #493326",
              borderRadius: "10px",
            }}
          >
            <strong>
              {tool.name || tool.tool_name || `Tool ${index + 1}`}
            </strong>
            <pre style={{ whiteSpace: "pre-wrap" }}>
              {JSON.stringify(tool, null, 2)}
            </pre>
          </div>
        ))}
      </>
    )}
  </div>
) : (
  <div className="welcome">
    <p className="eyebrow">ASC SENTINEL WORKSPACE</p>
    <h1>{activePage}</h1>
    <p>This section is ready to be connected to the backend.</p>
  </div>
)}
        </section>
      </main>
    </div>
  );
}

export default App;