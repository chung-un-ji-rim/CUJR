"""사용자와 공개 프로필"""
import hashlib
import json
from datetime import datetime, timezone

from database.core import now, get_db


def generate_user_hash(email):
    return hashlib.sha256(
        (email.strip().lower() + "chungunjirim").encode("utf-8")
    ).hexdigest()


def create_user(email, profile_image="", name=""):
    email = email.strip().lower()
    user_hash = generate_user_hash(email)

    with get_db() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO users
            (user_hash, email, name, profile_image, created_at, joined_at, member_status)
            VALUES (?, ?, '', '', ?, ?, 'active')
        """, (user_hash, email, now(), datetime.now(timezone.utc).strftime("%Y-%m-%d")))
        if profile_image:
            conn.execute("""
                UPDATE users SET profile_image = ?
                WHERE user_hash = ? AND (profile_image = '' OR profile_image IS NULL)
            """, (profile_image, user_hash))
        if name:
            conn.execute("""
                UPDATE users SET name = ?
                WHERE user_hash = ? AND (name = '' OR name IS NULL)
            """, (name.strip(), user_hash))

    return user_hash


def get_user_profile(email):
    user_hash = generate_user_hash(email)

    with get_db() as conn:
        row = conn.execute("""
            SELECT user_hash, email, name, profile_image, created_at,
                   joined_at, member_status, hidden_sensitive_types
            FROM users WHERE user_hash = ?
        """, (user_hash,)).fetchone()

    if not row:
        return None
    profile = dict(row)
    try:
        profile["hidden_sensitive_types"] = json.loads(profile.get("hidden_sensitive_types") or "[]")
    except (TypeError, json.JSONDecodeError):
        profile["hidden_sensitive_types"] = []
    return profile


def update_user_profile(email, name, profile_image, hidden_sensitive_types=None):
    user_hash = generate_user_hash(email)

    with get_db() as conn:
        if hidden_sensitive_types is None:
            cursor = conn.execute("""
                UPDATE users SET name = ?, profile_image = ? WHERE user_hash = ?
            """, (name, profile_image, user_hash))
        else:
            cursor = conn.execute("""
                UPDATE users SET name = ?, profile_image = ?, hidden_sensitive_types = ?
                WHERE user_hash = ?
            """, (name, profile_image, json.dumps(hidden_sensitive_types), user_hash))

    return cursor.rowcount > 0


def get_public_profile(user_hash):
    with get_db() as conn:
        row = conn.execute("""
            SELECT u.user_hash, u.email, u.name, u.profile_image,
                   a.hcu_generation, a.jirim_generation
            FROM users u
            LEFT JOIN address_list a ON a.email = u.email
            WHERE u.user_hash = ?
        """, (user_hash,)).fetchone()

    return dict(row) if row else None


def get_public_profile_by_slug(profile_slug):
    with get_db() as conn:
        row = conn.execute("""
            SELECT u.user_hash, u.email, u.name, u.profile_image,
                   a.hcu_generation, a.jirim_generation
            FROM users u
            LEFT JOIN address_list a ON a.email = u.email
            WHERE lower(substr(u.email, 1, instr(u.email, '@') - 1)) = ?
        """, (profile_slug.strip().lower(),)).fetchone()

    return dict(row) if row else None
