"""게시글 이미지"""
import sqlite3

from database.core import now, get_db


def register_post_image(unique_name, filename, mime_type, image_data, uploader_hash, draft_key="", post_id=None):
    with get_db() as conn:
        try:
            conn.execute("""
                INSERT INTO post_images
                (unique_name, filename, mime_type, image_data, post_id, draft_key, created_at, uploaded_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                unique_name.strip(), filename, mime_type, sqlite3.Binary(image_data),
                post_id, draft_key.strip(), now(), uploader_hash
            ))
        except sqlite3.IntegrityError:
            return False
    return True


def get_post_images(uploader_hash=None, draft_key="", post_id=None):
    with get_db() as conn:
        if post_id is not None:
            rows = conn.execute("""
                SELECT unique_name, filename, mime_type, created_at
                FROM post_images WHERE post_id = ?
                ORDER BY created_at DESC, id DESC
            """, (post_id,)).fetchall()
        elif draft_key:
            rows = conn.execute("""
                SELECT unique_name, filename, mime_type, created_at
                FROM post_images WHERE uploaded_by = ? AND draft_key = ?
                ORDER BY created_at DESC, id DESC
            """, (uploader_hash, draft_key)).fetchall()
        elif uploader_hash:
            rows = conn.execute("""
                SELECT unique_name, filename, mime_type, created_at
                FROM post_images
                WHERE uploaded_by = ? AND post_id IS NULL AND draft_key = ''
                ORDER BY created_at DESC, id DESC
            """, (uploader_hash,)).fetchall()
        else:
            rows = conn.execute("""
                SELECT unique_name, filename, mime_type, created_at
                FROM post_images ORDER BY created_at DESC, id DESC
            """).fetchall()
    return [dict(row) for row in rows]


def get_post_image(unique_name):
    with get_db() as conn:
        row = conn.execute("""
            SELECT unique_name, filename, mime_type, image_data
            FROM post_images WHERE unique_name = ?
        """, (unique_name.strip(),)).fetchone()
    return dict(row) if row else None


def assign_post_images(draft_key, post_id, uploader_hash):
    with get_db() as conn:
        conn.execute("""
            UPDATE post_images
            SET post_id = ?, draft_key = ''
            WHERE draft_key = ? AND uploaded_by = ?
        """, (post_id, draft_key, uploader_hash))


def delete_post_image(unique_name, uploader_hash):
    with get_db() as conn:
        row = conn.execute("""
            SELECT unique_name FROM post_images
            WHERE unique_name = ? AND uploaded_by = ?
        """, (unique_name.strip(), uploader_hash)).fetchone()
        if not row:
            return None

        conn.execute("""
            DELETE FROM post_images
            WHERE unique_name = ? AND uploaded_by = ?
        """, (unique_name.strip(), uploader_hash))

    return row["unique_name"]
