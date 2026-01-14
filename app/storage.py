"""
SQLite database operations module.
"""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Optional, Generator

from .config import get_settings

CREATE_MESSAGES_TABLE = """
CREATE TABLE IF NOT EXISTS messages (
    message_id TEXT PRIMARY KEY,
    from_msisdn TEXT NOT NULL,
    to_msisdn TEXT NOT NULL,
    ts TEXT NOT NULL,
    text TEXT,
    created_at TEXT NOT NULL
);
"""

CREATE_INDEX_TS = "CREATE INDEX IF NOT EXISTS idx_messages_ts ON messages(ts);"
CREATE_INDEX_FROM = "CREATE INDEX IF NOT EXISTS idx_messages_from ON messages(from_msisdn);"


def get_db_path() -> str:
    return get_settings().db_path


def ensure_db_directory():
    db_path = get_db_path()
    db_dir = os.path.dirname(db_path)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)


@contextmanager
def get_connection() -> Generator[sqlite3.Connection, None, None]:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    ensure_db_directory()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(CREATE_MESSAGES_TABLE)
        cursor.execute(CREATE_INDEX_TS)
        cursor.execute(CREATE_INDEX_FROM)
        conn.commit()


def is_db_ready() -> bool:
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='messages'")
            return cursor.fetchone() is not None
    except Exception:
        return False


def insert_message(message_id: str, from_msisdn: str, to_msisdn: str, ts: str, text: Optional[str]) -> bool:
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO messages (message_id, from_msisdn, to_msisdn, ts, text, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (message_id, from_msisdn, to_msisdn, ts, text, created_at)
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False


def get_messages(limit: int = 50, offset: int = 0, from_filter: Optional[str] = None, since: Optional[str] = None, q: Optional[str] = None) -> tuple[list[dict], int]:
    with get_connection() as conn:
        cursor = conn.cursor()
        conditions, params = [], []
        if from_filter:
            conditions.append("from_msisdn = ?")
            params.append(from_filter)
        if since:
            conditions.append("ts >= ?")
            params.append(since)
        if q:
            conditions.append("text LIKE ?")
            params.append(f"%{q}%")
        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
        cursor.execute(f"SELECT COUNT(*) FROM messages {where_clause}", params)
        total = cursor.fetchone()[0]
        cursor.execute(f"SELECT message_id, from_msisdn, to_msisdn, ts, text FROM messages {where_clause} ORDER BY ts ASC, message_id ASC LIMIT ? OFFSET ?", params + [limit, offset])
        messages = [{"message_id": r["message_id"], "from": r["from_msisdn"], "to": r["to_msisdn"], "ts": r["ts"], "text": r["text"]} for r in cursor.fetchall()]
        return messages, total


def get_stats() -> dict:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM messages")
        total_messages = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(DISTINCT from_msisdn) FROM messages")
        senders_count = cursor.fetchone()[0]
        cursor.execute("SELECT from_msisdn, COUNT(*) as count FROM messages GROUP BY from_msisdn ORDER BY count DESC")
        messages_per_sender = [{"from": r["from_msisdn"], "count": r["count"]} for r in cursor.fetchall()]
        cursor.execute("SELECT MIN(ts) as first_ts, MAX(ts) as last_ts FROM messages")
        row = cursor.fetchone()
        return {"total_messages": total_messages, "senders_count": senders_count, "messages_per_sender": messages_per_sender, "first_message_ts": row["first_ts"], "last_message_ts": row["last_ts"]}
