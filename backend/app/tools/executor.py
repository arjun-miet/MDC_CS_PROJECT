from app.database.customers import get_customer


def execute_action(tool_name, arguments):
    if tool_name == "get_customer":
        customer_id = arguments.get("customer_id")

        customer = get_customer(customer_id)

        if customer is None:
            return {
                "status": "NOT_FOUND",
                "message": "Customer does not exist"
            }

        return {
            "status": "SUCCESS",
            "data": customer
        }

    return {
        "status": "ERROR",
        "message": "Unsupported tool"
    }


def execute_registered_tool(registry, tool_name, arguments):
    # 1. Confirm that the tool is registered
    tool = registry.get(tool_name)

    if tool is None:
        raise ValueError("Unregistered tool cannot execute")

    # 2. Validate arguments again before execution
    validated = registry.validate_arguments(
        tool_name,
        arguments
    )

    clean_arguments = validated.model_dump()

    # 3. Execute the registered function
    result = tool["executor"](**clean_arguments)

    return {
        "status": "SUCCESS",
        "tool_name": tool_name,
        "result": result
    }
