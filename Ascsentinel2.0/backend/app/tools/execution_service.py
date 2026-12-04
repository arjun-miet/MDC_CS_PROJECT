
import json
import hmac

from datetime import datetime, timezone

from app.database.db import (
    get_connection,
    append_approval_event
)

from app.tools.executor import execute_registered_tool
from app.security.schemas import ActionRequest, SecurityDecision
from app.security.approval_service import calculate_action_hash


class ExecutionService:

    def __init__(self, registry, policy_engine, ai_analyzer):
        self.registry = registry
        self.policy_engine = policy_engine
        self.ai_analyzer = ai_analyzer

    def execute_approved_request(self, request_id):

        connection = get_connection()

        # 1. Claim the request atomically
        try:
            connection.execute("BEGIN IMMEDIATE")

            request = connection.execute("""
                SELECT *
                FROM approval_requests
                WHERE request_id = ?
            """, (request_id,)).fetchone()

            if request is None:
                raise ValueError("Approval request not found")

            if (
                request["expires_at"]
                and request["expires_at"] <= datetime.now(
                    timezone.utc
                ).strftime("%Y-%m-%d %H:%M:%S")
            ):
                if request["status"] == "APPROVED":
                    connection.execute("""
                        UPDATE approval_requests
                        SET status = 'EXPIRED',
                            updated_at = CURRENT_TIMESTAMP,
                            version = version + 1
                        WHERE request_id = ?
                          AND status = 'APPROVED'
                    """, (request_id,))

                    append_approval_event(
                        connection,
                        request_id,
                        "REQUEST_EXPIRED",
                        "SYSTEM",
                        "Approval expired before execution"
                    )

                    connection.commit()

                raise ValueError("Approval request has expired")

            if request["status"] != "APPROVED":
                raise ValueError("Request has not been approved")

            if request["execution_status"] != "NOT_STARTED":
                raise ValueError(
                    "Request has already been executed or claimed"
                )

            cursor = connection.execute("""
                UPDATE approval_requests
                SET execution_status = 'EXECUTING',
                    updated_at = CURRENT_TIMESTAMP,
                    version = version + 1
                WHERE request_id = ?
                  AND execution_status = 'NOT_STARTED'
            """, (request_id,))

            if cursor.rowcount != 1:
                raise ValueError("Execution claim conflict")

            append_approval_event(
                connection,
                request_id,
                "EXECUTION_STARTED",
                "SYSTEM",
                "Approved action claimed for execution"
            )

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

        # 2. Verify integrity, revalidate and execute
        integrity_failed = False

        try:
            tool_name = request["tool_name"]

            arguments = json.loads(request["arguments"])
            context = json.loads(request["context"] or "{}")
            agent_id = request["agent_id"]

            stored_hash = request["action_hash"]
            approved_hash = request["approved_action_hash"]

            if not stored_hash or not approved_hash:
                integrity_failed = True
                raise ValueError(
                    "Action has no valid approval fingerprint"
                )

            current_hash = calculate_action_hash(
                tool_name,
                arguments,
                context,
                agent_id
            )

            if not hmac.compare_digest(
                stored_hash,
                current_hash
            ):
                integrity_failed = True
                raise ValueError(
                    "Action integrity verification failed: "
                    "stored action was modified"
                )

            if not hmac.compare_digest(
                approved_hash,
                current_hash
            ):
                integrity_failed = True
                raise ValueError(
                    "Action integrity verification failed: "
                    "action does not match human approval"
                )

            # Validate registered tool
            tool = self.registry.get(tool_name)

            if tool is None:
                raise ValueError("Tool is no longer registered")

            validated = self.registry.validate_arguments(
                tool_name,
                arguments
            )

            clean_arguments = validated.model_dump()

            # Reconstruct the original security context
            action = ActionRequest(
                tool_name=tool_name,
                arguments=clean_arguments,
                context=context,
                agent_id=agent_id
            )

            # Re-evaluate deterministic policy
            policy_result = self.policy_engine.evaluate(action)

            if policy_result.decision == SecurityDecision.BLOCK:
                raise ValueError(
                    "Execution blocked by updated security policy"
                )

            # Run fresh AI threat analysis
            ai_result = self.ai_analyzer.analyze(
                tool_name=tool_name,
                arguments=clean_arguments
            )

            if ai_result.is_suspicious:
                raise ValueError(
                    "Execution blocked by renewed AI threat analysis"
                )

            # Execute only after all security checks pass
            result = execute_registered_tool(
                self.registry,
                tool_name,
                clean_arguments
            )

            execution_status = "COMPLETED"
            event_type = "EXECUTION_COMPLETED"

        except Exception as error:

            result = {
                "status": "FAILED",
                "message": str(error)
            }

            execution_status = "FAILED"
            event_type = "EXECUTION_FAILED"

        # 3. Save result and audit events
        connection = get_connection()

        try:
            connection.execute("BEGIN IMMEDIATE")

            cursor = connection.execute("""
                UPDATE approval_requests
                SET execution_status = ?,
                    execution_result = ?,
                    executed_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP,
                    version = version + 1
                WHERE request_id = ?
                  AND execution_status = 'EXECUTING'
            """, (
                execution_status,
                json.dumps(result, default=str),
                request_id
            ))

            if cursor.rowcount != 1:
                raise ValueError(
                    "Execution status update conflict"
                )

            if integrity_failed:
                append_approval_event(
                    connection,
                    request_id,
                    "INTEGRITY_VERIFICATION_FAILED",
                    "SYSTEM",
                    result["message"]
                )

            append_approval_event(
                connection,
                request_id,
                event_type,
                "SYSTEM",
                json.dumps(result, default=str)
            )

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

        return {
            "request_id": request_id,
            "execution_status": execution_status,
            "result": result
        }
