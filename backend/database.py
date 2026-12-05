import hashlib
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

DB_PATH = Path(__file__).resolve().parent / "sessions.db"

POST_TOPICS = [
    "철학·사상", "역사·문명", "언어·문학", "사회",
    "정치·법", "경제·경영", "수학·논리", "자연과학",
    "생명·의학", "기술·공학", "예술·창작",
    "생활·라이프스타일", "취미·여가", "스포츠"
]


def now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 30000")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS address_list (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                hcu_generation TEXT NOT NULL,
                jirim_generation TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_hash TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                name TEXT NOT NULL DEFAULT '',
                profile_image TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                joined_at TEXT NOT NULL DEFAULT '',
                member_status TEXT NOT NULL DEFAULT 'active',
                is_curator INTEGER NOT NULL DEFAULT 0
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                topic TEXT NOT NULL,
                source_info TEXT NOT NULL DEFAULT '',
                report_count INTEGER NOT NULL DEFAULT 0,
                report_blocked INTEGER NOT NULL DEFAULT 0,
                is_notice INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                author_hash TEXT NOT NULL,
                FOREIGN KEY(author_hash)
                    REFERENCES users(user_hash)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id INTEGER NOT NULL,
                parent_id INTEGER,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                author_hash TEXT NOT NULL,
                FOREIGN KEY(post_id)
                    REFERENCES posts(id) ON DELETE CASCADE,
                FOREIGN KEY(parent_id)
                    REFERENCES comments(id) ON DELETE CASCADE,
                FOREIGN KEY(author_hash)
                    REFERENCES users(user_hash)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS post_tags (
                post_id INTEGER NOT NULL,
                tag_id INTEGER NOT NULL,
                PRIMARY KEY (post_id, tag_id),
                FOREIGN KEY (post_id)
                    REFERENCES posts(id) ON DELETE CASCADE,
                FOREIGN KEY (tag_id)
                    REFERENCES tags(id) ON DELETE CASCADE
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id INTEGER,
                comment_id INTEGER,
                reporter_hash TEXT NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (post_id)
                    REFERENCES posts(id) ON DELETE CASCADE,
                FOREIGN KEY (comment_id)
                    REFERENCES comments(id) ON DELETE CASCADE,
                FOREIGN KEY (reporter_hash)
                    REFERENCES users(user_hash) ON DELETE CASCADE,
                UNIQUE(post_id, reporter_hash),
                UNIQUE(comment_id, reporter_hash)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id INTEGER NOT NULL,
                user_hash TEXT NOT NULL,
                score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 10),
                created_at TEXT NOT NULL,
                FOREIGN KEY (post_id)
                    REFERENCES posts(id) ON DELETE CASCADE,
                FOREIGN KEY (user_hash)
                    REFERENCES users(user_hash) ON DELETE CASCADE
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id INTEGER NOT NULL,
                user_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (post_id)
                    REFERENCES posts(id) ON DELETE CASCADE,
                FOREIGN KEY (user_hash)
                    REFERENCES users(user_hash) ON DELETE CASCADE,
                UNIQUE(post_id, user_hash)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS appendages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                author_hash TEXT NOT NULL,
                FOREIGN KEY (post_id)
                    REFERENCES posts(id) ON DELETE CASCADE,
                FOREIGN KEY (author_hash)
                    REFERENCES users(user_hash) ON DELETE CASCADE
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS post_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                unique_name TEXT NOT NULL UNIQUE,
                filename TEXT NOT NULL,
                mime_type TEXT NOT NULL,
                image_data BLOB,
                post_id INTEGER,
                draft_key TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                uploaded_by TEXT NOT NULL,
                FOREIGN KEY(uploaded_by)
                    REFERENCES users(user_hash)
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_posts_created
            ON posts(created_at)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_comments_post
            ON comments(post_id, created_at)
        """)

        user_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(users)").fetchall()
        }

        if "joined_at" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN joined_at TEXT NOT NULL DEFAULT ''")

        if "member_status" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN member_status TEXT NOT NULL DEFAULT 'active'")

        post_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(posts)").fetchall()
        }

        if "source_info" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN source_info TEXT NOT NULL DEFAULT ''")
        if "report_count" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN report_count INTEGER NOT NULL DEFAULT 0")
        if "report_blocked" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN report_blocked INTEGER NOT NULL DEFAULT 0")
        if "is_notice" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN is_notice INTEGER NOT NULL DEFAULT 0")

        if "is_curator" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN is_curator INTEGER NOT NULL DEFAULT 0")

        report_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(reports)").fetchall()
        }
        if "reporter_hash" not in report_columns:
            conn.execute("ALTER TABLE reports ADD COLUMN reporter_hash TEXT NOT NULL DEFAULT ''")

        appendage_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(appendages)").fetchall()
        }
        if "updated_at" not in appendage_columns:
            conn.execute("ALTER TABLE appendages ADD COLUMN updated_at TEXT NOT NULL DEFAULT ''")
        if "author_hash" not in appendage_columns:
            conn.execute("ALTER TABLE appendages ADD COLUMN author_hash TEXT NOT NULL DEFAULT ''")

        post_image_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(post_images)").fetchall()
        }
        if "image_data" not in post_image_columns:
            conn.execute("ALTER TABLE post_images ADD COLUMN image_data BLOB")
        if "post_id" not in post_image_columns:
            conn.execute("ALTER TABLE post_images ADD COLUMN post_id INTEGER")
        if "draft_key" not in post_image_columns:
            conn.execute("ALTER TABLE post_images ADD COLUMN draft_key TEXT NOT NULL DEFAULT ''")

        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS uq_ratings_post_user
            ON ratings(post_id, user_hash)
        """)

        conn.execute("""
            UPDATE users
            SET joined_at = CASE
                WHEN joined_at = '' THEN substr(created_at, 1, 10)
                ELSE joined_at
            END,
            member_status = CASE
                WHEN member_status IN ('adapting', 'active', 'dormant', 'exited')
                    THEN member_status
                ELSE 'active'
            END
        """)


# 사용자 hash

def generate_user_hash(email):
    return hashlib.sha256(
        (email.strip().lower() + "chungunjirim").encode("utf-8")
    ).hexdigest()


# 세션

def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(token, email):
    with get_db() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO sessions
            (token_hash, email, created_at)
            VALUES (?, ?, ?)
        """, (hash_token(token), email.strip().lower(), now()))


def get_session(token):
    if not token:
        return None

    with get_db() as conn:
        row = conn.execute("""
            SELECT email FROM sessions WHERE token_hash = ?
        """, (hash_token(token),)).fetchone()

    return row["email"] if row else None


def delete_session(token):
    if token:
        with get_db() as conn:
            conn.execute("""
                DELETE FROM sessions WHERE token_hash = ?
            """, (hash_token(token),))


# 사용자

def create_user(email):
    email = email.strip().lower()
    user_hash = generate_user_hash(email)

    with get_db() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO users
            (user_hash, email, name, profile_image, created_at, joined_at, member_status)
            VALUES (?, ?, '', '', ?, ?, 'active')
        """, (user_hash, email, now(), datetime.now(timezone.utc).strftime("%Y-%m-%d")))

    return user_hash


def get_user_profile(email):
    user_hash = generate_user_hash(email)

    with get_db() as conn:
        row = conn.execute("""
            SELECT user_hash, email, name, profile_image, created_at,
                   joined_at, member_status
            FROM users WHERE user_hash = ?
        """, (user_hash,)).fetchone()

    return dict(row) if row else None


def update_user_profile(email, name, profile_image):
    user_hash = generate_user_hash(email)

    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE users
            SET name = ?, profile_image = ?
            WHERE user_hash = ?
        """, (name, profile_image, user_hash))

    return cursor.rowcount > 0


# 주소록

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


# 게시글

def create_post(title, content, topic, source_info, tags, author_hash, is_notice=False):
    timestamp = now()

    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO posts
            (title, content, topic, source_info, created_at, updated_at, author_hash, is_notice)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (title, content, topic, source_info, timestamp, timestamp, author_hash, is_notice))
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


def get_posts():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT p.id, p.title, p.content, p.topic, p.source_info,
                   p.report_count, p.report_blocked, p.is_notice,
                   p.created_at, p.updated_at, p.author_hash, u.email AS author_email,
                   CASE WHEN p.is_notice = 1 THEN '공지' ELSE u.name END AS author_name,
                   u.profile_image AS author_image,
                   (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count,
                   (SELECT COUNT(*) FROM ratings r WHERE r.post_id = p.id) AS rating_count,
                   (SELECT COALESCE(AVG(r.score) / 2.0, 0) FROM ratings r WHERE r.post_id = p.id) AS rating_average,
                   (SELECT COUNT(*) FROM recommendations rc WHERE rc.post_id = p.id) AS recommendation_count
            FROM posts p
            JOIN users u ON u.user_hash = p.author_hash
            ORDER BY p.created_at DESC, p.id DESC
        """).fetchall()

    result = [dict(row) for row in rows]
    for post in result:
        post.pop("report_count", None)
        post["tags"] = get_post_tags(post["id"])
    return result


def get_posts_by_author(author_hash):
    with get_db() as conn:
        rows = conn.execute("""
            SELECT p.id, p.title, p.content, p.topic, p.source_info,
                   p.report_count, p.report_blocked, p.is_notice,
                   p.created_at, p.updated_at, p.author_hash, u.email AS author_email,
                   CASE WHEN p.is_notice = 1 THEN '공지' ELSE u.name END AS author_name,
                   u.profile_image AS author_image,
                   (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count,
                   (SELECT COUNT(*) FROM ratings r WHERE r.post_id = p.id) AS rating_count,
                   (SELECT COALESCE(AVG(r.score) / 2.0, 0) FROM ratings r WHERE r.post_id = p.id) AS rating_average,
                   (SELECT COUNT(*) FROM recommendations rc WHERE rc.post_id = p.id) AS recommendation_count
            FROM posts p
            JOIN users u ON u.user_hash = p.author_hash
            WHERE p.author_hash = ?
            ORDER BY p.created_at DESC, p.id DESC
        """, (author_hash,)).fetchall()

    result = [dict(row) for row in rows]
    for post in result:
        post.pop("report_count", None)
        post["tags"] = get_post_tags(post["id"])
    return result


def get_post(post_id):
    with get_db() as conn:
        row = conn.execute("""
            SELECT p.id, p.title, p.content, p.topic, p.source_info,
                   p.report_count, p.report_blocked,
                   p.created_at, p.updated_at, p.author_hash,
                   u.email AS author_email,
                   CASE WHEN p.is_notice = 1 THEN '공지' ELSE u.name END AS author_name,
                   u.profile_image AS author_image,
                   (SELECT COUNT(*) FROM ratings r WHERE r.post_id = p.id) AS rating_count,
                   (SELECT COALESCE(AVG(r.score) / 2.0, 0) FROM ratings r WHERE r.post_id = p.id) AS rating_average,
                   (SELECT COUNT(*) FROM recommendations rc WHERE rc.post_id = p.id) AS recommendation_count
            FROM posts p
            JOIN users u ON u.user_hash = p.author_hash
            WHERE p.id = ?
        """, (post_id,)).fetchone()

    if not row:
        return None

    post = dict(row)
    post["tags"] = get_post_tags(post_id)
    return post


def update_post(post_id, title, content, topic, source_info, tags, is_notice=False):
    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE posts
            SET title = ?, content = ?, topic = ?, source_info = ?, updated_at = ?, is_notice = ?
            WHERE id = ?
        """, (title, content, topic, source_info, now(), is_notice, post_id))

        conn.execute("DELETE FROM post_tags WHERE post_id = ?", (post_id,))
        normalized_tags = list(dict.fromkeys(tag.strip().lower() for tag in tags if tag and tag.strip()))[:10]

        for tag in normalized_tags:
            conn.execute("INSERT OR IGNORE INTO tags (name, created_at) VALUES (?, ?)", (tag, now()))
            row = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()
            if row:
                conn.execute("INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)", (post_id, row["id"]))

    return cursor.rowcount > 0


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
        blocked = 1 if count >= 5 else 0
        conn.execute("UPDATE posts SET report_count = ?, report_blocked = ? WHERE id = ?", (count, blocked, post_id))
    return True, None


def clear_post_report(post_id):
    with get_db() as conn:
        conn.execute("DELETE FROM reports WHERE post_id = ?", (post_id,))
        conn.execute("UPDATE posts SET report_count = 0, report_blocked = 0 WHERE id = ?", (post_id,))


def get_reported_posts():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT p.id, p.title, p.topic, p.report_count, p.report_blocked,
                   p.created_at, u.name AS author_name
            FROM posts p JOIN users u ON u.user_hash = p.author_hash
            WHERE p.report_blocked = 1
            ORDER BY p.report_count DESC, p.created_at DESC
        """).fetchall()
    return [dict(row) for row in rows]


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


def get_appendages(post_id):
    with get_db() as conn:
        rows = conn.execute("""
            SELECT a.*, u.email AS author_email, u.name AS author_name, u.profile_image AS author_image
            FROM appendages a
            JOIN users u ON u.user_hash = a.author_hash
            WHERE a.post_id = ?
            ORDER BY a.created_at ASC, a.id ASC
        """, (post_id,)).fetchall()
    return [dict(row) for row in rows]


def create_appendage(post_id, content, author_hash):
    timestamp = now()
    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO appendages (post_id, content, created_at, updated_at, author_hash)
            VALUES (?, ?, ?, ?, ?)
        """, (post_id, content, timestamp, timestamp, author_hash))
    return cursor.lastrowid


def update_appendage(appendage_id, content):
    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE appendages SET content = ?, updated_at = ? WHERE id = ?
        """, (content, now(), appendage_id))
    return cursor.rowcount > 0


def delete_appendage(appendage_id):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM appendages WHERE id = ?", (appendage_id,))
    return cursor.rowcount > 0


def get_appendage(appendage_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM appendages WHERE id = ?", (appendage_id,)).fetchone()
    return dict(row) if row else None


def set_curator(email, enabled):
    email = email.strip().lower()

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
        rows = conn.execute("""
            SELECT user_hash, email, name, profile_image, is_curator
            FROM users ORDER BY name, email
        """).fetchall()
    return [dict(row) for row in rows]


def delete_post(post_id):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))

    return cursor.rowcount > 0


def create_comment(post_id, parent_id, content, author_hash):
    timestamp = now()

    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO comments
            (post_id, parent_id, content, created_at, updated_at, author_hash)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            post_id, parent_id, content,
            timestamp, timestamp, author_hash
        ))

        return cursor.lastrowid


def get_comments(post_id):
    with get_db() as conn:
        rows = conn.execute("""
            SELECT
                c.id, c.post_id, c.parent_id, c.content,
                c.created_at, c.updated_at, c.author_hash, u.email AS author_email,
                u.name AS author_name,
                u.profile_image AS author_image
            FROM comments c
            JOIN users u ON u.user_hash = c.author_hash
            WHERE c.post_id = ?
            ORDER BY c.created_at ASC, c.id ASC
        """, (post_id,)).fetchall()

    return [dict(row) for row in rows]


def get_comment(comment_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM comments WHERE id = ?", (comment_id,)).fetchone()

    return dict(row) if row else None


def update_comment(comment_id, content):
    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE comments
            SET content = ?, updated_at = ?
            WHERE id = ?
        """, (content, now(), comment_id))

    return cursor.rowcount > 0


def delete_comment(comment_id):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))

    return cursor.rowcount > 0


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
