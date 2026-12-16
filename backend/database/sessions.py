"""로그인 세션"""
import hashlib

from database.core import now, get_db


def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(token, email):
    with get_db() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO sessions
            (token_hash, email, created_at)
            VALUES (?, ?, ?)
        """, (hash_token(token), email.strip().lower(), now()))


def get_session(token):
    if not token:
        return None

    with get_db() as conn:
        row = conn.execute("""
            SELECT email FROM sessions WHERE token_hash = ?
        """, (hash_token(token),)).fetchone()

    return row["email"] if row else None


def delete_session(token):
    if token:
        with get_db() as conn:
            conn.execute("""
                DELETE FROM sessions WHERE token_hash = ?
            """, (hash_token(token),))
