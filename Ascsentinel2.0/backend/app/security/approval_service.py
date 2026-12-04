
import json
import uuid
import hashlib
import hmac

from datetime import datetime, timedelta, timezone

from app.database.db import (
    get_connection,
    append_approval_event
)


def calculate_action_hash(
    tool_name,
    arguments,
    context,
    agent_id
):
    action_data = {
        "tool_name": tool_name,
        "arguments": arguments,
        "context": context,
        "agent_id": agent_id
    }

    canonical_data = json.dumps(
        action_data,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        canonical_data.encode("utf-8")
    ).hexdigest()


class ApprovalService:

    def create_request(
        self,
        tool_name,
        arguments,
        risk_score,
        reason,
        ai_analysis=None,
        policy_analysis=None,
        context=None,
        agent_id="ascsentinel-agent"
    ):
        request_id = str(uuid.uuid4())

        context = context or {}

        action_hash = calculate_action_hash(
            tool_name,
            arguments,
            context,
            agent_id
        )

        now = datetime.now(timezone.utc)

        expires_at = (
            now + timedelta(minutes=30)
        ).strftime("%Y-%m-%d %H:%M:%S")

        connection = get_connection()

        try:
            connection.execute("BEGIN IMMEDIATE")

            connection.execute("""
                INSERT INTO approval_requests (
                    request_id,
                    tool_name,
                    arguments,
                    risk_score,
                    reason,
                    ai_analysis,
                    policy_analysis,
                    context,
                    agent_id,
                    action_hash,
                    status,
                    execution_status,
                    expires_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                        'PENDING', 'NOT_STARTED', ?)
            """, (
                request_id,
                tool_name,
                json.dumps(arguments, sort_keys=True),
                risk_score,
                reason,
                json.dumps(ai_analysis) if ai_analysis else None,
                json.dumps(policy_analysis) if policy_analysis else None,
                json.dumps(context, sort_keys=True),
                agent_id,
                action_hash,
                expires_at
            ))

            append_approval_event(
                connection,
                request_id,
                "REQUEST_CREATED",
                "SYSTEM",
                f"Approval request created. Action hash: {action_hash}"
            )

            connection.commit()

            return self.get_request(request_id)

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    
    def list_requests(self, status=None, include_archived=False):
        connection = get_connection()

        try:
            query = """
                SELECT *
                FROM approval_requests
                WHERE 1=1
            """

            parameters = []

            if status:
                query += " AND status = ?"
                parameters.append(status.upper())

            if not include_archived:
                query += " AND archived_at IS NULL"

            query += " ORDER BY created_at DESC"

            rows = connection.execute(
                query,
                parameters
            ).fetchall()

            return [dict(row) for row in rows]

        finally:
            connection.close()


    def archive_requests(
        self,
        request_ids=None,
        archive_all_pending=False,
        reviewer="Admin Reviewer"
    ):
        connection = get_connection()

        try:
            connection.execute("BEGIN IMMEDIATE")

            if archive_all_pending:
                rows = connection.execute("""
                    SELECT request_id
                    FROM approval_requests
                    WHERE status = 'PENDING'
                    AND archived_at IS NULL
                """).fetchall()

            else:
                request_ids = list(dict.fromkeys(request_ids or []))

                if not request_ids:
                    raise ValueError(
                        "Select at least one request to archive"
                    )

                placeholders = ",".join(
                    "?" for _ in request_ids
                )

                rows = connection.execute(
                    f"""
                    SELECT request_id
                    FROM approval_requests
                    WHERE request_id IN ({placeholders})
                    AND archived_at IS NULL
                    """,
                    request_ids
                ).fetchall()

            archived_ids = [
                row["request_id"] for row in rows
            ]

            for request_id in archived_ids:

                connection.execute("""
                    UPDATE approval_requests
                    SET archived_at = CURRENT_TIMESTAMP,
                        updated_at = CURRENT_TIMESTAMP,
                        version = version + 1
                    WHERE request_id = ?
                """, (request_id,))

                append_approval_event(
                    connection,
                    request_id,
                    "REQUEST_ARCHIVED",
                    reviewer,
                    "Approval request archived from dashboard"
                )

            connection.commit()

            return {
                "archived_count": len(archived_ids),
                "archived_request_ids": archived_ids
            }

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()


    def get_request(self, request_id):
        connection = get_connection()

        try:
            row = connection.execute("""
                SELECT *
                FROM approval_requests
                WHERE request_id = ?
            """, (request_id,)).fetchone()

            return dict(row) if row else None

        finally:
            connection.close()

    def get_history(self, request_id):
        connection = get_connection()

        try:
            rows = connection.execute("""
                SELECT *
                FROM approval_events
                WHERE request_id = ?
                ORDER BY id ASC
            """, (request_id,)).fetchall()

            return [dict(row) for row in rows]

        finally:
            connection.close()

    def review_request(
        self,
        request_id,
        decision,
        reviewer,
        note=""
    ):
        decision = decision.upper()

        if decision not in ("APPROVED", "REJECTED"):
            raise ValueError(
                "Decision must be APPROVED or REJECTED"
            )

        connection = get_connection()

        try:
            connection.execute("BEGIN IMMEDIATE")

            request = connection.execute("""
                SELECT
                    status,
                    expires_at,
                    tool_name,
                    arguments,
                    context,
                    agent_id,
                    action_hash
                FROM approval_requests
                WHERE request_id = ?
            """, (request_id,)).fetchone()

            if request is None:
                raise ValueError("Approval request not found")

            if request["status"] != "PENDING":
                raise ValueError(
                    "Only pending requests can be reviewed"
                )

            if not request["action_hash"]:
                raise ValueError(
                    "Legacy request has no integrity fingerprint. "
                    "Submit a new approval request."
                )

            stored_arguments = json.loads(
                request["arguments"]
            )

            stored_context = json.loads(
                request["context"] or "{}"
            )

            current_hash = calculate_action_hash(
                request["tool_name"],
                stored_arguments,
                stored_context,
                request["agent_id"]
            )

            if not hmac.compare_digest(
                request["action_hash"],
                current_hash
            ):
                append_approval_event(
                    connection,
                    request_id,
                    "INTEGRITY_VERIFICATION_FAILED",
                    "SYSTEM",
                    "Action fingerprint mismatch during review"
                )

                connection.commit()

                raise ValueError(
                    "Action integrity verification failed"
                )

            current_time = datetime.now(
                timezone.utc
            ).strftime("%Y-%m-%d %H:%M:%S")

            if (
                request["expires_at"]
                and request["expires_at"] <= current_time
            ):
                connection.execute("""
                    UPDATE approval_requests
                    SET status = 'EXPIRED',
                        updated_at = CURRENT_TIMESTAMP,
                        version = version + 1
                    WHERE request_id = ?
                """, (request_id,))

                append_approval_event(
                    connection,
                    request_id,
                    "REQUEST_EXPIRED",
                    "SYSTEM",
                    "Approval request expired before review"
                )

                connection.commit()

                raise ValueError(
                    "Approval request has expired"
                )

            approved_hash = (
                request["action_hash"]
                if decision == "APPROVED"
                else None
            )

            connection.execute("""
                UPDATE approval_requests
                SET status = ?,
                    reviewed_by = ?,
                    review_note = ?,
                    approved_action_hash = ?,
                    reviewed_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP,
                    version = version + 1
                WHERE request_id = ?
            """, (
                decision,
                reviewer,
                note,
                approved_hash,
                request_id
            ))

            append_approval_event(
                connection,
                request_id,
                decision,
                reviewer,
                f"{note} | Approved action hash: {approved_hash}"
            )

            connection.commit()

            return self.get_request(request_id)

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()


approval_service = ApprovalService()
