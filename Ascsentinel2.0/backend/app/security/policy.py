
from app.security.schemas import (
    ActionRequest,
    SecurityResponse,
    SecurityDecision
)

from app.tools.registry import tool_registry


class SecurityPolicyEngine:

    SENSITIVITY_WEIGHTS = {
        "PUBLIC": 0,
        "INTERNAL": 5,
        "CONFIDENTIAL": 15,
        "RESTRICTED": 25,
        "UNKNOWN": 0
    }

    def __init__(
        self,
        registry=None,
        trusted_domains=None,
        requester_permissions=None
    ):
        self.registry = registry or tool_registry

        self.trusted_domains = {
            domain.lower().strip()
            for domain in (trusted_domains or [])
        }

        self.requester_permissions = requester_permissions or {}

    def evaluate(self, request: ActionRequest) -> SecurityResponse:

        tool = self.registry.get(request.tool_name)

        # Rule 1: Unknown tools are always blocked.
        if tool is None:
            return SecurityResponse(
                decision=SecurityDecision.BLOCK,
                risk_score=100,
                reason="Unregistered tool requested",
                tool_name=request.tool_name,
                risk_factors=["Unregistered tool"]
            )

        # Rule 2: Validate arguments.
        try:
            self.registry.validate_arguments(
                request.tool_name,
                request.arguments
            )
        except Exception:
            return SecurityResponse(
                decision=SecurityDecision.BLOCK,
                risk_score=100,
                reason="Tool argument validation failed",
                tool_name=request.tool_name,
                risk_factors=["Invalid tool arguments"]
            )

        risk_score = tool["risk_score"]
        risk_factors = []

        context = request.context
        arguments = request.arguments

        # Rule 3: Evaluate data sensitivity.
        sensitivity = context.data_sensitivity

        sensitivity_weight = self.SENSITIVITY_WEIGHTS[sensitivity]

        if sensitivity_weight > 0:
            risk_score += sensitivity_weight
            risk_factors.append(
                f"{sensitivity} data: +{sensitivity_weight}"
            )

        # Rule 4: Evaluate requester identity and permissions.
        requester_id = context.requester_id

        if requester_id != "system":
            if requester_id not in self.requester_permissions:
                risk_score += 10
                risk_factors.append(
                    "Requester identity is not verified: +10"
                )
            elif request.tool_name not in self.requester_permissions[requester_id]:
                return SecurityResponse(
                    decision=SecurityDecision.BLOCK,
                    risk_score=100,
                    reason="Requester is not authorized to use this tool",
                    tool_name=request.tool_name,
                    risk_factors=["Unauthorized tool access"]
                )

        # Rule 5: Evaluate destination.
        recipient = arguments.get("recipient")
        destination = context.destination or recipient

        if destination:
            if "@" in destination:
                domain = destination.rsplit("@", 1)[-1].lower().strip()

                if domain not in self.trusted_domains:
                    risk_score += 15
                    risk_factors.append(
                        "External or untrusted email destination: +15"
                    )

            elif destination.startswith(("http://", "https://")):
                risk_score += 15
                risk_factors.append(
                    "External web destination requires scrutiny: +15"
                )

        # Rule 6: Determine the security decision.
        risk_score = min(risk_score, 100)

        if tool["access_type"] == "WRITE" and not tool["requires_approval"]:
            return SecurityResponse(
                decision=SecurityDecision.BLOCK,
                risk_score=100,
                reason="Write operation without mandatory approval",
                tool_name=request.tool_name,
                risk_factors=["Unsafe tool configuration"]
            )

        if tool["requires_approval"]:
            return SecurityResponse(
                decision=SecurityDecision.APPROVAL,
                risk_score=risk_score,
                reason=(
                    "Human approval required. "
                    "Risk assessed using tool configuration and request context."
                ),
                tool_name=request.tool_name,
                requires_human_approval=True,
                risk_factors=risk_factors
            )

        return SecurityResponse(
            decision=SecurityDecision.ALLOW,
            risk_score=risk_score,
            reason=(
                "Read operation permitted under registered tool policy."
            ),
            tool_name=request.tool_name,
            risk_factors=risk_factors
        )
