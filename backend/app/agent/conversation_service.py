
import uuid

from app.database.db import get_connection


def create_conversation(agent_id="ascsentinel-agent"):

    conversation_id = str(uuid.uuid4())

    connection = get_connection()

    try:
        connection.execute("""
            INSERT INTO agent_conversations (
                conversation_id,
                agent_id
            )
            VALUES (?, ?)
        """, (
            conversation_id,
            agent_id
        ))

        connection.commit()

        return conversation_id

    finally:
        connection.close()


def save_message(conversation_id, role, content):

    connection = get_connection()

    try:
        conversation = connection.execute("""
            SELECT status
            FROM agent_conversations
            WHERE conversation_id = ?
        """, (conversation_id,)).fetchone()

        if conversation is None:
            raise ValueError("Conversation not found")

        if conversation["status"] != "ACTIVE":
            raise ValueError("Conversation is closed")

        connection.execute("""
            INSERT INTO agent_messages (
                conversation_id,
                role,
                content
            )
            VALUES (?, ?, ?)
        """, (
            conversation_id,
            role,
            content
        ))

        connection.execute("""
            UPDATE agent_conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE conversation_id = ?
        """, (conversation_id,))

        connection.commit()

    finally:
        connection.close()


def get_conversation_history(conversation_id):

    connection = get_connection()

    try:
        conversation = connection.execute("""
            SELECT conversation_id, agent_id, status
            FROM agent_conversations
            WHERE conversation_id = ?
        """, (conversation_id,)).fetchone()

        if conversation is None:
            raise ValueError("Conversation not found")

        messages = connection.execute("""
            SELECT role, content, created_at
            FROM agent_messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (conversation_id,)).fetchall()

        return {
            "conversation_id": conversation["conversation_id"],
            "agent_id": conversation["agent_id"],
            "status": conversation["status"],
            "messages": [
                dict(message)
                for message in messages
            ]
        }

    finally:
        connection.close()
