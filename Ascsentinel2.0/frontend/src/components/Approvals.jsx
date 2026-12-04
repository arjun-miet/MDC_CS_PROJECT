
import { useEffect, useState } from "react";
import {
  CheckCircle,
  XCircle,
  RefreshCw,
  ShieldCheck,
  Clock,
  AlertTriangle,
  Archive,
} from "lucide-react";

import { api } from "../services/api";

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString();
}

function getRiskLevel(score) {
  if (score >= 75) return "Critical";
  if (score >= 50) return "High";
  if (score >= 25) return "Medium";
  return "Low";
}

export default function Approvals() {
  const [requests, setRequests] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [processingId, setProcessingId] = useState(null);
  const [archiving, setArchiving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  // Separate pending requests from approved requests.
  const pendingRequests = requests.filter(
    (request) => request.status === "PENDING"
  );

  const approvedRequests = requests.filter(
    (request) => request.status === "APPROVED"
  );

  // Only selected PENDING requests can be archived.
  const idsToArchive = selectedIds.filter((id) =>
    pendingRequests.some((request) => request.request_id === id)
  );

  const allPendingSelected =
    pendingRequests.length > 0 &&
    pendingRequests.every((request) =>
      selectedIds.includes(request.request_id)
    );

  const loadApprovals = async () => {
    setLoading(true);
    setError("");

    try {
      const [pendingData, approvedData] = await Promise.all([
        api.getApprovals("PENDING"),
        api.getApprovals("APPROVED"),
      ]);

      setRequests([
        ...(pendingData.requests || []),
        ...(approvedData.requests || []),
      ]);

      setSelectedIds([]);
    } catch (err) {
      setError(err.message || "Unable to load approval requests.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadApprovals();
  }, []);

  const toggleSelection = (requestId) => {
    setSelectedIds((previous) =>
      previous.includes(requestId)
        ? previous.filter((id) => id !== requestId)
        : [...previous, requestId]
    );
  };

  const toggleSelectAll = () => {
    if (allPendingSelected) {
      setSelectedIds([]);
    } else {
      setSelectedIds(
        pendingRequests.map((request) => request.request_id)
      );
    }
  };

  const handleArchive = async (archiveAll = false) => {
    if (archiving) return;

    if (pendingRequests.length === 0) {
      setError("There are no pending requests to archive.");
      return;
    }

    if (!archiveAll && idsToArchive.length === 0) {
      setError("Select at least one pending request to archive.");
      return;
    }

    const confirmed = window.confirm(
      archiveAll
        ? `Archive all ${pendingRequests.length} pending requests? Their audit history will be preserved.`
        : `Archive ${idsToArchive.length} selected request(s)? Their audit history will be preserved.`
    );

    if (!confirmed) return;

    setArchiving(true);
    setError("");
    setNotice("");

    try {
      const result = await api.archiveApprovals(
        archiveAll ? [] : idsToArchive,
        archiveAll
      );

      setNotice(
        `${result.archived_count ?? 0} request(s) archived successfully. Audit history preserved.`
      );

      await loadApprovals();
    } catch (err) {
      setError(err.message || "Unable to archive requests.");
    } finally {
      setArchiving(false);
    }
  };

  const handleReview = async (requestId, decision) => {
    const action = decision === "APPROVED" ? "approve" : "reject";

    const confirmed = window.confirm(
      `Are you sure you want to ${action} this action?`
    );

    if (!confirmed) return;

    setProcessingId(requestId);
    setError("");
    setNotice("");

    try {
      const result = await api.reviewApproval(
        requestId,
        decision,
        "Admin Reviewer",
        `Reviewed from AscSentinel dashboard: ${decision}`
      );

      setNotice(
        result.message || "Review recorded successfully."
      );

      await loadApprovals();
    } catch (err) {
      setError(err.message || "Unable to review this request.");
    } finally {
      setProcessingId(null);
    }
  };

  const handleExecute = async (requestId) => {
    const confirmed = window.confirm(
      "Execute this approved action? The backend will verify its integrity first."
    );

    if (!confirmed) return;

    setProcessingId(requestId);
    setError("");
    setNotice("");

    try {
      const result = await api.executeApproval(requestId);

      setNotice(
        result.message ||
        `Execution status: ${result.status || result.execution_status || "Completed"}`
      );

      await loadApprovals();
    } catch (err) {
      setError(err.message || "Action execution failed.");
    } finally {
      setProcessingId(null);
    }
  };

  const parseArguments = (value) => {
    if (!value) return {};

    try {
      return typeof value === "string"
        ? JSON.parse(value)
        : value;
    } catch {
      return {};
    }
  };

  return (
    <div className="approvals-page">
      <div className="approvals-heading">
        <div>
          <p className="eyebrow">HUMAN-IN-THE-LOOP SECURITY</p>
          <h1>Approval Center</h1>
          <p>
            Review sensitive AI agent actions before execution.
          </p>
        </div>

        <button
          className="refresh-button"
          onClick={loadApprovals}
          disabled={loading || archiving}
        >
          <RefreshCw size={15} />
          Refresh
        </button>
      </div>

      <div className="approval-summary">
        <div className="approval-summary-card">
          <Clock size={20} />
          <div>
            <span>Pending Requests</span>
            <strong>{pendingRequests.length}</strong>
          </div>
        </div>

        <div className="approval-summary-card">
          <ShieldCheck size={20} />
          <div>
            <span>Security Review</span>
            <strong>Required</strong>
          </div>
        </div>
      </div>

      {error && (
        <div className="approval-message error">
          <AlertTriangle size={17} />
          {error}
        </div>
      )}

      {notice && (
        <div className="approval-message success">
          <CheckCircle size={17} />
          {notice}
        </div>
      )}

      <div className="approval-panel">
        <div className="approval-panel-heading">
          <div>
            <h3>Approval Requests</h3>
            <p>Review pending actions and execute approved actions</p>
          </div>

          <span className="pending-count">
            {pendingRequests.length} Pending
          </span>
        </div>

        {!loading && pendingRequests.length > 0 && (
          <div className="approval-bulk-actions">
            <label className="select-all-label">
              <input
                type="checkbox"
                checked={allPendingSelected}
                onChange={toggleSelectAll}
              />
              Select All
            </label>

            <span>
              {idsToArchive.length} selected
            </span>

            <button
              className="archive-selected-button"
              onClick={() => handleArchive(false)}
              disabled={idsToArchive.length === 0 || archiving}
            >
              <Archive size={15} />
              Archive Selected
            </button>

            <button
              className="archive-all-button"
              onClick={() => handleArchive(true)}
              disabled={archiving || pendingRequests.length === 0}
            >
              <Archive size={15} />
              Archive All Pending
            </button>
          </div>
        )}

        {loading ? (
          <div className="approval-empty">
            Loading approval requests...
          </div>
        ) : requests.length === 0 ? (
          <div className="approval-empty">
            <ShieldCheck size={35} />
            <strong>No pending requests</strong>
            <span>
              All approval requests have been reviewed or archived.
            </span>
          </div>
        ) : (
          <div className="approval-list">
            {requests.map((request) => {
              const argumentsData = parseArguments(request.arguments);
              const riskLevel = getRiskLevel(request.risk_score);
              const isProcessing =
                processingId === request.request_id;
              const isPending = request.status === "PENDING";

              return (
                <div
                  className="approval-card"
                  key={request.request_id}
                >
                  <div className="approval-card-top">
                    <div className="approval-card-title">
                      {isPending && (
                        <input
                          type="checkbox"
                          checked={selectedIds.includes(
                            request.request_id
                          )}
                          onChange={() =>
                            toggleSelection(request.request_id)
                          }
                          aria-label={`Select request ${request.request_id}`}
                        />
                      )}

                      <div>
                        <span className="approval-request-id">
                          Request #{request.id ?? request.request_id}
                        </span>
                        <h3>{request.tool_name}</h3>
                      </div>
                    </div>

                    <span
                      className={`risk-label ${riskLevel.toLowerCase()}`}
                    >
                      {riskLevel} Risk · {request.risk_score}/100
                    </span>
                  </div>

                  <div className="approval-arguments">
                    <strong>Proposed Arguments</strong>

                    {Object.entries(argumentsData).map(
                      ([key, value]) => (
                        <div
                          className="approval-argument-row"
                          key={key}
                        >
                          <span>{key.replaceAll("_", " ")}</span>
                          <strong>
                            {typeof value === "object"
                              ? JSON.stringify(value)
                              : String(value)}
                          </strong>
                        </div>
                      )
                    )}
                  </div>

                  <div className="approval-reason">
                    <strong>Security Reason</strong>
                    <p>
                      {request.reason ||
                        request.ai_analysis ||
                        "This action requires human authorization."}
                    </p>
                  </div>

                  <span className="approval-created">
                    Requested: {formatDate(request.created_at)}
                  </span>

                  <div className="approval-actions">
                    {request.status === "APPROVED" ? (
                      <button
                        className="execute-approval-button"
                        onClick={() =>
                          handleExecute(request.request_id)
                        }
                        disabled={isProcessing || archiving}
                      >
                        <ShieldCheck size={15} />
                        Execute Approved Action
                      </button>
                    ) : (
                      <>
                        <button
                          className="approve-button"
                          onClick={() =>
                            handleReview(
                              request.request_id,
                              "APPROVED"
                            )
                          }
                          disabled={isProcessing || archiving}
                        >
                          <CheckCircle size={15} />
                          Approve
                        </button>

                        <button
                          className="reject-button"
                          onClick={() =>
                            handleReview(
                              request.request_id,
                              "REJECTED"
                            )
                          }
                          disabled={isProcessing || archiving}
                        >
                          <XCircle size={15} />
                          Reject
                        </button>
                      </>
                    )}
                  </div>

                  {isProcessing && (
                    <span className="approval-processing">
                      Processing request...
                    </span>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
