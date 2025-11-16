"""
Tests for the database access layer functions in storage/db.py.
Uses an in-memory SQLite database for testing.
"""
import pytest
import aiosqlite

from storage import db

@pytest.fixture
async def memory_db():
    """
    Pytest fixture to set up an in-memory SQLite database for each test function.
    """
    # Using ':memory:' for an in-memory database
    await db.init_db(':memory:')
    async with aiosqlite.connect(':memory:') as conn:
        # Re-initialize tables for the connection used in tests
        await db.init_db(database_url=':memory:')
        yield conn

@pytest.mark.asyncio
async def test_get_or_create_user(memory_db):
    """Test creating and retrieving a user."""
    conn = memory_db
    
    # Create a new user
    user_id_1 = await db.get_or_create_user(conn, 12345, "testuser", "Test", "User")
    assert user_id_1 is not None
    
    # Retrieve the same user
    user_id_2 = await db.get_or_create_user(conn, 12345, "testuser", "Test", "User")
    assert user_id_1 == user_id_2

    # Check if the user is in the database
    cursor = await conn.execute("SELECT * FROM users WHERE tg_id = ?", (12345,))
    user_row = await cursor.fetchone()
    assert user_row is not None
    assert user_row[1] == 12345
    assert user_row[2] == "testuser"

@pytest.mark.asyncio
async def test_session_creation_and_status_update(memory_db):
    """Test the full session lifecycle: creation, activation, rejection."""
    conn = memory_db
    user_a_id = await db.get_or_create_user(conn, 111, "usera", "User", "A")
    user_b_id = await db.get_or_create_user(conn, 222, "userb", "User", "B")

    # 1. Create a pending session
    session_id = await db.create_session(conn, user_a_id, user_b_id)
    session = await db.get_session_by_id(conn, session_id)
    assert session is not None
    assert session['status'] == 'pending'

    # 2. Activate the session
    await db.update_session_status(conn, session_id, 'active')
    session = await db.get_session_by_id(conn, session_id)
    assert session['status'] == 'active'
    assert session['activated_at'] is not None

    # 3. Test another session and reject it
    session_id_2 = await db.create_session(conn, user_b_id, user_a_id)
    await db.update_session_status(conn, session_id_2, 'rejected')
    session_2 = await db.get_session_by_id(conn, session_id_2)
    assert session_2['status'] == 'rejected'


@pytest.mark.asyncio
async def test_suggestion_handling(memory_db):
    """Test adding, retrieving, and deleting suggestions."""
    conn = memory_db
    user_a_id = await db.get_or_create_user(conn, 111, "usera", "User", "A")
    user_b_id = await db.get_or_create_user(conn, 222, "userb", "User", "B")
    session_id = await db.create_session(conn, user_a_id, user_b_id)
    await db.update_session_status(conn, session_id, 'active')

    # 1. Add a suggestion
    suggestion_id = await db.add_suggestion(conn, session_id, user_a_id, 'url', 'http://example.com', 'A great video')
    assert suggestion_id is not None

    # 2. Retrieve suggestions
    suggestions = await db.get_suggestions_for_session(conn, session_id)
    assert len(suggestions) == 1
    assert suggestions[0]['content'] == 'http://example.com'
    assert suggestions[0]['sender_id'] == user_a_id

    # 3. Check count
    count = await db.get_suggestion_count_for_session(conn, session_id)
    assert count == 1

    # 4. Delete suggestion (as correct user)
    await db.delete_suggestion(conn, suggestion_id, user_a_id)
    suggestions = await db.get_suggestions_for_session(conn, session_id)
    assert len(suggestions) == 0

    # 5. Try to delete suggestion (as incorrect user)
    suggestion_id_2 = await db.add_suggestion(conn, session_id, user_a_id, 'file', 'file_id_123', None)
    await db.delete_suggestion(conn, suggestion_id_2, user_b_id) # User B tries to delete User A's suggestion
    suggestions = await db.get_suggestions_for_session(conn, session_id)
    assert len(suggestions) == 1 # Should not be deleted

@pytest.mark.asyncio
async def test_get_active_sessions(memory_db):
    """Test retrieving all active sessions for a user."""
    conn = memory_db
    user1 = await db.get_or_create_user(conn, 1, "user1", "U", "1")
    user2 = await db.get_or_create_user(conn, 2, "user2", "U", "2")
    user3 = await db.get_or_create_user(conn, 3, "user3", "U", "3")
    
    # Active session
    session1_id = await db.create_session(conn, user1, user2)
    await db.update_session_status(conn, session1_id, 'active')

    # Pending session
    await db.create_session(conn, user1, user3)

    # Active sessions for user1
    sessions_for_user1 = await db.get_active_sessions_for_user(conn, user1)
    assert len(sessions_for_user1) == 1
    assert sessions_for_user1[0]['partner_username'] == 'user2'

    # Active sessions for user2
    sessions_for_user2 = await db.get_active_sessions_for_user(conn, user2)
    assert len(sessions_for_user2) == 1
    assert sessions_for_user2[0]['partner_username'] == 'user1'

    # Active sessions for user3 (should be none)
    sessions_for_user3 = await db.get_active_sessions_for_user(conn, user3)
    assert len(sessions_for_user3) == 0