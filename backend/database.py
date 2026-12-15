
import sqlite3
import uuid

from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "chat_history.db"


def now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with connect() as conn:
        conn.execute("PRAGMA journal_mode = WAL")

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                model TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_messages_chat
            ON messages(conversation_id, id);
        """)


def create_conversation():
    chat_id = str(uuid.uuid4())
    timestamp = now()

    with connect() as conn:
        conn.execute("""
            INSERT INTO conversations
            (id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?)
        """, (
            chat_id,
            "New conversation",
            timestamp,
            timestamp
        ))

    return {
        "id": chat_id,
        "title": "New conversation",
        "created_at": timestamp,
        "updated_at": timestamp
    }


def get_conversation(chat_id):
    with connect() as conn:
        row = conn.execute("""
            SELECT * FROM conversations WHERE id = ?
        """, (chat_id,)).fetchone()

        return dict(row) if row else None


def list_conversations(search=""):
    with connect() as conn:
        rows = conn.execute("""
            SELECT c.*
            FROM conversations c
            WHERE c.title LIKE ?
            OR EXISTS (
                SELECT 1 FROM messages m
                WHERE m.conversation_id = c.id
                AND m.content LIKE ?
            )
            ORDER BY c.updated_at DESC
        """, (
            f"%{search}%",
            f"%{search}%"
        )).fetchall()

        return [dict(row) for row in rows]


def get_messages(chat_id):
    with connect() as conn:
        rows = conn.execute("""
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (chat_id,)).fetchall()

        return [dict(row) for row in rows]


def save_message(chat_id, role, content, model=None):
    with connect() as conn:
        conn.execute("""
            INSERT INTO messages
            (conversation_id, role, content, model, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            chat_id,
            role,
            content,
            model,
            now()
        ))

        conn.execute("""
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
        """, (now(), chat_id))

        if role == "user":
            count = conn.execute("""
                SELECT COUNT(*) FROM messages
                WHERE conversation_id = ?
                AND role = 'user'
            """, (chat_id,)).fetchone()[0]

            if count == 1:
                title = " ".join(content.split())

                if len(title) > 55:
                    title = title[:52] + "..."

                conn.execute("""
                    UPDATE conversations
                    SET title = ?
                    WHERE id = ?
                    AND title = 'New conversation'
                """, (title, chat_id))


def rename_conversation(chat_id, title):
    with connect() as conn:
        result = conn.execute("""
            UPDATE conversations
            SET title = ?
            WHERE id = ?
        """, (title, chat_id))

        return result.rowcount > 0


def delete_conversation(chat_id):
    with connect() as conn:
        result = conn.execute("""
            DELETE FROM conversations
            WHERE id = ?
        """, (chat_id,))

        return result.rowcount > 0


def remove_last_answer(chat_id):
    with connect() as conn:
        row = conn.execute("""
            SELECT id, role FROM messages
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT 1
        """, (chat_id,)).fetchone()

        if row and row["role"] == "assistant":
            conn.execute("""
                DELETE FROM messages WHERE id = ?
            """, (row["id"],))

            return True

        return False


init_db()
