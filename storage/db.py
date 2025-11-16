"""
Database access layer for SQLite using aiosqlite.
Provides async functions for all CRUD operations.
"""
import aiosqlite
import os
from typing import Optional, List, Dict, Any

from storage.models import get_create_tables_sql

# --- Database Initialization ---

async def init_db(database_url: str):
    """
    Initializes the database by creating tables if they don't exist.
    This function should be called once at startup.
    """
    # Ensure the directory for the database file exists
    db_dir = os.path.dirname(database_url)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir)

    async with aiosqlite.connect(database_url) as db:
        for create_sql in get_create_tables_sql():
            await db.execute(create_sql)
        await db.commit()
    print("Database initialized successfully.")

# --- User Management ---

async def get_or_create_user(db: aiosqlite.Connection, tg_id: int, username: str, first_name: str, last_name: Optional[str]) -> int:
    """
    Retrieves a user by their Telegram ID or creates a new one if not found.
    Returns the internal user ID.
    """
    cursor = await db.execute("SELECT id FROM users WHERE tg_id = ?", (tg_id,))
    user = await cursor.fetchone()
    if user:
        return user[0]
    else:
        cursor = await db.execute(
            "INSERT INTO users (tg_id, username, first_name, last_name) VALUES (?, ?, ?, ?)",
            (tg_id, username, first_name, last_name)
        )
        await db.commit()
        return cursor.lastrowid

async def get_user_by_username(db: aiosqlite.Connection, username: str) -> Optional[Dict[str, Any]]:
    """Retrieves a user's data by their username."""
    # The username might have a leading '@', remove it.
    clean_username = username.lstrip('@')
    async with db.execute("SELECT * FROM users WHERE username = ?", (clean_username,)) as cursor:
        row = await cursor.fetchone()
        if row:
            # Convert row to a dict
            keys = [desc[0] for desc in cursor.description]
            return dict(zip(keys, row))
    return None

async def get_user_by_id(db: aiosqlite.Connection, user_id: int) -> Optional[Dict[str, Any]]:
    """Retrieves a user's data by their internal ID."""
    async with db.execute("SELECT * FROM users WHERE id = ?", (user_id,)) as cursor:
        row = await cursor.fetchone()
        if row:
            keys = [desc[0] for desc in cursor.description]
            return dict(zip(keys, row))
    return None

# --- Session Management ---

async def create_session(db: aiosqlite.Connection, user_a_id: int, user_b_id: int) -> int:
    """
    Creates a new 'pending' session between two users.
    Returns the new session ID.
    """
    # Check if a session already exists between these two users, regardless of status
    cursor = await db.execute(
        "SELECT id FROM sessions WHERE (user_a_id = ? AND user_b_id = ?) OR (user_a_id = ? AND user_b_id = ?)",
        (user_a_id, user_b_id, user_b_id, user_a_id)
    )
    existing_session = await cursor.fetchone()

    if existing_session:
        # If a session exists, we delete it to replace it with a new one
        await delete_session_permanently(db, existing_session[0])

    cursor = await db.execute(
        "INSERT INTO sessions (user_a_id, user_b_id, status) VALUES (?, ?, 'pending')",
        (user_a_id, user_b_id)
    )
    await db.commit()
    return cursor.lastrowid

async def get_session_by_id(db: aiosqlite.Connection, session_id: int) -> Optional[Dict[str, Any]]:
    """Retrieves a session by its ID."""
    async with db.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)) as cursor:
        row = await cursor.fetchone()
        if row:
            keys = [desc[0] for desc in cursor.description]
            return dict(zip(keys, row))
    return None

async def update_session_status(db: aiosqlite.Connection, session_id: int, status: str):
    """
    Updates the status of a session ('active' or 'rejected').
    """
    if status == 'active':
        await db.execute(
            "UPDATE sessions SET status = ?, activated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (status, session_id)
        )
    else:
        await db.execute("UPDATE sessions SET status = ? WHERE id = ?", (status, session_id))
    await db.commit()

async def get_active_sessions_for_user(db: aiosqlite.Connection, user_id: int) -> List[Dict[str, Any]]:
    """
    Retrieves all active sessions for a given user, along with the other user's info.
    """
    query = """
    SELECT
        s.id as session_id,
        other_user.id as partner_id,
        other_user.username as partner_username,
        other_user.first_name as partner_first_name
    FROM sessions s
    JOIN users other_user ON (other_user.id = s.user_b_id AND s.user_a_id = :user_id) OR (other_user.id = s.user_a_id AND s.user_b_id = :user_id)
    WHERE (s.user_a_id = :user_id OR s.user_b_id = :user_id) AND s.status = 'active'
    ORDER BY s.activated_at DESC;
    """
    async with db.execute(query, {"user_id": user_id}) as cursor:
        rows = await cursor.fetchall()
        keys = [desc[0] for desc in cursor.description]
        return [dict(zip(keys, row)) for row in rows]

# --- Suggestion Management ---

async def get_suggestion_by_id(db: aiosqlite.Connection, suggestion_id: int) -> Optional[Dict[str, Any]]:
    """Retrieves a suggestion by its ID."""
    async with db.execute("SELECT * FROM suggestions WHERE id = ? AND deleted = 0", (suggestion_id,)) as cursor:
        row = await cursor.fetchone()
        if row:
            keys = [desc[0] for desc in cursor.description]
            return dict(zip(keys, row))
    return None

async def add_suggestion(db: aiosqlite.Connection, session_id: int, sender_id: int, content_type: str, content: str, caption: Optional[str]) -> int:
    """
    Adds a new suggestion to a session.
    Returns the new suggestion ID.
    """
    cursor = await db.execute(
        "INSERT INTO suggestions (session_id, sender_id, content_type, content, caption) VALUES (?, ?, ?, ?, ?)",
        (session_id, sender_id, content_type, content, caption)
    )
    await db.commit()
    return cursor.lastrowid

async def get_suggestions_for_session(db: aiosqlite.Connection, session_id: int) -> List[Dict[str, Any]]:
    """
    Retrieves all non-deleted suggestions for a session, ordered by creation date.
    """
    query = """
    SELECT s.*, u.username as sender_username
    FROM suggestions s
    JOIN users u ON s.sender_id = u.id
    WHERE s.session_id = ? AND s.deleted = 0
    ORDER BY s.created_at ASC;
    """
    async with db.execute(query, (session_id,)) as cursor:
        rows = await cursor.fetchall()
        keys = [desc[0] for desc in cursor.description]
        return [dict(zip(keys, row)) for row in rows]

async def get_suggestion_count_for_session(db: aiosqlite.Connection, session_id: int) -> int:
    """Counts the number of active suggestions in a session."""
    async with db.execute("SELECT COUNT(*) FROM suggestions WHERE session_id = ? AND deleted = 0", (session_id,)) as cursor:
        count = await cursor.fetchone()
        return count[0] if count else 0

async def delete_suggestion(db: aiosqlite.Connection, suggestion_id: int, sender_id: int):
    """
    Marks a suggestion as deleted, but only if the sender_id matches.
    """
    await db.execute(
        "UPDATE suggestions SET deleted = 1 WHERE id = ? AND sender_id = ?",
        (suggestion_id, sender_id)
    )
    await db.commit()

async def delete_session(db: aiosqlite.Connection, session_id: int):
    """
    Marks a session as deleted (status = 'deleted') and all its suggestions.
    """
    await db.execute(
        "UPDATE sessions SET status = 'deleted' WHERE id = ?",
        (session_id,)
    )
    await db.execute(
        "UPDATE suggestions SET deleted = 1 WHERE session_id = ?",
        (session_id,)
    )
    await db.commit()

async def delete_session_permanently(db: aiosqlite.Connection, session_id: int):
    """
    Deletes a session and all its associated suggestions permanently from the database.
    """
    await db.execute("DELETE FROM suggestions WHERE session_id = ?", (session_id,))
    await db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    await db.commit()