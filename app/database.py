import sqlite3
import os
import json
import numpy as np
import uuid
import secrets
from contextlib import contextmanager
from datetime import datetime

DB_PATH = "data/users.db"
os.makedirs("data", exist_ok=True)


@contextmanager
def get_conn():
    """
    Har function isse connection leta hai.
    - Success par commit
    - Error par rollback (taaki write lock na atke)
    - Hamesha close
    timeout=10: lock mile to 10 second wait karta hai, turant "database is locked" nahi deta.
    """
    conn = sqlite3.connect(DB_PATH, timeout=10)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        # WAL mode: readers aur writer ek dusre ko block nahi karte
        conn.execute("PRAGMA journal_mode=WAL")
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                username TEXT UNIQUE,
                email TEXT UNIQUE,
                phone TEXT,
                hashed_password TEXT,
                created_at TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT,
                token TEXT,
                created_at TEXT,
                expires_at TEXT,
                is_active INTEGER DEFAULT 1
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                filename TEXT,
                chunks TEXT,
                embeddings TEXT,
                UNIQUE(user_id, filename)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                filename TEXT,
                role TEXT,
                text TEXT,
                sources TEXT,
                is_error INTEGER
            )
        """)

        # Original uploaded file ka record (file khud data/uploads/ mein hoti hai)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS document_files (
                user_id TEXT,
                filename TEXT,
                stored_name TEXT,
                content_type TEXT,
                size INTEGER,
                uploaded_at TEXT,
                PRIMARY KEY (user_id, filename)
            )
        """)

        # Word/Excel/PowerPoint ka convert kiya hua PDF preview (LibreOffice se)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS document_previews (
                user_id TEXT,
                filename TEXT,
                stored_name TEXT,
                PRIMARY KEY (user_id, filename)
            )
        """)

        # Rename: asli filename internal ID rehta hai, sirf display name badalta hai.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS document_names (
                user_id TEXT,
                filename TEXT,
                display_name TEXT,
                PRIMARY KEY (user_id, filename)
            )
        """)

        # Shared chats: share karte waqt chat ka snapshot save hota hai.
        # Naya table hai, isliye users.db delete karne ki zarurat nahi.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS shared_chats (
                share_id TEXT PRIMARY KEY,
                user_id TEXT,
                filename TEXT,
                messages TEXT,
                created_at TEXT
            )
        """)


def create_user(username, email, hashed_password, phone=None):
    # Duplicate username/email par sqlite3.IntegrityError raise hota hai.
    # Caller (main.py) usse handle karta hai.
    user_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (user_id, username, email, phone, hashed_password, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, username, email, phone, hashed_password, created_at),
        )
    return user_id


def get_user_by_email(email):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id, username, email, hashed_password FROM users WHERE email = ?", (email,))
        row = cursor.fetchone()
    if row:
        return {"user_id": row[0], "username": row[1], "email": row[2], "hashed_password": row[3]}
    return None


def get_user_by_id(user_id):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id, username, email FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
    if row:
        return {"user_id": row[0], "username": row[1], "email": row[2]}
    return None


def create_session(user_id, token, expires_at):
    session_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO sessions (session_id, user_id, token, created_at, expires_at, is_active) VALUES (?, ?, ?, ?, ?, 1)",
            (session_id, user_id, token, created_at, expires_at),
        )
    return session_id


def is_session_active(token):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT is_active FROM sessions WHERE token = ?", (token,))
        row = cursor.fetchone()
    if row:
        return row[0] == 1
    return False


def deactivate_session(token):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE sessions SET is_active = 0 WHERE token = ?", (token,))


def save_document(user_id, filename, chunks, embeddings):
    chunks_json = json.dumps(chunks)
    embeddings_json = json.dumps(embeddings.tolist())
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT OR REPLACE INTO documents (user_id, filename, chunks, embeddings) VALUES (?, ?, ?, ?)",
            (user_id, filename, chunks_json, embeddings_json),
        )


def get_user_documents(user_id):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT filename, chunks, embeddings FROM documents WHERE user_id = ?", (user_id,))
        rows = cursor.fetchall()

    result = {}
    for filename, chunks_json, embeddings_json in rows:
        chunks = json.loads(chunks_json)
        embeddings = np.array(json.loads(embeddings_json))
        result[filename] = {"chunks": chunks, "embeddings": embeddings}
    return result


def delete_document(user_id, filename):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM documents WHERE user_id = ? AND filename = ?", (user_id, filename))
        cursor.execute("DELETE FROM chat_messages WHERE user_id = ? AND filename = ?", (user_id, filename))


def save_chat_message(user_id, filename, role, text, sources, is_error):
    sources_json = json.dumps(sources) if sources else "[]"
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO chat_messages (user_id, filename, role, text, sources, is_error) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, filename, role, text, sources_json, 1 if is_error else 0),
        )


def get_chat_history(user_id, filename):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT role, text, sources, is_error FROM chat_messages WHERE user_id = ? AND filename = ? ORDER BY id",
            (user_id, filename),
        )
        rows = cursor.fetchall()

    messages = []
    for role, text, sources_json, is_error in rows:
        sources = json.loads(sources_json)
        messages.append({"role": role, "text": text, "sources": sources, "isError": bool(is_error)})
    return messages


def clear_chat_history(user_id, filename):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chat_messages WHERE user_id = ? AND filename = ?", (user_id, filename))


def create_shared_chat(user_id, filename, messages):
    # messages: [{"role", "text", "isError"}] ka snapshot
    share_id = secrets.token_urlsafe(16)
    created_at = datetime.utcnow().isoformat()
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO shared_chats (share_id, user_id, filename, messages, created_at) VALUES (?, ?, ?, ?, ?)",
            (share_id, user_id, filename, json.dumps(messages), created_at),
        )
    return share_id


def get_shared_chat(share_id):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT filename, messages, created_at FROM shared_chats WHERE share_id = ?", (share_id,))
        row = cursor.fetchone()
    if row:
        return {"filename": row[0], "messages": json.loads(row[1]), "created_at": row[2]}
    return None


def get_display_names(user_id):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT filename, display_name FROM document_names WHERE user_id = ?", (user_id,))
        rows = cursor.fetchall()
    return {filename: display_name for filename, display_name in rows}


def set_display_name(user_id, filename, display_name):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT OR REPLACE INTO document_names (user_id, filename, display_name) VALUES (?, ?, ?)",
            (user_id, filename, display_name),
        )


def delete_display_name(user_id, filename):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM document_names WHERE user_id = ? AND filename = ?", (user_id, filename))


def set_document_file(user_id, filename, stored_name, content_type, size):
    """Record save karta hai aur purani stored_name return karta hai (same filename dobara upload hua ho to)."""
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT stored_name FROM document_files WHERE user_id = ? AND filename = ?", (user_id, filename))
        row = cursor.fetchone()
        cursor.execute(
            "INSERT OR REPLACE INTO document_files (user_id, filename, stored_name, content_type, size, uploaded_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, filename, stored_name, content_type, size, datetime.utcnow().isoformat()),
        )
    return row[0] if row else None


def get_document_file(user_id, filename):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT stored_name, content_type, size FROM document_files WHERE user_id = ? AND filename = ?",
            (user_id, filename),
        )
        row = cursor.fetchone()
    if row:
        return {"stored_name": row[0], "content_type": row[1], "size": row[2]}
    return None


def delete_document_file(user_id, filename):
    """Record hata deta hai aur stored_name return karta hai, taaki caller disk se file hata sake."""
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT stored_name FROM document_files WHERE user_id = ? AND filename = ?", (user_id, filename))
        row = cursor.fetchone()
        cursor.execute("DELETE FROM document_files WHERE user_id = ? AND filename = ?", (user_id, filename))
    return row[0] if row else None


def get_document_preview(user_id, filename):
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT stored_name FROM document_previews WHERE user_id = ? AND filename = ?", (user_id, filename))
        row = cursor.fetchone()
    return row[0] if row else None


def set_document_preview(user_id, filename, stored_name):
    """Record save karta hai aur purani stored_name return karta hai."""
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT stored_name FROM document_previews WHERE user_id = ? AND filename = ?", (user_id, filename))
        row = cursor.fetchone()
        cursor.execute(
            "INSERT OR REPLACE INTO document_previews (user_id, filename, stored_name) VALUES (?, ?, ?)",
            (user_id, filename, stored_name),
        )
    return row[0] if row else None


def delete_document_preview(user_id, filename):
    """Record hata deta hai aur stored_name return karta hai, taaki caller disk se file hata sake."""
    with get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT stored_name FROM document_previews WHERE user_id = ? AND filename = ?", (user_id, filename))
        row = cursor.fetchone()
        cursor.execute("DELETE FROM document_previews WHERE user_id = ? AND filename = ?", (user_id, filename))
    return row[0] if row else None


init_db()