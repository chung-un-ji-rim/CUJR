"""게시글 임시저장 (사용자당 1개)"""
import json

from database.core import now, get_db
from database.posts import get_post_tags


def temporary_store_post(title, content, topic, source_info, tags, author_hash, is_notice=False, sensitive_types=None, topics=None, post_type=""):
    timestamp = now()
    with get_db() as conn:
        row = conn.execute("""
            SELECT id FROM posts WHERE author_hash = ? AND is_temporary = 1
        """, (author_hash,)).fetchone()

        if row:
            post_id = row["id"]
            conn.execute("""
                UPDATE posts
                SET title = ?, content = ?, topic = ?, source_info = ?, updated_at = ?,
                    is_notice = ?, sensitive_types = ?, topics = ?, post_type = ?
                WHERE id = ?
            """, (title, content, topic, source_info, timestamp, is_notice,
                   json.dumps(sensitive_types or []), json.dumps(topics or []), post_type, post_id))
        else:
            # created_at은 자리 채움용: 정식 게시 때 create_post가 게시 시각으로 덮어씀
            cursor = conn.execute("""
                INSERT INTO posts
                (title, content, topic, source_info, created_at, updated_at, author_hash, is_notice, sensitive_types, topics,
                 post_type, is_temporary)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (title, content, topic, source_info, timestamp, timestamp, author_hash, is_notice,
                   json.dumps(sensitive_types or []), json.dumps(topics or []), post_type))
            post_id = cursor.lastrowid

        conn.execute("DELETE FROM post_tags WHERE post_id = ?", (post_id,))
        normalized_tags = list(dict.fromkeys(tag.strip().lower() for tag in tags if tag and tag.strip()))[:10]
        for tag in normalized_tags:
            conn.execute("INSERT OR IGNORE INTO tags (name, created_at) VALUES (?, ?)", (tag, timestamp))
            tag_row = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()
            if tag_row:
                conn.execute("INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)", (post_id, tag_row["id"]))

        return post_id


def delete_temporary_post(author_hash):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM posts WHERE author_hash = ? AND is_temporary = 1", (author_hash,))
    return cursor.rowcount > 0


def get_temporary_post(author_hash):
    with get_db() as conn:
        row = conn.execute("""
            SELECT id, title, content, topic, source_info, is_notice, sensitive_types, topics, post_type, updated_at
            FROM posts WHERE author_hash = ? AND is_temporary = 1
        """, (author_hash,)).fetchone()
    if not row:
        return None
    post = dict(row)
    post["tags"] = get_post_tags(post["id"])
    for field in ("sensitive_types", "topics"):
        try: post[field] = json.loads(post.get(field) or "[]")
        except (TypeError, json.JSONDecodeError): post[field] = []
    return post
