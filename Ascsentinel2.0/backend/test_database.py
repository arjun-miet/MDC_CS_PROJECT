
from uuid import uuid4

from app.database.db import initialize_database
from app.database.customers import add_customer, get_customer


def test_customer_database():
    initialize_database()

    customer_id = f"TEST_{uuid4().hex[:10]}"

    result = add_customer(
        customer_id,
        "Test Customer",
        "test@example.com"
    )

    assert result["status"] == "SUCCESS"

    customer = get_customer(customer_id)

    assert customer is not None
    assert customer["name"] == "Test Customer"
    assert customer["email"] == "test@example.com"


def test_missing_customer():
    customer = get_customer("UNKNOWN999")
    assert customer is None
