"""큐레이터 지정과 신고 심사 투표"""
from database.core import now, get_db
from database.users import generate_user_hash, create_user
from database.settings import get_setting


def set_curator(email, enabled):
    email = email.strip().lower()
    create_user(email)

    with get_db() as conn:
        if enabled:
            conn.execute("UPDATE users SET is_curator = 0")

        cursor = conn.execute("""
            UPDATE users SET is_curator = ? WHERE email = ?
        """, (1 if enabled else 0, email))

    return cursor.rowcount > 0


def is_curator(email):
    with get_db() as conn:
        row = conn.execute("""
            SELECT 1 FROM users WHERE email = ? AND is_curator = 1
        """, (email.strip().lower(),)).fetchone()
    return row is not None


def get_curator_candidates():
    with get_db() as conn:
        user_rows = conn.execute("""
            SELECT user_hash, email, name, profile_image, is_curator
            FROM users ORDER BY name, email
        """).fetchall()
        address_rows = conn.execute("""
            SELECT email FROM address_list ORDER BY email
        """).fetchall()

    candidates = {row["email"].lower(): dict(row) for row in user_rows}
    for row in address_rows:
        email = row["email"].lower()
        candidates.setdefault(email, {
            "user_hash": generate_user_hash(email),
            "email": email,
            "name": "",
            "profile_image": "",
            "is_curator": 0,
        })
    return sorted(candidates.values(), key=lambda item: (item["name"] or "", item["email"]))


def get_curator_vote_status(post_id):
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) AS n FROM users WHERE is_curator = 1").fetchone()["n"]
        votes = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(valid), 0) AS valid FROM curator_votes WHERE post_id = ?", (post_id,)).fetchone()
    return {"total": total, "votes": votes["n"], "valid": votes["valid"], "complete": total > 0 and votes["n"] >= total}


def cast_curator_vote(post_id, curator_hash, valid):
    with get_db() as conn:
        conn.execute("INSERT INTO curator_votes(post_id, curator_hash, valid, created_at) VALUES (?, ?, ?, ?) ON CONFLICT(post_id, curator_hash) DO UPDATE SET valid = excluded.valid, created_at = excluded.created_at", (post_id, curator_hash, 1 if valid else 0, now()))
        status = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(valid), 0) AS valid FROM curator_votes WHERE post_id = ?", (post_id,)).fetchone()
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
        result = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(valid), 0) AS valid FROM curator_comment_votes WHERE comment_id = ?", (comment_id,)).fetchone()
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
        result = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(valid), 0) AS valid FROM curator_appendage_votes WHERE appendage_id = ?", (appendage_id,)).fetchone()
        total = conn.execute("SELECT COUNT(*) AS n FROM users WHERE is_curator = 1").fetchone()["n"]
        complete = total > 0 and result["n"] >= total
        if complete and result["valid"] / result["n"] >= float(get_setting("report_valid_ratio", 0.5)):
            conn.execute("DELETE FROM appendages WHERE id = ?", (appendage_id,))
    return complete
