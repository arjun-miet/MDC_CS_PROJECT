
import sqlite3
import uuid
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


DATABASE_PATH = (
    Path(__file__).resolve().parents[3] / "ascsentinel.db"
)

GENESIS_HASH = "0" * 64


def calculate_event_hash(event_data):
    canonical_data = json.dumps(
        event_data,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        canonical_data.encode("utf-8")
    ).hexdigest()


def append_approval_event(
    connection,
    request_id,
    event_type,
    actor="SYSTEM",
    details=""
):
    # Ensure this operation has a write lock.
    started_transaction = False

    if not connection.in_transaction:
        connection.execute("BEGIN IMMEDIATE")
        started_transaction = True

    try:
        previous = connection.execute("""
            SELECT event_hash
            FROM approval_events
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()

        previous_hash = (
            previous["event_hash"]
            if previous else GENESIS_HASH
        )

        last_id = connection.execute("""
            SELECT COALESCE(MAX(id), 0) AS last_id
            FROM approval_events
        """).fetchone()["last_id"]

        event_id = last_id + 1

        created_at = datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S")

        event_data = {
            "id": event_id,
            "request_id": request_id,
            "event_type": event_type,
            "actor": actor,
            "details": details,
            "created_at": created_at,
            "previous_hash": previous_hash
        }

        event_hash = calculate_event_hash(event_data)

        connection.execute("""
            INSERT INTO approval_events (
                id,
                request_id,
                event_type,
                actor,
                details,
                created_at,
                previous_hash,
                event_hash
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            event_id,
            request_id,
            event_type,
            actor,
            details,
            created_at,
            previous_hash,
            event_hash
        ))

        if started_transaction:
            connection.commit()

        return event_hash

    except Exception:
        if started_transaction:
            connection.rollback()
        raise

def append_agent_event(
    connection,
    event_type,
    actor="AGENT",
    details=""
):
    started_transaction = False

    if not connection.in_transaction:
        connection.execute("BEGIN IMMEDIATE")
        started_transaction = True

    try:
        previous = connection.execute("""
            SELECT event_hash
            FROM agent_events
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()

        previous_hash = (
            previous["event_hash"]
            if previous else GENESIS_HASH
        )

        last_id = connection.execute("""
            SELECT COALESCE(MAX(id), 0) AS last_id
            FROM agent_events
        """).fetchone()["last_id"]

        event_id = last_id + 1

        created_at = datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S")

        event_data = {
            "id": event_id,
            "event_type": event_type,
            "actor": actor,
            "details": details,
            "created_at": created_at,
            "previous_hash": previous_hash
        }

        event_hash = calculate_event_hash(event_data)

        connection.execute("""
            INSERT INTO agent_events (
                id,
                event_type,
                actor,
                details,
                created_at,
                previous_hash,
                event_hash
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            event_id,
            event_type,
            actor,
            details,
            created_at,
            previous_hash,
            event_hash
        ))

        if started_transaction:
            connection.commit()

        return event_hash

    except Exception:
        if started_transaction:
            connection.rollback()
        raise


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    connection = get_connection()

    try:
        # 1. Customer database
        connection.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                customer_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                account_status TEXT NOT NULL DEFAULT 'Active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 1A. Enterprise transaction records
        connection.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                transaction_id TEXT PRIMARY KEY,
                customer_id TEXT NOT NULL,
                amount REAL NOT NULL CHECK(amount > 0),
                refunded_amount REAL NOT NULL DEFAULT 0
                    CHECK(refunded_amount >= 0),
                status TEXT NOT NULL DEFAULT 'PAID',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (customer_id)
                    REFERENCES customers(customer_id),
                CHECK(refunded_amount <= amount),
                CHECK(status IN (
                    'PAID',
                    'PARTIALLY_REFUNDED',
                    'REFUNDED'
                ))
            )
        """)

        # 1B. Enterprise employee records
        connection.execute("""
            CREATE TABLE IF NOT EXISTS employees (
                employee_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'EMPLOYEE',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


        # 2. Approval requests
        connection.execute("""
            CREATE TABLE IF NOT EXISTS approval_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT UNIQUE NOT NULL,
                tool_name TEXT NOT NULL,
                arguments TEXT NOT NULL,
                risk_score INTEGER NOT NULL,
                reason TEXT NOT NULL,
                ai_analysis TEXT,
                policy_analysis TEXT,
                status TEXT NOT NULL DEFAULT 'PENDING',
                execution_status TEXT NOT NULL DEFAULT 'NOT_STARTED',
                reviewed_by TEXT,
                review_note TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                reviewed_at TIMESTAMP,
                expires_at TIMESTAMP,
                executed_at TIMESTAMP,
                execution_result TEXT,
                version INTEGER NOT NULL DEFAULT 1
            )
        """)

        # 3. Safely upgrade an older approval table
        existing_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(approval_requests)"
            ).fetchall()
        }

        
        new_columns = {
            "request_id": "TEXT",
            "ai_analysis": "TEXT",
            "policy_analysis": "TEXT",
            "execution_status": (
                "TEXT NOT NULL DEFAULT 'NOT_STARTED'"
            ),
            "reviewed_by": "TEXT",
            "review_note": "TEXT",
            "updated_at": "TIMESTAMP",
            "expires_at": "TIMESTAMP",
            "executed_at": "TIMESTAMP",
            "execution_result": "TEXT",
            "version": "INTEGER NOT NULL DEFAULT 1",
            "context": "TEXT NOT NULL DEFAULT '{}'",
            "agent_id": "TEXT NOT NULL DEFAULT 'ascsentinel-agent'",
            "action_hash": "TEXT",
            "approved_action_hash": "TEXT",
            "archived_at": "TIMESTAMP"
        }


        for column, definition in new_columns.items():
            if column not in existing_columns:
                connection.execute(
                    f"ALTER TABLE approval_requests "
                    f"ADD COLUMN {column} {definition}"
                )

        # 4. Assign IDs to existing approval requests
        rows = connection.execute("""
            SELECT id
            FROM approval_requests
            WHERE request_id IS NULL
        """).fetchall()

        for row in rows:
            connection.execute("""
                UPDATE approval_requests
                SET request_id = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (str(uuid.uuid4()), row["id"]))

        connection.execute("""
            UPDATE approval_requests
            SET updated_at = CURRENT_TIMESTAMP
            WHERE updated_at IS NULL
        """)

        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_approval_request_id
            ON approval_requests(request_id)
        """)

        # 5. Append-only approval activity history
        connection.execute("""
            CREATE TABLE IF NOT EXISTS approval_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                actor TEXT NOT NULL,
                details TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                previous_hash TEXT,
                event_hash TEXT,
                FOREIGN KEY (request_id)
                    REFERENCES approval_requests(request_id)
            )
        """)

                # Agent activity audit ledger
        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                actor TEXT NOT NULL,
                details TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                previous_hash TEXT,
                event_hash TEXT
            )
        """)

                # 5A. Add hash-chain columns to existing databases
        event_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(approval_events)"
            ).fetchall()
        }

        hash_columns_missing = (
            "previous_hash" not in event_columns
            or "event_hash" not in event_columns
        )

        # Temporarily remove triggers to migrate old events.
        connection.execute("""
            DROP TRIGGER IF EXISTS
            prevent_approval_event_update
        """)

        connection.execute("""
            DROP TRIGGER IF EXISTS
            prevent_approval_event_delete
        """)

        if "previous_hash" not in event_columns:
            connection.execute("""
                ALTER TABLE approval_events
                ADD COLUMN previous_hash TEXT
            """)

        if "event_hash" not in event_columns:
            connection.execute("""
                ALTER TABLE approval_events
                ADD COLUMN event_hash TEXT
            """)

        # Build the initial chain for existing audit events.
        if hash_columns_missing:
            previous_hash = GENESIS_HASH

            events = connection.execute("""
                SELECT *
                FROM approval_events
                ORDER BY id ASC
            """).fetchall()

            for event in events:
                event_data = {
                    "id": event["id"],
                    "request_id": event["request_id"],
                    "event_type": event["event_type"],
                    "actor": event["actor"],
                    "details": event["details"] or "",
                    "created_at": event["created_at"],
                    "previous_hash": previous_hash
                }

                event_hash = calculate_event_hash(
                    event_data
                )

                connection.execute("""
                    UPDATE approval_events
                    SET previous_hash = ?, event_hash = ?
                    WHERE id = ?
                """, (
                    previous_hash,
                    event_hash,
                    event["id"]
                ))

                previous_hash = event_hash

        # Prevent modification of existing audit events
        connection.execute("""
            CREATE TRIGGER IF NOT EXISTS
            prevent_approval_event_update
            BEFORE UPDATE ON approval_events
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Audit events cannot be modified'
                );
            END;
        """)

        # Prevent deletion of audit events
        connection.execute("""
            CREATE TRIGGER IF NOT EXISTS
            prevent_approval_event_delete
            BEFORE DELETE ON approval_events
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Audit events cannot be deleted'
                );
            END;
        """)

        connection.execute("""
            CREATE TRIGGER IF NOT EXISTS
            prevent_agent_event_update
            BEFORE UPDATE ON agent_events
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Agent audit events cannot be modified'
                );
            END;
        """)

        connection.execute("""
            CREATE TRIGGER IF NOT EXISTS
            prevent_agent_event_delete
            BEFORE DELETE ON agent_events
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Agent audit events cannot be deleted'
                );
            END;
        """)

        # 5B. Agent conversation storage
        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_conversations (
                conversation_id TEXT PRIMARY KEY,
                agent_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'ACTIVE'
                    CHECK(status IN ('ACTIVE', 'CLOSED')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 5C. Conversation message history
        connection.execute("""
            CREATE TABLE IF NOT EXISTS agent_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK(role IN ('USER', 'ASSISTANT')),
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id)
                    REFERENCES agent_conversations(conversation_id)
                    ON DELETE CASCADE
            )
        """)

        # Conversation history lookup index
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_agent_messages_conversation
            ON agent_messages(conversation_id, id)
        """)



        # 6. Performance indexes
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_approval_status
            ON approval_requests(status)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_approval_created
            ON approval_requests(created_at)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_approval_events_request
            ON approval_events(request_id)
        """)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
