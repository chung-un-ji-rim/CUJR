"""게시글과 태그"""
import json

from database.core import now, get_db
from database.recognition import in_window_sql, is_recognition_open, is_recognized, is_response_open


def create_post(title, content, topic, source_info, tags, author_hash, is_notice=False, sensitive_types=None, topics=None, post_type=""):
    timestamp = now()

    with get_db() as conn:
        draft = conn.execute("""
            SELECT id FROM posts WHERE author_hash = ? AND is_temporary = 1
        """, (author_hash,)).fetchone()

        if draft:
            # 임시저장 행을 정식 게시로 전환: created_at도 게시 시각으로 확정
            post_id = draft["id"]
            conn.execute("""
                UPDATE posts
                SET title = ?, content = ?, topic = ?, source_info = ?, created_at = ?, updated_at = ?,
                    is_notice = ?, sensitive_types = ?, topics = ?, post_type = ?, is_temporary = 0
                WHERE id = ?
            """, (title, content, topic, source_info, timestamp, timestamp, is_notice,
                   json.dumps(sensitive_types or []), json.dumps(topics or [topic]), post_type, post_id))
        else:
            cursor = conn.execute("""
                INSERT INTO posts
                (title, content, topic, source_info, created_at, updated_at, author_hash, is_notice, sensitive_types, topics, post_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (title, content, topic, source_info, timestamp, timestamp, author_hash, is_notice,
                   json.dumps(sensitive_types or []), json.dumps(topics or [topic]), post_type))
            post_id = cursor.lastrowid

        conn.execute("DELETE FROM post_tags WHERE post_id = ?", (post_id,))
        normalized_tags = list(dict.fromkeys(tag.strip().lower() for tag in tags if tag and tag.strip()))[:10]

        for tag in normalized_tags:
            conn.execute("INSERT OR IGNORE INTO tags (name, created_at) VALUES (?, ?)", (tag, now()))
            row = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()
            if row:
                conn.execute("INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)", (post_id, row["id"]))

        return post_id


def replace_post_tags(post_id, tags):
    tags = list(dict.fromkeys(tag.strip().lower() for tag in tags if tag and tag.strip()))[:10]

    with get_db() as conn:
        conn.execute("DELETE FROM post_tags WHERE post_id = ?", (post_id,))

        for tag in tags:
            conn.execute("INSERT OR IGNORE INTO tags (name, created_at) VALUES (?, ?)", (tag, now()))
            row = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()
            if row:
                conn.execute("INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)", (post_id, row["id"]))


def get_post_tags(post_id):
    with get_db() as conn:
        rows = conn.execute("""
            SELECT t.name
            FROM post_tags pt
            JOIN tags t ON t.id = pt.tag_id
            WHERE pt.post_id = ?
            ORDER BY pt.tag_id
        """, (post_id,)).fetchall()
    return [row["name"] for row in rows]


def _decode_post(post):
    post["tags"] = get_post_tags(post["id"])
    for field in ("sensitive_types", "topics"):
        try: post[field] = json.loads(post.get(field) or "[]")
        except (TypeError, json.JSONDecodeError): post[field] = []
    post["journal_recognized"] = is_recognized(post["unrecognized_count"], post.pop("window_read_count"))
    post["recognition_open"] = is_recognition_open(post["created_at"])
    post["response_open"] = is_response_open(post["created_at"])
    return post


def get_posts():
    with get_db() as conn:
        rows = conn.execute(f"""
            SELECT p.id, p.title, p.content, p.topic, p.source_info,
                   p.report_count, p.report_blocked, p.is_notice, p.sensitive_types, p.topics, p.post_type,
                   p.created_at, p.updated_at, p.author_hash, u.email AS author_email,
                   CASE WHEN p.is_notice = 1 THEN '공지' ELSE u.name END AS author_name,
                   u.profile_image AS author_image,
                   (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count,
                   (SELECT COUNT(*) FROM post_reads pr WHERE pr.post_id = p.id) AS read_count,
                   (SELECT COUNT(*) FROM post_reads wr WHERE wr.post_id = p.id AND {in_window_sql("wr", "p")}) AS window_read_count,
                   (SELECT COUNT(*) FROM recommendations ur WHERE ur.post_id = p.id AND {in_window_sql("ur", "p")}) AS unrecognized_count,
                   (SELECT COUNT(*) FROM ratings r WHERE r.post_id = p.id) AS rating_count,
                   (SELECT COALESCE(AVG(r.score) / 2.0, 0) FROM ratings r WHERE r.post_id = p.id) AS rating_average,
                   (SELECT COUNT(*) FROM recommendations rc WHERE rc.post_id = p.id) AS recommendation_count
            FROM posts p
            JOIN users u ON u.user_hash = p.author_hash
            WHERE p.is_temporary = 0
            ORDER BY p.created_at DESC, p.id DESC
        """).fetchall()

    result = [dict(row) for row in rows]
    for post in result:
        post.pop("report_count", None)
        _decode_post(post)
    return result


def get_posts_by_author(author_hash):
    with get_db() as conn:
        rows = conn.execute(f"""
            SELECT p.id, p.title, p.content, p.topic, p.source_info,
                   p.report_count, p.report_blocked, p.is_notice, p.sensitive_types, p.topics, p.post_type,
                   p.created_at, p.updated_at, p.author_hash, u.email AS author_email,
                   CASE WHEN p.is_notice = 1 THEN '공지' ELSE u.name END AS author_name,
                   u.profile_image AS author_image,
                   (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count,
                   (SELECT COUNT(*) FROM post_reads pr WHERE pr.post_id = p.id) AS read_count,
                   (SELECT COUNT(*) FROM post_reads wr WHERE wr.post_id = p.id AND {in_window_sql("wr", "p")}) AS window_read_count,
                   (SELECT COUNT(*) FROM recommendations ur WHERE ur.post_id = p.id AND {in_window_sql("ur", "p")}) AS unrecognized_count,
                   (SELECT COUNT(*) FROM ratings r WHERE r.post_id = p.id) AS rating_count,
                   (SELECT COALESCE(AVG(r.score) / 2.0, 0) FROM ratings r WHERE r.post_id = p.id) AS rating_average,
                   (SELECT COUNT(*) FROM recommendations rc WHERE rc.post_id = p.id) AS recommendation_count
            FROM posts p
            JOIN users u ON u.user_hash = p.author_hash
            WHERE p.author_hash = ? AND p.is_temporary = 0
            ORDER BY p.created_at DESC, p.id DESC
        """, (author_hash,)).fetchall()

    result = [dict(row) for row in rows]
    for post in result:
        post.pop("report_count", None)
        _decode_post(post)
    return result


def get_post(post_id):
    with get_db() as conn:
        row = conn.execute(f"""
            SELECT p.id, p.title, p.content, p.topic, p.source_info,
                   p.report_count, p.report_blocked, p.is_notice, p.sensitive_types, p.topics, p.post_type,
                   p.created_at, p.updated_at, p.author_hash,
                   u.email AS author_email,
                   CASE WHEN p.is_notice = 1 THEN '공지' ELSE u.name END AS author_name,
                   u.profile_image AS author_image,
                   (SELECT COUNT(*) FROM post_reads pr WHERE pr.post_id = p.id) AS read_count,
                   (SELECT COUNT(*) FROM post_reads wr WHERE wr.post_id = p.id AND {in_window_sql("wr", "p")}) AS window_read_count,
                   (SELECT COUNT(*) FROM recommendations ur WHERE ur.post_id = p.id AND {in_window_sql("ur", "p")}) AS unrecognized_count,
                   (SELECT COUNT(*) FROM ratings r WHERE r.post_id = p.id) AS rating_count,
                   (SELECT COALESCE(AVG(r.score) / 2.0, 0) FROM ratings r WHERE r.post_id = p.id) AS rating_average,
                   (SELECT COUNT(*) FROM recommendations rc WHERE rc.post_id = p.id) AS recommendation_count
            FROM posts p
            JOIN users u ON u.user_hash = p.author_hash
            WHERE p.id = ? AND p.is_temporary = 0
        """, (post_id,)).fetchone()

    if not row:
        return None

    post = dict(row)
    _decode_post(post)
    return post


def update_post(post_id, title, content, topic, source_info, tags, is_notice=False, sensitive_types=None, topics=None, post_type=""):
    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE posts
            SET title = ?, content = ?, topic = ?, source_info = ?, updated_at = ?, is_notice = ?, sensitive_types = ?, topics = ?,
                post_type = ?
            WHERE id = ?
        """, (title, content, topic, source_info, now(), is_notice, json.dumps(sensitive_types or []), json.dumps(topics or [topic]),
              post_type, post_id))

        conn.execute("DELETE FROM post_tags WHERE post_id = ?", (post_id,))
        normalized_tags = list(dict.fromkeys(tag.strip().lower() for tag in tags if tag and tag.strip()))[:10]

        for tag in normalized_tags:
            conn.execute("INSERT OR IGNORE INTO tags (name, created_at) VALUES (?, ?)", (tag, now()))
            row = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()
            if row:
                conn.execute("INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)", (post_id, row["id"]))

    return cursor.rowcount > 0


def delete_post(post_id):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))

    return cursor.rowcount > 0
