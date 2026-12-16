"""리스폰스"""
from database.core import now, get_db


def get_appendages(post_id):
    with get_db() as conn:
        rows = conn.execute("""
            SELECT a.*, u.email AS author_email, u.name AS author_name, u.profile_image AS author_image
            FROM appendages a
            JOIN users u ON u.user_hash = a.author_hash
            WHERE a.post_id = ?
            ORDER BY a.created_at ASC, a.id ASC
        """, (post_id,)).fetchall()
    return [dict(row) for row in rows]


def create_appendage(post_id, content, author_hash):
    timestamp = now()
    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO appendages (post_id, content, created_at, updated_at, author_hash)
            VALUES (?, ?, ?, ?, ?)
        """, (post_id, content, timestamp, timestamp, author_hash))
    return cursor.lastrowid


def toggle_appendage_recognition(appendage_id, post_author_hash):
    with get_db() as conn:
        row = conn.execute("SELECT recognized FROM appendages WHERE id = ? AND post_id IN (SELECT id FROM posts WHERE author_hash = ?)", (appendage_id, post_author_hash)).fetchone()
        if not row:
            return None
        recognized = not bool(row["recognized"])
        conn.execute("UPDATE appendages SET recognized = ? WHERE id = ?", (1 if recognized else 0, appendage_id))
        return recognized


def update_appendage(appendage_id, content):
    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE appendages SET content = ?, updated_at = ? WHERE id = ?
        """, (content, now(), appendage_id))
    return cursor.rowcount > 0


def delete_appendage(appendage_id):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM appendages WHERE id = ?", (appendage_id,))
    return cursor.rowcount > 0


def get_appendage(appendage_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM appendages WHERE id = ?", (appendage_id,)).fetchone()
    return dict(row) if row else None
