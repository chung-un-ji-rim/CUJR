"""리스폰스"""
from database.core import now, get_db
from database.posts import get_posts


def get_appendages(post_id):
    """인정된 리스폰스를 먼저, 그 안에서는 쓴 순서로 돌려준다."""
    with get_db() as conn:
        rows = conn.execute("""
            SELECT a.*, u.email AS author_email, u.name AS author_name, u.profile_image AS author_image
            FROM appendages a
            JOIN users u ON u.user_hash = a.author_hash
            WHERE a.post_id = ?
            ORDER BY a.recognized DESC, a.created_at ASC, a.id ASC
        """, (post_id,)).fetchall()
    return [dict(row) for row in rows]


def get_responded_posts(author_hash):
    """내가 리스폰스를 단 원글을 최근에 단 순서로 돌려준다. 내 리스폰스는 my_response에 담는다."""
    with get_db() as conn:
        rows = conn.execute("""
            SELECT post_id, content, recognized, created_at FROM appendages
            WHERE author_hash = ?
            ORDER BY created_at DESC, id DESC
        """, (author_hash,)).fetchall()

    if not rows:
        return []
    posts = {post["id"]: post for post in get_posts()}
    return [
        {**posts[row["post_id"]], "my_response": {
            "content": row["content"], "recognized": bool(row["recognized"]), "created_at": row["created_at"],
        }}
        for row in rows if row["post_id"] in posts
    ]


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
