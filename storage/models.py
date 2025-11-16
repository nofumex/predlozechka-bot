"""
Database table definitions for the suggestion bot.
Contains SQL CREATE TABLE statements for all necessary tables.
"""

# SQL statement to create the 'users' table
CREATE_USERS_TABLE = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER UNIQUE NOT NULL,
    username TEXT,
    first_name TEXT,
    last_name TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

# SQL statement to create the 'sessions' table
CREATE_SESSIONS_TABLE = """
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_a_id INTEGER NOT NULL,
    user_b_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('pending', 'active', 'rejected', 'deleted')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    activated_at TIMESTAMP,
    FOREIGN KEY (user_a_id) REFERENCES users (id),
    FOREIGN KEY (user_b_id) REFERENCES users (id),
    UNIQUE (user_a_id, user_b_id)
);
"""

# SQL statement to create the 'suggestions' table
CREATE_SUGGESTIONS_TABLE = """
CREATE TABLE IF NOT EXISTS suggestions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    sender_id INTEGER NOT NULL,
    content_type TEXT NOT NULL CHECK(content_type IN ('url', 'file')),
    content TEXT NOT NULL,
    caption TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    deleted BOOLEAN DEFAULT 0,
    FOREIGN KEY (session_id) REFERENCES sessions (id),
    FOREIGN KEY (sender_id) REFERENCES users (id)
);
"""

def get_create_tables_sql():
    """Returns a list of all CREATE TABLE statements."""
    return [
        CREATE_USERS_TABLE,
        CREATE_SESSIONS_TABLE,
        CREATE_SUGGESTIONS_TABLE,
    ]