"""신고"""
import sqlite3

from database.core import now, get_db
from database.settings import get_setting


def report_post(post_id, reporter_hash, reason):
    with get_db() as conn:
        try:
            conn.execute("""
                INSERT INTO reports (post_id, reporter_hash, reason, created_at)
                VALUES (?, ?, ?, ?)
            """, (post_id, reporter_hash, reason, now()))
        except sqlite3.IntegrityError:
            return False, '이미 신고한 게시글입니다.'

        count = conn.execute("SELECT COUNT(*) AS count FROM reports WHERE post_id = ?", (post_id,)).fetchone()["count"]
        blocked = 1 if count >= int(float(get_setting("report_trigger_count", 2))) else 0
        conn.execute("UPDATE posts SET report_count = ?, report_blocked = ? WHERE id = ?", (count, blocked, post_id))
    return True, None


def clear_post_report(post_id):
    with get_db() as conn:
        conn.execute("DELETE FROM reports WHERE post_id = ?", (post_id,))
        conn.execute("UPDATE posts SET report_count = 0, report_blocked = 0 WHERE id = ?", (post_id,))


def get_reported_posts():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT p.id, p.title, p.post_type, p.topic, p.report_count, p.report_blocked,
                   p.created_at, u.name AS author_name
            FROM posts p JOIN users u ON u.user_hash = p.author_hash
            WHERE p.report_blocked = 1
            ORDER BY p.report_count DESC, p.created_at DESC
        """).fetchall()
    return [dict(row) for row in rows]


def report_comment(comment_id, reporter_hash, reason):
    with get_db() as conn:
        try:
            conn.execute("INSERT INTO reports(comment_id, reporter_hash, reason, created_at) VALUES (?, ?, ?, ?)", (comment_id, reporter_hash, reason, now()))
        except sqlite3.IntegrityError:
            return False, "이미 신고한 항목입니다."
    return True, None


def report_appendage(appendage_id, reporter_hash, reason):
    with get_db() as conn:
        try:
            conn.execute("INSERT INTO reports(appendage_id, reporter_hash, reason, created_at) VALUES (?, ?, ?, ?)", (appendage_id, reporter_hash, reason, now()))
        except sqlite3.IntegrityError:
            return False, "이미 신고한 항목입니다."
    return True, None


def get_reported_comments():
    threshold = int(float(get_setting("report_trigger_count", 2)))
    with get_db() as conn:
        rows = conn.execute("""
            SELECT c.id, c.post_id, c.content, c.created_at, u.name AS author_name,
                   COUNT(r.id) AS report_count
            FROM comments c JOIN users u ON u.user_hash = c.author_hash
            JOIN reports r ON r.comment_id = c.id
            GROUP BY c.id
            HAVING COUNT(r.id) >= ?
            ORDER BY report_count DESC, c.created_at DESC
        """, (threshold,)).fetchall()
    return [dict(row) for row in rows]


def get_reported_appendages():
    threshold = int(float(get_setting("report_trigger_count", 2)))
    with get_db() as conn:
        rows = conn.execute("""
            SELECT a.id, a.post_id, a.content, a.created_at, u.name AS author_name,
                   COUNT(r.id) AS report_count
            FROM appendages a JOIN users u ON u.user_hash = a.author_hash
            JOIN reports r ON r.appendage_id = a.id
            GROUP BY a.id
            HAVING COUNT(r.id) >= ?
            ORDER BY report_count DESC, a.created_at DESC
        """, (threshold,)).fetchall()
    return [dict(row) for row in rows]


def clear_comment_reports(comment_id):
    with get_db() as conn:
        conn.execute("DELETE FROM reports WHERE comment_id = ?", (comment_id,))


def clear_appendage_reports(appendage_id):
    with get_db() as conn:
        conn.execute("DELETE FROM reports WHERE appendage_id = ?", (appendage_id,))
