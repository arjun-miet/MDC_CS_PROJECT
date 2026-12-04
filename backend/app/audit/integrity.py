
from app.database.db import (
    get_connection,
    calculate_event_hash,
    GENESIS_HASH
)


def verify_audit_chain():

    connection = get_connection()

    try:
        ledgers = {
            "approval_events": {
                "fields": [
                    "id",
                    "request_id",
                    "event_type",
                    "actor",
                    "details",
                    "created_at"
                ]
            },
            "agent_events": {
                "fields": [
                    "id",
                    "event_type",
                    "actor",
                    "details",
                    "created_at"
                ]
            }
        }

        results = {}
        total_verified = 0

        for table, config in ledgers.items():

            events = connection.execute(
                f"SELECT * FROM {table} ORDER BY id ASC"
            ).fetchall()

            previous_hash = GENESIS_HASH
            verified_count = 0

            for event in events:

                event_data = {
                    field: event[field]
                    for field in config["fields"]
                }

                event_data["details"] = (
                    event_data["details"] or ""
                )
                event_data["previous_hash"] = previous_hash

                if event["previous_hash"] != previous_hash:
                    return {
                        "valid": False,
                        "ledger": table,
                        "verified_events": total_verified + verified_count,
                        "failed_event_id": event["id"],
                        "reason": "Previous hash mismatch"
                    }

                calculated_hash = calculate_event_hash(
                    event_data
                )

                if event["event_hash"] != calculated_hash:
                    return {
                        "valid": False,
                        "ledger": table,
                        "verified_events": total_verified + verified_count,
                        "failed_event_id": event["id"],
                        "reason": "Event hash mismatch"
                    }

                previous_hash = event["event_hash"]
                verified_count += 1

            results[table] = {
                "valid": True,
                "verified_events": verified_count
            }

            total_verified += verified_count

        return {
            "valid": True,
            "verified_events": total_verified,
            "ledgers": results,
            "message": "Both audit chains verified successfully"
        }

    finally:
        connection.close()
