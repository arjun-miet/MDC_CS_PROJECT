import logging
from app.security.schemas import (
    ActionRequest,
    SecurityDecision,
    ActionContext
)


class SecurityGateway:

    def __init__(self, registry, policy_engine, ai_analyzer):
        self.registry = registry
        self.policy_engine = policy_engine
        self.ai_analyzer = ai_analyzer

    def inspect(
        self,
        tool_name: str,
        arguments: dict,
        context: dict | None = None,
        agent_id: str = "ascsentinel-agent"
    ):

        # 1. Check registered tool.
        tool = self.registry.get(tool_name)

        if tool is None:
            return {
                "decision": SecurityDecision.BLOCK,
                "risk_score": 100,
                "reason": "Unknown or unregistered tool",
                "tool_name": tool_name,
                "requires_human_approval": False,
                "risk_factors": ["Unregistered tool"]
            }

        # 2. Validate arguments.
        # Invalid arguments raise an exception, preserving existing API behavior.
        validated = self.registry.validate_arguments(
            tool_name,
            arguments
        )

        clean_arguments = validated.model_dump()

        # 3. Validate context.
        try:
            action_context = ActionContext.model_validate(context or {})
        except Exception:
            logging.exception("GEMINI SECURITY ANALYSIS FAILED")

            return {
                "decision": SecurityDecision.BLOCK,
                "risk_score": 100,
                "reason": "Invalid action context",
                "tool_name": tool_name,
                "requires_human_approval": False,
                "risk_factors": ["Invalid security context"]
            }

        # 4. Create complete action request.
        request = ActionRequest(
            tool_name=tool_name,
            arguments=clean_arguments,
            agent_id=agent_id,
            context=action_context
        )

        # 5. Run deterministic contextual policy.
        policy_result = self.policy_engine.evaluate(request)

        # 6. Run Gemini threat analysis.
        try:
            ai_result = self.ai_analyzer.analyze(
                tool_name=tool_name,
                arguments=clean_arguments
            )
        except Exception:
            return {
                "decision": SecurityDecision.BLOCK,
                "risk_score": 100,
                "reason": "AI security analysis unavailable. Failing closed.",
                "tool_name": tool_name,
                "requires_human_approval": False,
                "risk_factors": ["AI analysis failure"],
                "policy_analysis": policy_result.model_dump()
            }

        # Support both Pydantic models and simple test objects.
        if hasattr(ai_result, "model_dump"):
            ai_analysis = ai_result.model_dump()
        elif hasattr(ai_result, "__dict__"):
            ai_analysis = vars(ai_result)
        else:
            ai_analysis = str(ai_result)

        # 7. Combine decisions.
        if (
            policy_result.decision == SecurityDecision.BLOCK
            or ai_result.is_suspicious
        ):
            decision = SecurityDecision.BLOCK
            reason = "Security threat detected. " + ai_result.explanation
            approval_required = False

        elif policy_result.decision == SecurityDecision.APPROVAL:
            decision = SecurityDecision.APPROVAL
            reason = policy_result.reason
            approval_required = True

        else:
            decision = SecurityDecision.ALLOW
            reason = policy_result.reason
            approval_required = False

        # 8. Return complete inspection result.
        return {
            "decision": decision,
            "risk_score": max(
                policy_result.risk_score,
                ai_result.risk_score
            ),
            "reason": reason,
            "tool_name": tool_name,
            "requires_human_approval": approval_required,
            "risk_factors": policy_result.risk_factors,
            "ai_analysis": ai_analysis,
            "policy_analysis": policy_result.model_dump()
        }
