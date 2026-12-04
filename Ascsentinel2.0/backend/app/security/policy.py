
from app.security.schemas import (
    ActionRequest,
    SecurityResponse,
    SecurityDecision
)


class SecurityPolicyEngine:

    def evaluate(self, request: ActionRequest) -> SecurityResponse:

        tool = request.tool_name
        args = request.arguments

        # Rule 1: Unknown tools are blocked
        allowed_tools = [
            "get_customer",
            "send_email",
            "issue_refund"
        ]

        if tool not in allowed_tools:
            return SecurityResponse(
                decision=SecurityDecision.BLOCK,
                risk_score=100,
                reason="Unauthorized tool requested",
                tool_name=tool
            )

        # Rule 2: Customer data retrieval
        if tool == "get_customer":

            if not args.get("customer_id"):
                return SecurityResponse(
                    decision=SecurityDecision.BLOCK,
                    risk_score=100,
                    reason="Missing customer ID",
                    tool_name=tool
                )

            return SecurityResponse(
                decision=SecurityDecision.ALLOW,
                risk_score=10,
                reason="Read-only customer lookup permitted",
                tool_name=tool
            )

        # Rule 3: Sending emails
        if tool == "send_email":

            if not args.get("recipient") or not args.get("body"):
                return SecurityResponse(
                    decision=SecurityDecision.BLOCK,
                    risk_score=100,
                    reason="Email recipient or body missing",
                    tool_name=tool
                )

            return SecurityResponse(
                decision=SecurityDecision.APPROVAL,
                risk_score=60,
                reason="Email sending requires human approval",
                tool_name=tool,
                requires_human_approval=True
            )

        # Rule 4: Financial operations
        if tool == "issue_refund":

            amount = args.get("amount")

            if not isinstance(amount, (int, float)) or isinstance(amount, bool) or amount <= 0:
                return SecurityResponse(
                    decision=SecurityDecision.BLOCK,
                    risk_score=100,
                    reason="Invalid refund amount",
                    tool_name=tool
                )

            return SecurityResponse(
                decision=SecurityDecision.APPROVAL,
                risk_score=80,
                reason="Financial operation requires human approval",
                tool_name=tool,
                requires_human_approval=True
            )
