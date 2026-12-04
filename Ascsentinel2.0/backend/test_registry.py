
import pytest

from app.tools.registry import tool_registry
from app.tools.register_tools import register_all_tools
from app.tools.schemas import GetCustomerInput


def test_tool_registration():
    register_all_tools()

    tool = tool_registry.get("get_customer")

    assert tool is not None
    assert tool["category"] == "customer_management"


def test_valid_arguments():
    register_all_tools()

    result = tool_registry.validate_arguments(
        "get_customer",
        {"customer_id": "C999"}
    )

    assert isinstance(result, GetCustomerInput)


def test_invalid_arguments():
    register_all_tools()

    with pytest.raises(Exception):
        tool_registry.validate_arguments(
            "get_customer",
            {"customer_id": ""}
        )


def test_unknown_tool():
    with pytest.raises(ValueError):
        tool_registry.validate_arguments(
            "unknown_tool",
            {}
        )
