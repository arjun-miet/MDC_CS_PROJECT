
from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field, ConfigDict


class SecurityDecision(str, Enum):
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    APPROVAL = "APPROVAL"


class ActionContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requester_id: str = Field(default="system", min_length=1, max_length=100)
    session_id: str = Field(default="default", min_length=1, max_length=100)

    destination: str | None = Field(default=None, max_length=500)

    data_sensitivity: Literal[
        "PUBLIC",
        "INTERNAL",
        "CONFIDENTIAL",
        "RESTRICTED",
        "UNKNOWN"
    ] = "UNKNOWN"

    resource_type: str | None = Field(default=None, max_length=100)
    resource_id: str | None = Field(default=None, max_length=100)


class ActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: str = Field(min_length=1, max_length=100)
    arguments: dict[str, Any] = Field(default_factory=dict)
    agent_id: str = "ascsentinel-agent"
    context: ActionContext = Field(default_factory=ActionContext)


class SecurityResponse(BaseModel):
    decision: SecurityDecision
    risk_score: int = Field(ge=0, le=100)
    reason: str
    tool_name: str
    requires_human_approval: bool = False
    risk_factors: list[str] = Field(default_factory=list)
