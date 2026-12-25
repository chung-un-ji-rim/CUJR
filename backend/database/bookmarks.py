"""저장한 글 (본인만 볼 수 있는 모음)"""
from database.core import now, get_db
from database.posts import find_posts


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


def get_bookmarked_posts(user_hash, limit, offset, **filters):
    """저장한 글을 최근에 저장한 순서로 돌려준다: (posts, total_count)"""
    return find_posts(
        limit, offset, user_hash,
        join="JOIN bookmarks b ON b.post_id = p.id AND b.user_hash = ?",
        join_params=(user_hash,),
        order="b.created_at DESC, b.post_id DESC",
        **filters,
    )
