"""리스폰스"""
from database.core import now, get_db
from database.posts import find_post_rows, get_post_summaries
from database.profile_images import profile_image_sql


def get_appendages(post_id):
    """인정된 리스폰스를 먼저, 그 안에서는 쓴 순서로 돌려준다."""
    with get_db() as conn:
        rows = conn.execute(f"""
            SELECT a.*, u.email AS author_email, u.name AS author_name, {profile_image_sql("u")} AS author_image
            FROM appendages a
            JOIN users u ON u.user_hash = a.author_hash
            WHERE a.post_id = ?
            ORDER BY a.recognized DESC, a.created_at ASC, a.id ASC
        """, (post_id,)).fetchall()
    return [dict(row) for row in rows]


def get_responded_posts(author_hash, limit, offset, **filters):
    """내가 리스폰스를 단 원글을 최근에 단 순서로 돌려준다: (posts, total_count). 내 리스폰스는 my_response에 담는다."""
    rows, total_count = find_post_rows(
        limit, offset, author_hash,
        columns="p.id, a.content, a.recognized, a.created_at",
        join="JOIN appendages a ON a.post_id = p.id AND a.author_hash = ?",
        join_params=(author_hash,),
        order="a.created_at DESC, a.id DESC",
        **filters,
    )
    posts = get_post_summaries(row["id"] for row in rows)
    return [
        {**posts[row["id"]], "my_response": {
            "content": row["content"], "recognized": bool(row["recognized"]), "created_at": row["created_at"],
        }}
        for row in rows if row["id"] in posts
    ], total_count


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
