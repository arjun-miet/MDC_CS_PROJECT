
from types import SimpleNamespace

import pytest

from app.security.gateway import SecurityGateway
from app.security.policy import SecurityPolicyEngine
from app.tools.registry import tool_registry
from app.tools.register_tools import register_all_tools


class FakeAIAnalyzer:
    def __init__(self, suspicious=False, score=10):
        self.suspicious = suspicious
        self.score = score

    def analyze(self, tool_name, arguments):
        return SimpleNamespace(
            is_suspicious=self.suspicious,
            risk_score=self.score,
            explanation="Test threat analysis",
            threats_detected=[]
        )


def make_gateway(analyzer=None):
    register_all_tools()

    return SecurityGateway(
        registry=tool_registry,
        policy_engine=SecurityPolicyEngine(),
        ai_analyzer=analyzer or FakeAIAnalyzer()
    )


def test_unknown_tool_is_blocked():
    gateway = make_gateway()

    result = gateway.inspect(
        "unknown_tool",
        {}
    )

    assert result["decision"] == "BLOCK"
    assert result["risk_score"] == 100


def test_suspicious_action_is_blocked():
    gateway = make_gateway(
        FakeAIAnalyzer(suspicious=True, score=95)
    )

    result = gateway.inspect(
        "get_customer",
        {"customer_id": "C999"}
    )

    assert result["decision"] == "BLOCK"


def test_safe_customer_lookup_is_allowed():
    gateway = make_gateway()

    result = gateway.inspect(
        "get_customer",
        {"customer_id": "C999"}
    )

    assert result["decision"] == "ALLOW"


def test_invalid_arguments_are_rejected():
    gateway = make_gateway()

    with pytest.raises(Exception):
        gateway.inspect(
            "get_customer",
            {"customer_id": ""}
        )
