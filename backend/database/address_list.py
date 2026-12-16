"""로그인 허용 주소록"""
import sqlite3

from database.core import now, get_db


def get_address_list():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT id, email, hcu_generation, jirim_generation, created_at
            FROM address_list ORDER BY id DESC
        """).fetchall()

    return [dict(row) for row in rows]


def get_address(email):
    with get_db() as conn:
        row = conn.execute("""
            SELECT id, email, hcu_generation, jirim_generation, created_at
            FROM address_list WHERE email = ?
        """, (email.strip().lower(),)).fetchone()

    return dict(row) if row else None


def is_allowed_email(email):
    if not email:
        return False

    with get_db() as conn:
        row = conn.execute("""
            SELECT 1 FROM address_list WHERE email = ?
        """, (email.strip().lower(),)).fetchone()

    return row is not None


def add_address(email, hcu_generation, jirim_generation):
    email = email.strip().lower()
    hcu_generation = str(hcu_generation).strip()
    jirim_generation = str(jirim_generation).strip()

    if not email or not hcu_generation or not jirim_generation:
        raise ValueError("모든 항목을 입력해주세요.")

    try:
        with get_db() as conn:
            cursor = conn.execute("""
                INSERT INTO address_list
                (email, hcu_generation, jirim_generation, created_at)
                VALUES (?, ?, ?, ?)
            """, (email, hcu_generation, jirim_generation, now()))

            return cursor.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError("이미 등록된 이메일입니다.")


def delete_address(address_id):
    with get_db() as conn:
        cursor = conn.execute("""
            DELETE FROM address_list WHERE id = ?
        """, (address_id,))

    return cursor.rowcount > 0
