
from typing import Callable, Any
from pydantic import BaseModel


class ToolRegistry:

    VALID_RISK_LEVELS = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
    VALID_ACCESS_TYPES = {"READ", "WRITE"}

    def __init__(self):
        self._tools = {}

    def register(
        self,
        name: str,
        category: str,
        description: str,
        executor: Callable,
        input_schema: type[BaseModel],
        requires_approval: bool = False,
        risk_level: str = "LOW",
        access_type: str = "READ"
    ):

        if name in self._tools:
            raise ValueError(f"Tool already registered: {name}")

        risk_level = risk_level.upper()
        access_type = access_type.upper()

        if risk_level not in self.VALID_RISK_LEVELS:
            raise ValueError("Invalid tool risk level")

        if access_type not in self.VALID_ACCESS_TYPES:
            raise ValueError("Invalid tool access type")

        if access_type == "WRITE" and not requires_approval:
            raise ValueError("Write tools must require human approval")

        if not isinstance(input_schema, type) or not issubclass(
            input_schema, BaseModel
        ):
            raise TypeError("input_schema must be a Pydantic model")

        if not callable(executor):
            raise TypeError("Tool executor must be callable")

        risk_scores = {
            "LOW": 10,
            "MEDIUM": 35,
            "HIGH": 65,
            "CRITICAL": 90
        }

        self._tools[name] = {
            "name": name,
            "category": category,
            "description": description,
            "executor": executor,
            "input_schema": input_schema,
            "requires_approval": requires_approval,
            "risk_level": risk_level,
            "risk_score": risk_scores[risk_level],
            "access_type": access_type
        }

    def get(self, name: str):
        return self._tools.get(name)

    def list_tools(self):
        return [
            {
                "name": tool["name"],
                "category": tool["category"],
                "description": tool["description"],
                "requires_approval": tool["requires_approval"],
                "risk_level": tool["risk_level"],
                "risk_score": tool["risk_score"],
                "access_type": tool["access_type"]
            }
            for tool in self._tools.values()
        ]

    def validate_arguments(self, name: str, arguments: dict[str, Any]):
        tool = self.get(name)

        if tool is None:
            raise ValueError(f"Unknown tool: {name}")

        return tool["input_schema"].model_validate(arguments)


tool_registry = ToolRegistry()
