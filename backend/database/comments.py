"""댓글·대댓글"""
from database.core import now, get_db
from database.profile_images import profile_image_sql


def create_comment(post_id, parent_id, content, author_hash, appendage_id=None):
    timestamp = now()

    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO comments
            (post_id, appendage_id, parent_id, content, created_at, updated_at, author_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            post_id, appendage_id, parent_id, content,
            timestamp, timestamp, author_hash
        ))

        return cursor.lastrowid


def get_comments(post_id, appendage_id=None):
    with get_db() as conn:
        if appendage_id is None:
            rows = conn.execute(f"""
            SELECT
                c.id, c.post_id, c.appendage_id, c.parent_id, c.content,
                c.created_at, c.updated_at, c.author_hash, u.email AS author_email,
                u.name AS author_name,
                {profile_image_sql("u")} AS author_image
            FROM comments c
            JOIN users u ON u.user_hash = c.author_hash
            WHERE c.post_id = ? AND c.appendage_id IS NULL
            ORDER BY c.created_at ASC, c.id ASC
            """, (post_id,)).fetchall()
        else:
            rows = conn.execute(f"""
            SELECT
                c.id, c.post_id, c.appendage_id, c.parent_id, c.content,
                c.created_at, c.updated_at, c.author_hash, u.email AS author_email,
                u.name AS author_name,
                {profile_image_sql("u")} AS author_image
            FROM comments c
            JOIN users u ON u.user_hash = c.author_hash
            WHERE c.post_id = ? AND c.appendage_id = ?
            ORDER BY c.created_at ASC, c.id ASC
            """, (post_id, appendage_id)).fetchall()

    return [dict(row) for row in rows]


def get_appendage_comments(post_id):
    """글에 달린 모든 리스폰스의 댓글을 {리스폰스 번호: [댓글]}로 돌려준다."""
    with get_db() as conn:
        rows = conn.execute(f"""
            SELECT
                c.id, c.post_id, c.appendage_id, c.parent_id, c.content,
                c.created_at, c.updated_at, c.author_hash, u.email AS author_email,
                u.name AS author_name,
                {profile_image_sql("u")} AS author_image
            FROM comments c
            JOIN users u ON u.user_hash = c.author_hash
            WHERE c.post_id = ? AND c.appendage_id IS NOT NULL
            ORDER BY c.created_at ASC, c.id ASC
        """, (post_id,)).fetchall()

    comments = {}
    for row in rows:
        comments.setdefault(row["appendage_id"], []).append(dict(row))
    return comments


def get_comment(comment_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM comments WHERE id = ?", (comment_id,)).fetchone()

    return dict(row) if row else None


def update_comment(comment_id, content):
    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE comments
            SET content = ?, updated_at = ?
            WHERE id = ?
        """, (content, now(), comment_id))

    return cursor.rowcount > 0


def delete_comment(comment_id):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))

    return cursor.rowcount > 0
