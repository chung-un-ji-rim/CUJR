"""게시글 평가: 평점, 일지 미인정(recommendations 테이블), 읽음"""
from database.core import now, get_db
from database.recognition import in_window_sql, is_recognized


def rate_post(post_id, user_hash, score):
    if score not in [i / 2 for i in range(11)]:
        return False

    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO ratings (post_id, user_hash, score, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(post_id, user_hash)
            DO UPDATE SET score = excluded.score, created_at = excluded.created_at
        """, (post_id, user_hash, int(score * 2), now()))
    return cursor.rowcount > 0


def toggle_recommendation(post_id, user_hash):
    with get_db() as conn:
        existing = conn.execute("""
            SELECT id FROM recommendations WHERE post_id = ? AND user_hash = ?
        """, (post_id, user_hash)).fetchone()

        if existing:
            conn.execute("DELETE FROM recommendations WHERE id = ?", (existing["id"],))
            recommended = False
        else:
            conn.execute("""
                INSERT INTO recommendations (post_id, user_hash, created_at)
                VALUES (?, ?, ?)
            """, (post_id, user_hash, now()))
            recommended = True

    return recommended


def get_post_user_actions(post_id, user_hash):
    with get_db() as conn:
        rating = conn.execute("""
            SELECT score FROM ratings WHERE post_id = ? AND user_hash = ?
        """, (post_id, user_hash)).fetchone()
        recommended = conn.execute("""
            SELECT 1 FROM recommendations WHERE post_id = ? AND user_hash = ?
        """, (post_id, user_hash)).fetchone()

    return {
        "rating": rating["score"] / 2 if rating else None,
        "recommended": recommended is not None,
    }


def mark_post_read(post_id, user_hash):
    with get_db() as conn:
        conn.execute("INSERT OR IGNORE INTO post_reads(post_id, user_hash, created_at) VALUES (?, ?, ?)", (post_id, user_hash, now()))


def is_post_recognized(post_id):
    with get_db() as conn:
        row = conn.execute(f"""
            SELECT (SELECT COUNT(*) FROM recommendations r WHERE r.post_id = p.id AND {in_window_sql("r", "p")}) AS unrecognized,
                   (SELECT COUNT(*) FROM post_reads pr WHERE pr.post_id = p.id AND {in_window_sql("pr", "p")}) AS reads
            FROM posts p WHERE p.id = ?
        """, (post_id,)).fetchone()
    return is_recognized(row["unrecognized"], row["reads"])
