
import sqlite3
from uuid import uuid4

import pytest

from app.database.db import initialize_database
from app.security.approval_service import approval_service
from app.audit.integrity import verify_audit_chain


def create_test_event():
    initialize_database()

    request = approval_service.create_request(
        tool_name="get_customer",
        arguments={"customer_id": "C999"},
        risk_score=10,
        reason="Audit integrity test",
        agent_id=f"audit-test-{uuid4().hex[:8]}"
    )

    events = approval_service.get_history(
        request["request_id"]
    )

    return events[0]["id"]


def test_audit_chain_verification():
    create_test_event()

    result = verify_audit_chain()

    assert result["valid"] is True
    assert result["verified_events"] > 0


def test_audit_event_cannot_be_modified():
    event_id = create_test_event()

    from app.database.db import get_connection

    connection = get_connection()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                UPDATE approval_events
                SET details = 'TAMPERED'
                WHERE id = ?
                """,
                (event_id,)
            )
    finally:
        connection.close()


def test_audit_event_cannot_be_deleted():
    event_id = create_test_event()

    from app.database.db import get_connection

    connection = get_connection()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                DELETE FROM approval_events
                WHERE id = ?
                """,
                (event_id,)
            )
    finally:
        connection.close()
