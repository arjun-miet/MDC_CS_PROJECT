
import json
from uuid import uuid4

import pytest

from app.database.db import initialize_database, get_connection
from app.security.approval_service import approval_service
from app.tools.execution_service import ExecutionService
from app.security.policy import SecurityPolicyEngine
from app.tools.registry import tool_registry
from app.tools.register_tools import register_all_tools


class FakeAIAnalyzer:
    def analyze(self, tool_name, arguments):
        class Result:
            is_suspicious = False
            risk_score = 0
            explanation = "Safe test action"
            threats_detected = []

        return Result()


def create_test_request():
    initialize_database()
    register_all_tools()

    return approval_service.create_request(
        tool_name="get_customer",
        arguments={"customer_id": "C999"},
        risk_score=10,
        reason="Integrity test",
        context={"requester_id": "test_user"},
        agent_id=f"test-agent-{uuid4().hex[:8]}"
    )


def tamper_with_arguments(request_id):
    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE approval_requests
            SET arguments = ?
            WHERE request_id = ?
            """,
            (
                json.dumps({"customer_id": "TAMPERED"}),
                request_id
            )
        )
        connection.commit()
    finally:
        connection.close()


def test_tampering_before_approval_is_rejected():
    request = create_test_request()
    request_id = request["request_id"]

    tamper_with_arguments(request_id)

    with pytest.raises(ValueError, match="integrity"):
        approval_service.review_request(
            request_id,
            "APPROVED",
            "security_admin",
            "Integrity test"
        )

    events = approval_service.get_history(request_id)

    assert any(
        event["event_type"] == "INTEGRITY_VERIFICATION_FAILED"
        for event in events
    )


def test_tampering_after_approval_prevents_execution():
    request = create_test_request()
    request_id = request["request_id"]

    approval_service.review_request(
        request_id,
        "APPROVED",
        "security_admin",
        "Approved for test"
    )

    tamper_with_arguments(request_id)

    service = ExecutionService(
        registry=tool_registry,
        policy_engine=SecurityPolicyEngine(),
        ai_analyzer=FakeAIAnalyzer()
    )

    result = service.execute_approved_request(request_id)

    assert result["execution_status"] == "FAILED"
    assert "integrity" in result["result"]["message"].lower()

    events = approval_service.get_history(request_id)

    assert any(
        event["event_type"] == "INTEGRITY_VERIFICATION_FAILED"
        for event in events
    )
