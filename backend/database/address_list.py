"""로그인 허용 주소록 (users 테이블 기반)"""
import sqlite3

from database.core import now, get_db
from database.users import generate_user_hash


def get_address_list():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT user_hash AS id, email, name, hcu_generation, jirim_generation, created_at
            FROM users ORDER BY created_at DESC
        """).fetchall()

    return [dict(row) for row in rows]


def get_address(email):
    with get_db() as conn:
        row = conn.execute("""
            SELECT user_hash AS id, email, hcu_generation, jirim_generation, created_at
            FROM users WHERE email = ?
        """, (email.strip().lower(),)).fetchone()

    return dict(row) if row else None


def is_allowed_email(email):
    if not email:
        return False

    with get_db() as conn:
        row = conn.execute("""
            SELECT 1 FROM users WHERE email = ?
        """, (email.strip().lower(),)).fetchone()

    return row is not None


def add_address(email, hcu_generation, jirim_generation, name=''):
    email = email.strip().lower()
    hcu_generation = str(hcu_generation).strip()
    jirim_generation = str(jirim_generation).strip()
    name = str(name).strip()

    if not email or not hcu_generation or not jirim_generation:
        raise ValueError("모든 항목을 입력해주세요.")

    user_hash = generate_user_hash(email)

    try:
        with get_db() as conn:
            conn.execute("""
                INSERT INTO users
                (user_hash, email, name, profile_image, created_at, joined_at,
                 member_status, hcu_generation, jirim_generation)
                VALUES (?, ?, ?, '', ?, '', 'active', ?, ?)
            """, (user_hash, email, name, now(), hcu_generation, jirim_generation))
    except sqlite3.IntegrityError:
        raise ValueError("이미 등록된 이메일입니다.")

    return user_hash


def delete_address(user_hash):
    with get_db() as conn:
        conn.execute("DELETE FROM posts WHERE author_hash = ?", (user_hash,))
        conn.execute("DELETE FROM comments WHERE author_hash = ?", (user_hash,))
        conn.execute("DELETE FROM appendages WHERE author_hash = ?", (user_hash,))
        conn.execute("DELETE FROM post_images WHERE uploaded_by = ?", (user_hash,))
        conn.execute("DELETE FROM user_items WHERE user_hash = ?", (user_hash,))
        cursor = conn.execute("DELETE FROM users WHERE user_hash = ?", (user_hash,))

    return cursor.rowcount > 0
