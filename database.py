import os
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from .env")


def run_sql(sql, values=()):
    """Execute SQL against Neon PostgreSQL and return rows when available."""
    sql = sql.replace("?", "%s")

    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as db:
        with db.cursor() as cursor:
            cursor.execute(sql, values)

            if cursor.description:
                return cursor.fetchall()

            return []


def save_chat(chat_id, role, content):
    run_sql(
        """
        INSERT INTO conversation_history (chat_id, role, content)
        VALUES (%s, %s, %s)
        """,
        (chat_id, role, content),
    )


def get_chat_history(chat_id, limit=20):
    return run_sql(
        """
        SELECT role, content
        FROM conversation_history
        WHERE chat_id = %s
        ORDER BY id DESC
        LIMIT %s
        """,
        (chat_id, limit),
    )[::-1]


# Create database tables if they don't exist
run_sql("""
    CREATE TABLE IF NOT EXISTS leads (
        id BIGSERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        phone TEXT NOT NULL,
        message TEXT NOT NULL,
        chat_id TEXT
    )
""")

# لو الجدول كان موجود من قبل بدون عمود chat_id
run_sql("""
    ALTER TABLE leads
    ADD COLUMN IF NOT EXISTS chat_id TEXT
""")

run_sql("""
    CREATE TABLE IF NOT EXISTS conversation_history (
        id BIGSERIAL PRIMARY KEY,
        chat_id TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
""")

run_sql("""
    CREATE INDEX IF NOT EXISTS idx_chat_history
    ON conversation_history(chat_id)
""")

run_sql("""
    CREATE INDEX IF NOT EXISTS idx_leads_chat_id
    ON leads(chat_id)
""")


def _normalize_phone(phone: str | None) -> str:
    if not phone:
        return ""
    return "".join(ch for ch in phone if ch.isdigit())


def _normalize_email(email: str | None) -> str:
    if not email:
        return ""
    return email.strip().lower()


def find_lead_by_contact(phone: str | None = None, email: str | None = None):
    """Look up a returning lead strictly by verified phone or email (never by first name)."""
    norm_phone = _normalize_phone(phone)
    norm_email = _normalize_email(email)

    if norm_phone:
        rows = run_sql(
            """
            SELECT id, name, email, phone, message, chat_id
            FROM leads
            WHERE regexp_replace(COALESCE(phone, ''), '[^0-9]', '', 'g') = %s
            ORDER BY id DESC
            LIMIT 1
            """,
            (norm_phone,),
        )
        if rows:
            return rows[0]

    if norm_email:
        rows = run_sql(
            """
            SELECT id, name, email, phone, message, chat_id
            FROM leads
            WHERE LOWER(TRIM(COALESCE(email, ''))) = %s
            ORDER BY id DESC
            LIMIT 1
            """,
            (norm_email,),
        )
        if rows:
            return rows[0]

    return None
