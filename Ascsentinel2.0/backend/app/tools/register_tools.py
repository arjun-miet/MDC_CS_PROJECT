
from app.tools.registry import tool_registry

from app.tools.schemas import (
    GetCustomerInput,
    SendEmailInput,
    UpdateCustomerInput,
    IssueRefundInput,
    GetTransactionInput,
    ExportCustomerDataInput,
    DeleteCustomerInput,
    ChangeUserRoleInput
)

from app.database.customers import get_customer

from app.database.enterprise import (
    update_customer,
    issue_refund,
    get_transaction,
    export_customer_data,
    delete_customer,
    change_user_role
)


def prepare_email(recipient, body):
    return {
        "status": "READY",
        "message": "Email prepared. No external email provider is connected.",
        "recipient": recipient,
        "body": body
    }


def register_all_tools():

    tools = [
        {
            "name": "get_customer",
            "category": "customer_management",
            "description": "Retrieve a customer record",
            "executor": get_customer,
            "input_schema": GetCustomerInput,
            "requires_approval": False,
            "risk_level": "LOW",
            "access_type": "READ"
        },
        {
            "name": "send_email",
            "category": "communication",
            "description": "Prepare an email for an external recipient",
            "executor": prepare_email,
            "input_schema": SendEmailInput,
            "requires_approval": True,
            "risk_level": "HIGH",
            "access_type": "WRITE"
        },
        {
            "name": "update_customer",
            "category": "customer_management",
            "description": "Update customer name or email",
            "executor": update_customer,
            "input_schema": UpdateCustomerInput,
            "requires_approval": True,
            "risk_level": "HIGH",
            "access_type": "WRITE"
        },
        {
            "name": "issue_refund",
            "category": "finance",
            "description": "Record a simulated customer refund",
            "executor": issue_refund,
            "input_schema": IssueRefundInput,
            "requires_approval": True,
            "risk_level": "CRITICAL",
            "access_type": "WRITE"
        },
        
        {
            "name": "get_transaction",
            "category": "finance",
            "description": (
                "Retrieve transaction and refund details. "
                "Use customer_id to find a customer's transactions, "
                "or transaction_id to retrieve one specific transaction."
            ),
            "executor": get_transaction,
            "input_schema": GetTransactionInput,
            "requires_approval": False,
            "risk_level": "MEDIUM",
            "access_type": "READ"
        },

        {
            "name": "export_customer_data",
            "category": "data_protection",
            "description": "Export a customer's profile and transactions",
            "executor": export_customer_data,
            "input_schema": ExportCustomerDataInput,
            "requires_approval": True,
            "risk_level": "CRITICAL",
            "access_type": "READ"
        },
        {
            "name": "delete_customer",
            "category": "customer_management",
            "description": "Soft-delete a customer account",
            "executor": delete_customer,
            "input_schema": DeleteCustomerInput,
            "requires_approval": True,
            "risk_level": "CRITICAL",
            "access_type": "WRITE"
        },
        {
            "name": "change_user_role",
            "category": "administration",
            "description": "Change an employee's access role",
            "executor": change_user_role,
            "input_schema": ChangeUserRoleInput,
            "requires_approval": True,
            "risk_level": "CRITICAL",
            "access_type": "WRITE"
        }
    ]

    for tool in tools:
        if tool_registry.get(tool["name"]) is None:
            tool_registry.register(**tool)
