"""사용자와 공개 프로필"""
import hashlib
import json

from database.core import now, get_db, local_today
from database.profile_images import image_version, profile_image_sql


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
        """, (user_hash, email, now(), local_today().isoformat()))
        if profile_image:
            conn.execute("""
                UPDATE users SET profile_image = ?, profile_image_version = ?
                WHERE user_hash = ? AND (profile_image = '' OR profile_image IS NULL)
            """, (profile_image, image_version(profile_image), user_hash))
        if name:
            conn.execute("""
                UPDATE users SET name = ?
                WHERE user_hash = ? AND (name = '' OR name IS NULL)
            """, (name.strip(), user_hash))

    return user_hash


def get_user_profile(email):
    user_hash = generate_user_hash(email)

    with get_db() as conn:
        row = conn.execute(f"""
            SELECT user_hash, email, name, {profile_image_sql("users")} AS profile_image, created_at,
                   joined_at, member_status, hidden_sensitive_types,
                   hcu_generation, jirim_generation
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


def update_user_profile(email, name, profile_image=None, hidden_sensitive_types=None):
    """profile_image와 hidden_sensitive_types는 None이면 그대로 둔다."""
    fields = {"name": name}
    if profile_image is not None:
        fields["profile_image"] = profile_image
        fields["profile_image_version"] = image_version(profile_image)
    if hidden_sensitive_types is not None:
        fields["hidden_sensitive_types"] = json.dumps(hidden_sensitive_types)

    with get_db() as conn:
        cursor = conn.execute(
            f"UPDATE users SET {', '.join(f'{field} = ?' for field in fields)} WHERE user_hash = ?",
            (*fields.values(), generate_user_hash(email)),
        )

    return cursor.rowcount > 0


def get_public_profile(user_hash):
    with get_db() as conn:
        row = conn.execute(f"""
            SELECT user_hash, email, name, {profile_image_sql("users")} AS profile_image,
                   hcu_generation, jirim_generation
            FROM users WHERE user_hash = ?
        """, (user_hash,)).fetchone()

    return dict(row) if row else None


def get_public_profile_by_slug(profile_slug):
    with get_db() as conn:
        row = conn.execute(f"""
            SELECT user_hash, email, name, {profile_image_sql("users")} AS profile_image,
                   hcu_generation, jirim_generation
            FROM users
            WHERE lower(substr(email, 1, instr(email, '@') - 1)) = ?
        """, (profile_slug.strip().lower(),)).fetchone()

    return dict(row) if row else None
