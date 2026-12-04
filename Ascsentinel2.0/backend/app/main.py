
from fastapi import FastAPI
from app.agent.gemini_service import GeminiSecurityAnalyzer
from fastapi import HTTPException
from app.security.schemas import ActionRequest
from app.security.policy import SecurityPolicyEngine
from app.security.schemas import ActionRequest, SecurityDecision


app = FastAPI(
    title="AscSentinel",
    description="AI Agent Runtime Security Platform",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "project": "AscSentinel",
        "status": "online",
        "message": "AI Agent Security Gateway is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

policy_engine = SecurityPolicyEngine()
ai_analyzer = GeminiSecurityAnalyzer()

@app.post("/security/evaluate")
def evaluate_action(request: ActionRequest):
    return policy_engine.evaluate(request)

@app.post("/security/analyze")
def analyze_threat(request: ActionRequest):

    try:
        assessment = ai_analyzer.analyze(
            tool_name=request.tool_name,
            arguments=request.arguments
        )

        return {
            "project": "AscSentinel",
            "analysis": assessment.model_dump()
        }

    except Exception:
        import logging

        logging.exception("GEMINI ANALYSIS ERROR")

        raise HTTPException(
            status_code=502,
            detail="Gemini analysis failed. Check backend terminal."
    )


@app.post("/security/inspect")
def inspect_action(request: ActionRequest):

    try:
        # Step 1: Get Gemini threat assessment
        assessment = ai_analyzer.analyze(
            tool_name=request.tool_name,
            arguments=request.arguments
        )

        # Step 2: Apply deterministic security policies
        policy_result = policy_engine.evaluate(request)

        # Step 3: Combine both security layers
        if assessment.is_suspicious:

            final_decision = SecurityDecision.BLOCK
            final_reason = (
                "AI detected suspicious activity: "
                + assessment.explanation
            )
            requires_approval = False

        else:
            final_decision = policy_result.decision
            final_reason = policy_result.reason
            requires_approval = (
                policy_result.requires_human_approval
            )

        return {
            "project": "AscSentinel",
            "decision": final_decision,
            "reason": final_reason,
            "risk_score": max(
                assessment.risk_score,
                policy_result.risk_score
            ),
            "requires_human_approval": requires_approval,
            "ai_analysis": assessment.model_dump(),
            "policy_analysis": policy_result.model_dump()
        }

    except Exception:
        import logging
        logging.exception("SECURITY INSPECTION FAILED")

        raise HTTPException(
            status_code=503,
            detail="Security inspection unavailable. Action must not proceed."
        )
