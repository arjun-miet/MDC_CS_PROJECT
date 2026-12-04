
from app.database.db import get_connection


def add_customer(customer_id, name, email):

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO customers
            (customer_id, name, email)
            VALUES (?, ?, ?)
            """,
            (customer_id, name, email)
        )

        connection.commit()

        return {
            "status": "SUCCESS",
            "message": "Customer added successfully"
        }

    except Exception:
        return {
            "status": "FAILED",
            "message": "Customer could not be added"
        }

    finally:
        connection.close()


def get_customer(customer_id):

    connection = get_connection()

    try:
        customer = connection.execute(
            """
            SELECT customer_id, name, email, account_status
            FROM customers
            WHERE customer_id = ?
            """,
            (customer_id,)
        ).fetchone()

        if customer is None:
            return None

        return dict(customer)

    finally:
        connection.close()
