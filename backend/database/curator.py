"""큐레이터 지정과 신고 심사 투표"""
from database.core import now, get_db
from database.profile_images import profile_image_sql
from database.users import create_user
from database.settings import get_setting


# 동시에 지정할 수 있는 큐레이터 수 (기능 명세서 2장)
MAX_CURATORS = 2
# 임기가 끝난 큐레이터의 표가 새 큐레이터의 표를 대신하지 않게, 지금 큐레이터의 표만 센다
CURRENT_CURATORS = "curator_hash IN (SELECT user_hash FROM users WHERE is_curator = 1)"


def set_curator(email, enabled):
    """권한을 바꿨으면 True. 정원이 찼거나 없는 회원이면 False."""
    email = email.strip().lower()
    create_user(email)

    with get_db() as conn:
        # 두 명이 동시에 지정해도 정원을 넘지 않도록 확인과 변경을 한 문장으로 한다
        cursor = conn.execute("""
            UPDATE users SET is_curator = ?1
            WHERE email = ?2
              AND (?1 = 0 OR is_curator = 1 OR (SELECT COUNT(*) FROM users WHERE is_curator = 1) < ?3)
        """, (1 if enabled else 0, email, MAX_CURATORS))

    return cursor.rowcount > 0


def is_curator(email):
    with get_db() as conn:
        row = conn.execute("""
            SELECT 1 FROM users WHERE email = ? AND is_curator = 1
        """, (email.strip().lower(),)).fetchone()
    return row is not None


def get_curator_names():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT COALESCE(NULLIF(name, ''), email) AS name FROM users WHERE is_curator = 1 ORDER BY name
        """).fetchall()
    return [row["name"] for row in rows]


def get_curator_candidates():
    with get_db() as conn:
        rows = conn.execute(f"""
            SELECT user_hash, email, name, {profile_image_sql("users")} AS profile_image, is_curator
            FROM users ORDER BY name, email
        """).fetchall()

    return [dict(row) for row in rows]


def get_curator_vote_status(post_id):
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) AS n FROM users WHERE is_curator = 1").fetchone()["n"]
        votes = conn.execute(f"SELECT COUNT(*) AS n, COALESCE(SUM(valid), 0) AS valid FROM curator_votes WHERE post_id = ? AND {CURRENT_CURATORS}", (post_id,)).fetchone()
    return {"total": total, "votes": votes["n"], "valid": votes["valid"], "complete": total > 0 and votes["n"] >= total}


def cast_curator_vote(post_id, curator_hash, valid):
    with get_db() as conn:
        conn.execute("INSERT INTO curator_votes(post_id, curator_hash, valid, created_at) VALUES (?, ?, ?, ?) ON CONFLICT(post_id, curator_hash) DO UPDATE SET valid = excluded.valid, created_at = excluded.created_at", (post_id, curator_hash, 1 if valid else 0, now()))
        status = conn.execute(f"SELECT COUNT(*) AS n, COALESCE(SUM(valid), 0) AS valid FROM curator_votes WHERE post_id = ? AND {CURRENT_CURATORS}", (post_id,)).fetchone()
        total = conn.execute("SELECT COUNT(*) AS n FROM users WHERE is_curator = 1").fetchone()["n"]
        complete = total > 0 and status["n"] >= total
        if complete and status["valid"] / status["n"] >= float(get_setting("report_valid_ratio", 0.5)):
            conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    return complete


def cast_curator_comment_vote(comment_id, curator_hash, valid):
    with get_db() as conn:
        conn.execute("""
            INSERT INTO curator_comment_votes(comment_id, curator_hash, valid, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(comment_id, curator_hash)
            DO UPDATE SET valid = excluded.valid, created_at = excluded.created_at
        """, (comment_id, curator_hash, 1 if valid else 0, now()))
        result = conn.execute(f"SELECT COUNT(*) AS n, COALESCE(SUM(valid), 0) AS valid FROM curator_comment_votes WHERE comment_id = ? AND {CURRENT_CURATORS}", (comment_id,)).fetchone()
        total = conn.execute("SELECT COUNT(*) AS n FROM users WHERE is_curator = 1").fetchone()["n"]
        complete = total > 0 and result["n"] >= total
        if complete and result["valid"] / result["n"] >= float(get_setting("report_valid_ratio", 0.5)):
            conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
    return complete


def cast_curator_appendage_vote(appendage_id, curator_hash, valid):
    with get_db() as conn:
        conn.execute("""
            INSERT INTO curator_appendage_votes(appendage_id, curator_hash, valid, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(appendage_id, curator_hash)
            DO UPDATE SET valid = excluded.valid, created_at = excluded.created_at
        """, (appendage_id, curator_hash, 1 if valid else 0, now()))
        result = conn.execute(f"SELECT COUNT(*) AS n, COALESCE(SUM(valid), 0) AS valid FROM curator_appendage_votes WHERE appendage_id = ? AND {CURRENT_CURATORS}", (appendage_id,)).fetchone()
        total = conn.execute("SELECT COUNT(*) AS n FROM users WHERE is_curator = 1").fetchone()["n"]
        complete = total > 0 and result["n"] >= total
        if complete and result["valid"] / result["n"] >= float(get_setting("report_valid_ratio", 0.5)):
            conn.execute("DELETE FROM appendages WHERE id = ?", (appendage_id,))
    return complete
