"""보관함: 회원이 받은 꾸미기 아이템"""
from database.core import now, get_db

SKIN = "skin"


def get_user_skins(user_hash):
    with get_db() as conn:
        rows = conn.execute("""
            SELECT item_id AS id, acquired_at FROM user_items
            WHERE user_hash = ? AND item_type = ?
            ORDER BY acquired_at
        """, (user_hash, SKIN)).fetchall()
    return [dict(row) for row in rows]


def get_skin_grants():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT user_hash, item_id AS skin_id, acquired_at FROM user_items
            WHERE item_type = ?
        """, (SKIN,)).fetchall()
    return [dict(row) for row in rows]


def grant_skin(user_hash, skin_id):
    """없는 회원이면 False. 이미 받았으면 처음 받은 날짜를 그대로 둔다."""
    with get_db() as conn:
        if not conn.execute("SELECT 1 FROM users WHERE user_hash = ?", (user_hash,)).fetchone():
            return False
        conn.execute("""
            INSERT OR IGNORE INTO user_items (user_hash, item_type, item_id, acquired_at)
            VALUES (?, ?, ?, ?)
        """, (user_hash, SKIN, skin_id, now()))
    return True


def revoke_skin(user_hash, skin_id):
    with get_db() as conn:
        conn.execute("""
            DELETE FROM user_items WHERE user_hash = ? AND item_type = ? AND item_id = ?
        """, (user_hash, SKIN, skin_id))
