import sqlite3


def run_sql(sql, values=()):
    db = sqlite3.connect("leads.db")
    db.row_factory = sqlite3.Row
    rows = db.execute(sql, values).fetchall()
    db.commit()
    db.close()
    return [dict(row) for row in rows]

def save_chat(chat_id, role, content):
    run_sql(
        """
INSERT INTO conversation_history (chat_id, role, content)
        VALUES (?, ?, ?)
        """,
        (chat_id, role, content),
    )

def get_chat_history(chat_id, limit=10):
    return run_sql(
        """
        SELECT role, content
        FROM conversation_history
        WHERE chat_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (chat_id, limit)
    )[::-1]

run_sql(
    """
CREATE TABLE IF NOT EXISTS conversation_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL
)
"""
)

# Create an index for faster chat history searches
run_sql("""
CREATE INDEX IF NOT EXISTS idx_chat_history
ON conversation_history(chat_id)
""")
 
