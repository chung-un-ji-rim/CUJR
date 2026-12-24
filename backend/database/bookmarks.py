"""저장한 글 (본인만 볼 수 있는 모음)"""
from database.core import now, get_db
from database.posts import get_posts


def add_bookmark(post_id, user_hash):
    with get_db() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO bookmarks (post_id, user_hash, created_at)
            VALUES (?, ?, ?)
        """, (post_id, user_hash, now()))


def remove_bookmark(post_id, user_hash):
    with get_db() as conn:
        conn.execute("""
            DELETE FROM bookmarks WHERE post_id = ? AND user_hash = ?
        """, (post_id, user_hash))


def is_bookmarked(post_id, user_hash):
    with get_db() as conn:
        row = conn.execute("""
            SELECT 1 FROM bookmarks WHERE post_id = ? AND user_hash = ?
        """, (post_id, user_hash)).fetchone()
    return row is not None


def get_bookmarked_posts(user_hash):
    """저장한 글을 최근에 저장한 순서로 돌려준다."""
    with get_db() as conn:
        rows = conn.execute("""
            SELECT post_id FROM bookmarks
            WHERE user_hash = ?
            ORDER BY created_at DESC, post_id DESC
        """, (user_hash,)).fetchall()

    if not rows:
        return []
    posts = {post["id"]: post for post in get_posts()}
    return [posts[row["post_id"]] for row in rows if row["post_id"] in posts]
