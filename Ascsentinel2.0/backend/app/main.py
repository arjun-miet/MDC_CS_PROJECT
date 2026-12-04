import json
import logging
from fastapi.middleware.cors import CORSMiddleware
from app.agent.conversation_service import (
    create_conversation,
    save_message,
    get_conversation_history
)
from app.tools.executor import execute_registered_tool
from app.agent.agent_service import GeminiAgentPlanner, AgentRequest
from app.database.db import get_connection, append_agent_event
from app.audit.integrity import verify_audit_chain
from app.tools.execution_service import ExecutionService
from app.security.approval_service import approval_service
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException
from pydantic import ValidationError

from app.agent.gemini_service import GeminiSecurityAnalyzer
from app.security.schemas import ActionRequest
from app.security.policy import SecurityPolicyEngine
from app.security.gateway import SecurityGateway
from app.tools.registry import tool_registry
from app.tools.register_tools import register_all_tools
from app.database.db import initialize_database

class ApprovalReview(BaseModel):
    decision: str
    reviewer: str = Field(min_length=1, max_length=100)
    note: str = Field(default="", max_length=1000)

class ArchiveApprovalRequest(BaseModel):
    request_ids: list[str] = Field(default_factory=list)
    archive_all_pending: bool = False
    reviewer: str = Field(
        default="Admin Reviewer",
        min_length=1,
        max_length=100
    )

app = FastAPI(
    title="AscSentinel",
    description="AI Agent Runtime Security Platform",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://ascsentinel.vercel.app",`r`n        "https://ascsecntinel.vercel.app",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Initialize database
initialize_database()

# Initialize security components
policy_engine = SecurityPolicyEngine()
ai_analyzer = GeminiSecurityAnalyzer()

# Register available enterprise tools
register_all_tools()

agent_planner = GeminiAgentPlanner(
     tool_registry
)

# Create the central security gateway
security_gateway = SecurityGateway(
    registry=tool_registry,
    policy_engine=policy_engine,
    ai_analyzer=ai_analyzer
)

execution_service = ExecutionService(
    registry=tool_registry,
    policy_engine=policy_engine,
    ai_analyzer=ai_analyzer
)

@app.get("/audit/verify")
def verify_audit_integrity():
    return verify_audit_chain()


@app.get("/audit/events")
def get_recent_audit_events(limit: int = 20):
    # Read recent events from both audit ledgers.
    limit = max(1, min(limit, 100))

    connection = get_connection()

    try:
        agent_events = connection.execute("""
            SELECT
                id,
                event_type,
                actor,
                details,
                created_at,
                previous_hash,
                event_hash
            FROM agent_events
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        approval_events = connection.execute("""
            SELECT
                id,
                request_id,
                event_type,
                actor,
                details,
                created_at,
                previous_hash,
                event_hash
            FROM approval_events
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        events = []

        for event in agent_events:
            events.append({
                "source": "agent",
                **dict(event)
            })

        for event in approval_events:
            events.append({
                "source": "approval",
                **dict(event)
            })

        # Combine both ledgers and show newest events first.
        events.sort(
            key=lambda event: event["created_at"],
            reverse=True
        )

        events = events[:limit]

        return {
            "count": len(events),
            "events": events
        }

    finally:
        connection.close()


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


@app.get("/tools")
def list_registered_tools():
    return {
        "tools": tool_registry.list_tools()
    }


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
        logging.exception("GEMINI ANALYSIS ERROR")
        raise HTTPException(
            status_code=502,
            detail="Gemini analysis failed."
        )


@app.post("/agent/request")
def process_agent_request(request: AgentRequest):


    # 0. Create or resume a conversation.

    try:
        if request.conversation_id:

            conversation = get_conversation_history(
                request.conversation_id
            )

            if conversation["agent_id"] != request.agent_id:
                raise HTTPException(
                    status_code=403,
                    detail="Conversation access denied."
                )

            if conversation["status"] != "ACTIVE":
                raise HTTPException(
                    status_code=400,
                    detail="Conversation is closed."
                )

            conversation_id = request.conversation_id

        else:
            conversation_id = create_conversation(
                request.agent_id
            )

        save_message(
            conversation_id,
            "USER",
            request.message
        )

    except HTTPException:
        raise

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    except Exception:
        logging.exception("CONVERSATION INITIALIZATION FAILED")
        raise HTTPException(
            status_code=503,
            detail="Could not initialize conversation."
        )

    # Save assistant responses and attach conversation ID.
    def finish(response):

        response["conversation_id"] = conversation_id

        save_message(
            conversation_id,
            "ASSISTANT",
            json.dumps(response, sort_keys=True)
        )

        return response


    # 1. Convert natural language into a proposed tool call.
    try:
        conversation = get_conversation_history(conversation_id)

        previous_messages = conversation["messages"][:-1]

        plan = agent_planner.plan(
            request.message,
            conversation_history=previous_messages
        )


        if plan.get("needs_clarification"):

            connection = get_connection()
            try:
                append_agent_event(
                    connection,
                    event_type="CLARIFICATION_REQUESTED",
                    actor=request.agent_id,
                    details=json.dumps({
                        "question": plan["clarification_question"]
                    })
                )
            finally:
                connection.close()

            return finish({
                "status": "NEEDS_CLARIFICATION",
                "decision": "NONE",
                "clarification_question": (
                    plan["clarification_question"]
                ),
                "executed": False
            })


    except Exception:
        logging.exception("AGENT PLANNING FAILED")

        connection = get_connection()
        try:
            append_agent_event(
                connection,
                event_type="PLANNING_FAILED",
                actor=request.agent_id,
                details=json.dumps({
                    "message": "Agent could not create a valid plan"
                })
            )
        finally:
            connection.close()

        raise HTTPException(
            status_code=502,
            detail="Agent planning failed. No action was executed."
        )

    tool_name = plan["tool_name"]
    arguments = plan["arguments"]

    # 2. Inspect the proposed action.
    try:
        result = security_gateway.inspect(
            tool_name=tool_name,
            arguments=arguments,
            context=request.context.model_dump(),
            agent_id=request.agent_id
        )

    except Exception:
        logging.exception("AGENT SECURITY INSPECTION FAILED")
        raise HTTPException(
            status_code=503,
            detail="Security inspection failed. No action was executed."
        )

    decision = result["decision"]

    # Store metadata, not raw customer data.
    audit_details = {
        "tool_name": tool_name,
        "argument_keys": sorted(arguments.keys()),
        "decision": decision,
        "risk_score": result["risk_score"],
        "reason": result["reason"]
    }

    # 3. BLOCK: reject the action.
    if decision == "BLOCK":

        connection = get_connection()
        try:
            append_agent_event(
                connection,
                event_type="ACTION_BLOCKED",
                actor=request.agent_id,
                details=json.dumps(audit_details, sort_keys=True)
            )
        finally:
            connection.close()

        return finish ({
            "decision": "BLOCK",
            "tool_name": tool_name,
            "risk_score": result["risk_score"],
            "reason": result["reason"],
            "executed": False
        })

    # 4. APPROVAL: create a human approval request.
    if decision == "APPROVAL":

        approval_record = approval_service.create_request(
            tool_name=tool_name,
            arguments=arguments,
            risk_score=result["risk_score"],
            reason=result["reason"],
            ai_analysis=result.get("ai_analysis"),
            policy_analysis=result.get("policy_analysis"),
            context=request.context.model_dump(),
            agent_id=request.agent_id
        )

        audit_details["approval_request_id"] = (
            approval_record["request_id"]
        )

        connection = get_connection()
        try:
            append_agent_event(
                connection,
                event_type="APPROVAL_REQUESTED",
                actor=request.agent_id,
                details=json.dumps(audit_details, sort_keys=True)
            )
        finally:
            connection.close()

        return finish({
            "decision": "APPROVAL",
            "tool_name": tool_name,
            "approval_request_id": approval_record["request_id"],
            "status": approval_record["status"],
            "executed": False
        })

    
    # 5. ALLOW: audit first, then execute.

    # Record execution intent BEFORE performing the action.
    try:
        connection = get_connection()
        try:
            append_agent_event(
                connection,
                event_type="ACTION_EXECUTION_STARTED",
                actor=request.agent_id,
                details=json.dumps(
                    audit_details,
                    sort_keys=True
                )
            )
        finally:
            connection.close()

    except Exception:
        logging.exception(
            "EXECUTION BLOCKED: INITIAL AUDIT FAILED"
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Audit recording failed. "
                "Action was not executed."
            )
        )

    # Execute only after the initial audit event is saved.
    try:
        execution_result = execute_registered_tool(
            tool_registry,
            tool_name,
            arguments
        )

    except Exception:
        logging.exception("AGENT TOOL EXECUTION FAILED")

        audit_details["execution_status"] = "FAILED"

        try:
            connection = get_connection()
            try:
                append_agent_event(
                    connection,
                    event_type="EXECUTION_FAILED",
                    actor=request.agent_id,
                    details=json.dumps(
                        audit_details,
                        sort_keys=True
                    )
                )
            finally:
                connection.close()

        except Exception:
            logging.exception(
                "FAILED TO RECORD EXECUTION FAILURE"
            )

        raise HTTPException(
            status_code=500,
            detail="Tool execution failed."
        )

    # Record successful execution separately.
    audit_details["execution_status"] = "COMPLETED"

    try:
        connection = get_connection()
        try:
            append_agent_event(
                connection,
                event_type="ACTION_EXECUTED",
                actor=request.agent_id,
                details=json.dumps(
                    audit_details,
                    sort_keys=True
                )
            )
        finally:
            connection.close()

    except Exception:
        logging.exception(
            "EXECUTION SUCCEEDED BUT COMPLETION AUDIT FAILED"
        )

        return finish({
            "decision": "ALLOW",
            "tool_name": tool_name,
            "risk_score": result["risk_score"],
            "execution": execution_result,
            "executed": True,
            "audit_warning": (
                "Execution succeeded, but its completion "
                "event could not be recorded. "
                "Investigate the audit ledger."
            )
        })

    return finish({
        "decision": "ALLOW",
        "tool_name": tool_name,
        "risk_score": result["risk_score"],
        "execution": execution_result,
        "executed": True
    })


@app.post("/security/inspect")
def inspect_action(request: ActionRequest):
    try:
        result = security_gateway.inspect(
            tool_name=request.tool_name,
            arguments=request.arguments,
            context=request.context.model_dump(),
            agent_id=request.agent_id
        )

        if result["decision"] == "APPROVAL":
            approval_record = approval_service.create_request(
                tool_name=request.tool_name,
                arguments=request.arguments,
                risk_score=result["risk_score"],
                reason=result["reason"],
                ai_analysis=result.get("ai_analysis"),
                policy_analysis=result.get("policy_analysis"),
                context=request.context.model_dump(),
                agent_id=request.agent_id
            )

            result["approval_request_id"] = approval_record

        return {
            "project": "AscSentinel",
            **result
        }

    except ValidationError as error:
        raise HTTPException(
            status_code=422,
            detail=error.errors()
        )

    except Exception:
        logging.exception("SECURITY INSPECTION FAILED")
        raise HTTPException(
            status_code=503,
            detail="Security inspection unavailable. Action must not proceed."
        )

@app.get("/approvals")
def get_approvals(status: str = None):
    return {
        "requests": approval_service.list_requests(status)
    }


@app.post("/approvals/archive")
def archive_approval_requests(
    request: ArchiveApprovalRequest
):
    try:
        if not request.request_ids and not request.archive_all_pending:
            raise HTTPException(
                status_code=400,
                detail="Select requests or choose archive all pending."
            )

        result = approval_service.archive_requests(
            request_ids=request.request_ids,
            archive_all_pending=request.archive_all_pending,
            reviewer=request.reviewer
        )

        return {
            "message": "Approval requests archived successfully",
            **result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        logging.exception("APPROVAL ARCHIVING FAILED")
        raise HTTPException(
            status_code=500,
            detail="Could not archive approval requests."
        )


@app.get("/approvals/{request_id}")
def get_approval_details(request_id: str):
    request = approval_service.get_request(request_id)

    if request is None:
        raise HTTPException(
            status_code=404,
            detail="Approval request not found"
        )

    return {
        "request": request,
        "history": approval_service.get_history(request_id)
    }


@app.post("/approvals/{request_id}/review")
def review_approval(
    request_id: str,
    review: ApprovalReview
):
    try:
        result = approval_service.review_request(
            request_id=request_id,
            decision=review.decision,
            reviewer=review.reviewer,
            note=review.note
        )

        return {
            "message": "Review recorded successfully",
            "request": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@app.post("/approvals/{request_id}/execute")
def execute_approved_action(request_id: str):
    try:
        result = execution_service.execute_approved_request(
            request_id
        )

        return {
            "message": "Execution process finished",
            **result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        logging.exception("EXECUTION SERVICE FAILED")
        raise HTTPException(
            status_code=500,
            detail="Execution service failed"
        )
