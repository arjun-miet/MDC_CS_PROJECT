
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class SecurityDecision(str, Enum):
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    APPROVAL = "APPROVAL"


class ActionRequest(BaseModel):
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    agent_id: str = "ascsentinel-agent"


class SecurityResponse(BaseModel):
    decision: SecurityDecision
    risk_score: int
    reason: str
    tool_name: str
    requires_human_approval: bool = False
