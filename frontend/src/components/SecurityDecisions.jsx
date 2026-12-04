
import { useState } from "react";
import { ShieldCheck, ShieldAlert, Loader2 } from "lucide-react";
import { api } from "../services/api";

const tools = [
  "get_customer",
  "send_email",
  "update_customer",
  "issue_refund",
  "get_transaction",
  "export_customer_data",
  "delete_customer",
  "change_user_role",
];

function SecurityDecisions() {
  const [toolName, setToolName] = useState("get_customer");
  const [argumentsText, setArgumentsText] = useState(
    '{\n  "customer_id": "C999"\n}'
  );
  const [sensitivity, setSensitivity] = useState("INTERNAL");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function evaluate(event) {
    event.preventDefault();

    setError("");
    setResult(null);

    let parsedArguments;

    try {
      parsedArguments = JSON.parse(argumentsText);
    } catch {
      setError("Arguments must contain valid JSON.");
      return;
    }

    setLoading(true);

    try {
      const response = await api.evaluateAction(
        toolName,
        parsedArguments,
        {
          requester_id: "system",
          session_id: "default",
          destination: "internal",
          data_sensitivity: sensitivity,
          resource_type: "customer",
          resource_id: parsedArguments.customer_id || "unknown",
        }
      );

      setResult(response);
    } catch (err) {
      setError(err.message || "Evaluation failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="security-page">
      <div className="security-heading">
        <div>
          <p className="eyebrow">RUNTIME POLICY ENGINE</p>
          <h1>Security Decisions</h1>
          <p>Evaluate proposed agent actions against company security policies.</p>
        </div>
      </div>

      <div className="security-layout">
        <form className="security-form panel" onSubmit={evaluate}>
          <h3>Evaluate an Action</h3>

          <label>Registered Tool</label>
          <select
            value={toolName}
            onChange={(event) => setToolName(event.target.value)}
          >
            {tools.map((tool) => (
              <option value={tool} key={tool}>
                {tool}
              </option>
            ))}
            <option value="unknown_tool">unknown_tool (test block)</option>
          </select>

          <label>Action Arguments (JSON)</label>
          <textarea
            rows={7}
            value={argumentsText}
            onChange={(event) => setArgumentsText(event.target.value)}
            spellCheck="false"
          />

          <label>Data Sensitivity</label>
          <select
            value={sensitivity}
            onChange={(event) => setSensitivity(event.target.value)}
          >
            <option value="PUBLIC">PUBLIC</option>
            <option value="INTERNAL">INTERNAL</option>
            <option value="CONFIDENTIAL">CONFIDENTIAL</option>
            <option value="RESTRICTED">RESTRICTED</option>
            <option value="UNKNOWN">UNKNOWN</option>
          </select>

          <button className="evaluate-button" type="submit" disabled={loading}>
            {loading ? (
              <>
                <Loader2 size={17} /> Evaluating...
              </>
            ) : (
              <>
                <ShieldCheck size={17} /> Evaluate Security
              </>
            )}
          </button>

          {error && <div className="agent-error">{error}</div>}
        </form>

        <div className="security-result panel">
          <h3>Evaluation Result</h3>

          {!result && !loading && (
            <div className="security-empty">
              <ShieldCheck size={36} />
              <p>Submit an action to view its security evaluation.</p>
            </div>
          )}

          {loading && <p>Security engine is evaluating the action...</p>}

          {result && (
            <>
              <div className={`security-decision ${result.decision.toLowerCase()}`}>
                {result.decision === "ALLOW" ? (
                  <ShieldCheck size={24} />
                ) : (
                  <ShieldAlert size={24} />
                )}
                <div>
                  <span>Security Decision</span>
                  <strong>{result.decision}</strong>
                </div>
              </div>

              <div className="security-score">
                <span>Risk Score</span>
                <strong>{result.risk_score}/100</strong>
              </div>

              <div className="security-detail">
                <span>Selected Tool</span>
                <strong>{result.tool_name}</strong>
              </div>

              <div className="security-detail">
                <span>Human Approval Required</span>
                <strong>
                  {result.requires_human_approval ? "Yes" : "No"}
                </strong>
              </div>

              <div className="security-reason">
                <h4>Policy Reason</h4>
                <p>{result.reason}</p>
              </div>

              <div className="risk-factors">
                <h4>Risk Factors</h4>
                {result.risk_factors?.length ? (
                  result.risk_factors.map((factor, index) => (
                    <div key={index}>• {factor}</div>
                  ))
                ) : (
                  <p>No additional risk factors returned.</p>
                )}
              </div>

              <p className="evaluation-note">
                This endpoint evaluates an action only. It does not execute it.
              </p>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default SecurityDecisions;
