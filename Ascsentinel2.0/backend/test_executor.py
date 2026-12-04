from app.tools.executor import execute_action


def test_get_existing_customer():
    result = execute_action(
        "get_customer",
        {"customer_id": "C999"}
    )

    assert result["status"] == "SUCCESS"
    assert result["data"]["customer_id"] == "C999"


def test_get_missing_customer():
    result = execute_action(
        "get_customer",
        {"customer_id": "UNKNOWN999"}
    )

    assert result["status"] == "NOT_FOUND"