
from app.database.db import get_connection


def update_customer(customer_id, name=None, email=None):
    connection = get_connection()

    try:
        customer = connection.execute(
            "SELECT customer_id FROM customers WHERE customer_id = ?",
            (customer_id,)
        ).fetchone()

        if customer is None:
            return {"status": "FAILED", "message": "Customer not found"}

        if name is not None:
            connection.execute(
                "UPDATE customers SET name = ? WHERE customer_id = ?",
                (name, customer_id)
            )

        if email is not None:
            connection.execute(
                "UPDATE customers SET email = ? WHERE customer_id = ?",
                (email, customer_id)
            )

        connection.commit()

        return {
            "status": "SUCCESS",
            "message": "Customer updated successfully",
            "customer_id": customer_id
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def issue_refund(transaction_id, amount):
    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        transaction = connection.execute(
            """
            SELECT transaction_id, amount, refunded_amount, status
            FROM transactions
            WHERE transaction_id = ?
            """,
            (transaction_id,)
        ).fetchone()

        if transaction is None:
            return {"status": "FAILED", "message": "Transaction not found"}

        remaining = transaction["amount"] - transaction["refunded_amount"]

        if amount <= 0 or amount > remaining:
            return {
                "status": "FAILED",
                "message": "Refund exceeds the remaining refundable amount",
                "remaining_refundable": remaining
            }

        new_refunded_amount = transaction["refunded_amount"] + amount

        new_status = (
            "REFUNDED"
            if new_refunded_amount >= transaction["amount"]
            else "PARTIALLY_REFUNDED"
        )

        connection.execute(
            """
            UPDATE transactions
            SET refunded_amount = ?, status = ?
            WHERE transaction_id = ?
            """,
            (new_refunded_amount, new_status, transaction_id)
        )

        connection.commit()

        return {
            "status": "SUCCESS",
            "message": "Simulated refund recorded",
            "transaction_id": transaction_id,
            "refund_amount": amount,
            "total_refunded": new_refunded_amount,
            "transaction_status": new_status
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



def get_transaction(transaction_id=None, customer_id=None):
    connection = get_connection()

    try:
        if transaction_id:
            transaction = connection.execute(
                """
                SELECT transaction_id, customer_id, amount,
                       refunded_amount, status, created_at
                FROM transactions
                WHERE transaction_id = ?
                """,
                (transaction_id,)
            ).fetchone()

            return dict(transaction) if transaction else None

        if customer_id:
            transactions = connection.execute(
                """
                SELECT transaction_id, customer_id, amount,
                       refunded_amount, status, created_at
                FROM transactions
                WHERE customer_id = ?
                ORDER BY created_at DESC
                """,
                (customer_id,)
            ).fetchall()

            return [dict(transaction) for transaction in transactions]

        raise ValueError(
            "Either transaction_id or customer_id is required."
        )

    finally:
        connection.close()



def export_customer_data(customer_id):
    connection = get_connection()

    try:
        customer = connection.execute(
            """
            SELECT customer_id, name, email, account_status, created_at
            FROM customers
            WHERE customer_id = ?
            """,
            (customer_id,)
        ).fetchone()

        if customer is None:
            return {"status": "FAILED", "message": "Customer not found"}

        transactions = connection.execute(
            """
            SELECT transaction_id, amount, refunded_amount,
                   status, created_at
            FROM transactions
            WHERE customer_id = ?
            """,
            (customer_id,)
        ).fetchall()

        return {
            "status": "SUCCESS",
            "customer": dict(customer),
            "transactions": [dict(row) for row in transactions]
        }

    finally:
        connection.close()


def delete_customer(customer_id, reason):
    connection = get_connection()

    try:
        customer = connection.execute(
            "SELECT customer_id FROM customers WHERE customer_id = ?",
            (customer_id,)
        ).fetchone()

        if customer is None:
            return {"status": "FAILED", "message": "Customer not found"}

        # Soft deletion preserves transaction history.
        connection.execute(
            """
            UPDATE customers
            SET account_status = 'Deleted'
            WHERE customer_id = ?
            """,
            (customer_id,)
        )

        connection.commit()

        return {
            "status": "SUCCESS",
            "message": "Customer marked as deleted",
            "customer_id": customer_id,
            "reason": reason,
            "deletion_type": "SOFT_DELETE"
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def change_user_role(employee_id, new_role):
    connection = get_connection()

    try:
        employee = connection.execute(
            "SELECT employee_id FROM employees WHERE employee_id = ?",
            (employee_id,)
        ).fetchone()

        if employee is None:
            return {"status": "FAILED", "message": "Employee not found"}

        connection.execute(
            """
            UPDATE employees
            SET role = ?
            WHERE employee_id = ?
            """,
            (new_role, employee_id)
        )

        connection.commit()

        return {
            "status": "SUCCESS",
            "message": "Employee role updated",
            "employee_id": employee_id,
            "new_role": new_role
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
