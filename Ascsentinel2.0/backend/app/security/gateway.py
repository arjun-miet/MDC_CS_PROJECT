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

        validated = self.registry.validate_arguments(tool_name, arguments)
        clean_arguments = validated.model_dump()

        try:
            action_context = ActionContext.model_validate(context or {})
        except Exception:
            logging.exception("INVALID ACTION CONTEXT")
            return {
                "decision": SecurityDecision.BLOCK,
                "risk_score": 100,
                "reason": "Invalid action context",
                "tool_name": tool_name,
                "requires_human_approval": False,
                "risk_factors": ["Invalid security context"]
            }

        request = ActionRequest(
            tool_name=tool_name,
            arguments=clean_arguments,
            agent_id=agent_id,
            context=action_context
        )

        policy_result = self.policy_engine.evaluate(request)

        # Initialize analysis before attempting Gemini.
        ai_analysis = {
            "available": False,
            "reason": "Gemini analysis unavailable"
        }

        try:
            ai_result = self.ai_analyzer.analyze(
                tool_name=tool_name,
                arguments=clean_arguments
            )

            if hasattr(ai_result, "model_dump"):
                ai_analysis = ai_result.model_dump()
            elif hasattr(ai_result, "__dict__"):
                ai_analysis = vars(ai_result)
            else:
                raise ValueError("Invalid AI analysis response")

        except Exception:
            logging.exception("GEMINI SECURITY ANALYSIS UNAVAILABLE")

            if (
                tool["access_type"] == "READ"
                and tool["risk_level"] == "LOW"
                and not tool["requires_approval"]
                and policy_result.decision == SecurityDecision.ALLOW
            ):
                return {
                    "decision": SecurityDecision.ALLOW,
                    "risk_score": policy_result.risk_score,
                    "reason": "Low-risk read-only action allowed by deterministic policy. Gemini unavailable.",
                    "tool_name": tool_name,
                    "requires_human_approval": False,
                    "risk_factors": list(policy_result.risk_factors) + [
                        "Gemini unavailable; restricted fallback used"
                    ],
                    "ai_analysis": ai_analysis,
                    "policy_analysis": policy_result.model_dump()
                }

            return {
                "decision": SecurityDecision.BLOCK,
                "risk_score": 100,
                "reason": "AI security analysis unavailable. Failing closed.",
                "tool_name": tool_name,
                "requires_human_approval": False,
                "risk_factors": ["AI analysis failure"],
                "ai_analysis": ai_analysis,
                "policy_analysis": policy_result.model_dump()
            }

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
