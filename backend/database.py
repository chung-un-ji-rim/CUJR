import hashlib
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

DB_PATH = Path(__file__).resolve().parent / "sessions.db"

POST_TOPICS = [
    "철학·사상", "역사·문명", "언어·문학", "사회",
    "정치·법", "경제·경영", "수학·논리", "자연과학",
    "생명·의학", "기술·공학", "예술·창작",
    "생활·라이프", "취미·여가", "스포츠"
]

SENSITIVE_TYPES = ["politics", "sex", "violence", "crime", "medical"]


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
                is_curator INTEGER NOT NULL DEFAULT 0,
                hidden_sensitive_types TEXT NOT NULL DEFAULT '[]'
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
                sensitive_types TEXT NOT NULL DEFAULT '[]',
                topics TEXT NOT NULL DEFAULT '[]',
                is_temporary INTEGER NOT NULL DEFAULT 0,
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
                appendage_id INTEGER,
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
                appendage_id INTEGER,
                reporter_hash TEXT NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (post_id)
                    REFERENCES posts(id) ON DELETE CASCADE,
                FOREIGN KEY (comment_id)
                    REFERENCES comments(id) ON DELETE CASCADE,
                FOREIGN KEY (appendage_id)
                    REFERENCES appendages(id) ON DELETE CASCADE,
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
                recognized INTEGER NOT NULL DEFAULT 1,
                UNIQUE(post_id, author_hash),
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
            CREATE TABLE IF NOT EXISTS post_reads (
                post_id INTEGER NOT NULL,
                user_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (post_id, user_hash),
                FOREIGN KEY(post_id) REFERENCES posts(id) ON DELETE CASCADE,
                FOREIGN KEY(user_hash) REFERENCES users(user_hash) ON DELETE CASCADE
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS curator_votes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id INTEGER NOT NULL,
                curator_hash TEXT NOT NULL,
                valid INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(post_id, curator_hash),
                FOREIGN KEY(post_id) REFERENCES posts(id) ON DELETE CASCADE,
                FOREIGN KEY(curator_hash) REFERENCES users(user_hash) ON DELETE CASCADE
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS curator_comment_votes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                comment_id INTEGER NOT NULL,
                curator_hash TEXT NOT NULL,
                valid INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(comment_id, curator_hash),
                FOREIGN KEY(comment_id) REFERENCES comments(id) ON DELETE CASCADE,
                FOREIGN KEY(curator_hash) REFERENCES users(user_hash) ON DELETE CASCADE
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS curator_appendage_votes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                appendage_id INTEGER NOT NULL,
                curator_hash TEXT NOT NULL,
                valid INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(appendage_id, curator_hash),
                FOREIGN KEY(appendage_id) REFERENCES appendages(id) ON DELETE CASCADE,
                FOREIGN KEY(curator_hash) REFERENCES users(user_hash) ON DELETE CASCADE
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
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

        comment_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(comments)").fetchall()
        }
        if "appendage_id" not in comment_columns:
            conn.execute("ALTER TABLE comments ADD COLUMN appendage_id INTEGER")
        if "report_count" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN report_count INTEGER NOT NULL DEFAULT 0")
        if "report_blocked" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN report_blocked INTEGER NOT NULL DEFAULT 0")
        if "is_notice" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN is_notice INTEGER NOT NULL DEFAULT 0")
        if "sensitive_types" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN sensitive_types TEXT NOT NULL DEFAULT '[]'")
        if "topics" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN topics TEXT NOT NULL DEFAULT '[]'")
        if "is_temporary" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN is_temporary INTEGER NOT NULL DEFAULT 0")

        if "is_curator" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN is_curator INTEGER NOT NULL DEFAULT 0")
        if "hidden_sensitive_types" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN hidden_sensitive_types TEXT NOT NULL DEFAULT '[]'")

        report_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(reports)").fetchall()
        }
        if "reporter_hash" not in report_columns:
            conn.execute("ALTER TABLE reports ADD COLUMN reporter_hash TEXT NOT NULL DEFAULT ''")
        if "appendage_id" not in report_columns:
            conn.execute("ALTER TABLE reports ADD COLUMN appendage_id INTEGER")

        appendage_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(appendages)").fetchall()
        }
        if "updated_at" not in appendage_columns:
            conn.execute("ALTER TABLE appendages ADD COLUMN updated_at TEXT NOT NULL DEFAULT ''")
        if "author_hash" not in appendage_columns:
            conn.execute("ALTER TABLE appendages ADD COLUMN author_hash TEXT NOT NULL DEFAULT ''")
        if "recognized" not in appendage_columns:
            conn.execute("ALTER TABLE appendages ADD COLUMN recognized INTEGER NOT NULL DEFAULT 1")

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

def create_post(title, content, topic, source_info, tags, author_hash, is_notice=False, sensitive_types=None, topics=None):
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
                    is_notice = ?, sensitive_types = ?, topics = ?, is_temporary = 0
                WHERE id = ?
            """, (title, content, topic, source_info, timestamp, timestamp, is_notice,
                   json.dumps(sensitive_types or []), json.dumps(topics or [topic]), post_id))
        else:
            cursor = conn.execute("""
                INSERT INTO posts
                (title, content, topic, source_info, created_at, updated_at, author_hash, is_notice, sensitive_types, topics)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (title, content, topic, source_info, timestamp, timestamp, author_hash, is_notice,
                   json.dumps(sensitive_types or []), json.dumps(topics or [topic])))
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
    reads = int(post.get("read_count") or 0)
    unrecognized = int(post.get("unrecognized_count") or 0)
    post["journal_recognized"] = reads == 0 or unrecognized / reads <= get_recognition_threshold()
    return post


def get_posts():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT p.id, p.title, p.content, p.topic, p.source_info,
                   p.report_count, p.report_blocked, p.is_notice, p.sensitive_types, p.topics,
                   p.created_at, p.updated_at, p.author_hash, u.email AS author_email,
                   CASE WHEN p.is_notice = 1 THEN '공지' ELSE u.name END AS author_name,
                   u.profile_image AS author_image,
                   (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count,
                   (SELECT COUNT(*) FROM post_reads pr WHERE pr.post_id = p.id) AS read_count,
                   (SELECT COUNT(*) FROM recommendations ur WHERE ur.post_id = p.id) AS unrecognized_count,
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
        rows = conn.execute("""
            SELECT p.id, p.title, p.content, p.topic, p.source_info,
                   p.report_count, p.report_blocked, p.is_notice, p.sensitive_types, p.topics,
                   p.created_at, p.updated_at, p.author_hash, u.email AS author_email,
                   CASE WHEN p.is_notice = 1 THEN '공지' ELSE u.name END AS author_name,
                   u.profile_image AS author_image,
                   (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count,
                   (SELECT COUNT(*) FROM post_reads pr WHERE pr.post_id = p.id) AS read_count,
                   (SELECT COUNT(*) FROM recommendations ur WHERE ur.post_id = p.id) AS unrecognized_count,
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
        row = conn.execute("""
            SELECT p.id, p.title, p.content, p.topic, p.source_info,
                   p.report_count, p.report_blocked, p.is_notice, p.sensitive_types, p.topics,
                   p.created_at, p.updated_at, p.author_hash,
                   u.email AS author_email,
                   CASE WHEN p.is_notice = 1 THEN '공지' ELSE u.name END AS author_name,
                   u.profile_image AS author_image,
                   (SELECT COUNT(*) FROM post_reads pr WHERE pr.post_id = p.id) AS read_count,
                   (SELECT COUNT(*) FROM recommendations ur WHERE ur.post_id = p.id) AS unrecognized_count,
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


def update_post(post_id, title, content, topic, source_info, tags, is_notice=False, sensitive_types=None, topics=None):
    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE posts
            SET title = ?, content = ?, topic = ?, source_info = ?, updated_at = ?, is_notice = ?, sensitive_types = ?, topics = ?
            WHERE id = ?
        """, (title, content, topic, source_info, now(), is_notice, json.dumps(sensitive_types or []), json.dumps(topics or [topic]), post_id))

        conn.execute("DELETE FROM post_tags WHERE post_id = ?", (post_id,))
        normalized_tags = list(dict.fromkeys(tag.strip().lower() for tag in tags if tag and tag.strip()))[:10]

        for tag in normalized_tags:
            conn.execute("INSERT OR IGNORE INTO tags (name, created_at) VALUES (?, ?)", (tag, now()))
            row = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()
            if row:
                conn.execute("INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)", (post_id, row["id"]))

    return cursor.rowcount > 0


# 게시글 임시저장 (사용자당 1개: 새 글 작성 중인 내용)

def temporary_store_post(title, content, topic, source_info, tags, author_hash, is_notice=False, sensitive_types=None, topics=None):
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
                    is_notice = ?, sensitive_types = ?, topics = ?
                WHERE id = ?
            """, (title, content, topic, source_info, timestamp, is_notice,
                   json.dumps(sensitive_types or []), json.dumps(topics or []), post_id))
        else:
            # created_at은 자리 채움용: 정식 게시 때 create_post가 게시 시각으로 덮어씀
            cursor = conn.execute("""
                INSERT INTO posts
                (title, content, topic, source_info, created_at, updated_at, author_hash, is_notice, sensitive_types, topics, is_temporary)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (title, content, topic, source_info, timestamp, timestamp, author_hash, is_notice,
                   json.dumps(sensitive_types or []), json.dumps(topics or [])))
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
            SELECT id, title, content, topic, source_info, is_notice, sensitive_types, topics, updated_at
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
            SELECT p.id, p.title, p.topic, p.report_count, p.report_blocked,
                   p.created_at, u.name AS author_name
            FROM posts p JOIN users u ON u.user_hash = p.author_hash
            WHERE p.report_blocked = 1
            ORDER BY p.report_count DESC, p.created_at DESC
        """).fetchall()
    return [dict(row) for row in rows]


def get_setting(key, default):
    with get_db() as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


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


def cast_curator_comment_vote(comment_id, curator_hash, valid):
    with get_db() as conn:
        conn.execute("""
            INSERT INTO curator_comment_votes(comment_id, curator_hash, valid, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(comment_id, curator_hash)
            DO UPDATE SET valid = excluded.valid, created_at = excluded.created_at
        """, (comment_id, curator_hash, 1 if valid else 0, now()))
        result = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(valid), 0) AS valid FROM curator_comment_votes WHERE comment_id = ?", (comment_id,)).fetchone()
        total = conn.execute("SELECT COUNT(*) AS n FROM users WHERE is_curator = 1").fetchone()["n"]
        complete = total > 0 and result["n"] >= total
        if complete and result["valid"] / result["n"] >= float(get_setting("report_valid_ratio", 0.5)):
            conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
    return complete


def cast_curator_appendage_vote(appendage_id, curator_hash, valid):
    with get_db() as conn:
        conn.execute("""
            INSERT INTO curator_appendage_votes(appendage_id, curator_hash, valid, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(appendage_id, curator_hash)
            DO UPDATE SET valid = excluded.valid, created_at = excluded.created_at
        """, (appendage_id, curator_hash, 1 if valid else 0, now()))
        result = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(valid), 0) AS valid FROM curator_appendage_votes WHERE appendage_id = ?", (appendage_id,)).fetchone()
        total = conn.execute("SELECT COUNT(*) AS n FROM users WHERE is_curator = 1").fetchone()["n"]
        complete = total > 0 and result["n"] >= total
        if complete and result["valid"] / result["n"] >= float(get_setting("report_valid_ratio", 0.5)):
            conn.execute("DELETE FROM appendages WHERE id = ?", (appendage_id,))
    return complete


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


def toggle_appendage_recognition(appendage_id, post_author_hash):
    with get_db() as conn:
        row = conn.execute("SELECT recognized FROM appendages WHERE id = ? AND post_id IN (SELECT id FROM posts WHERE author_hash = ?)", (appendage_id, post_author_hash)).fetchone()
        if not row:
            return None
        recognized = not bool(row["recognized"])
        conn.execute("UPDATE appendages SET recognized = ? WHERE id = ?", (1 if recognized else 0, appendage_id))
        return recognized


def mark_post_read(post_id, user_hash):
    with get_db() as conn:
        conn.execute("INSERT OR IGNORE INTO post_reads(post_id, user_hash, created_at) VALUES (?, ?, ?)", (post_id, user_hash, now()))


def get_recognition_threshold():
    with get_db() as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key = 'recognition_threshold'").fetchone()
    return float(row["value"]) if row else 0.5


def set_app_setting(key, value):
    with get_db() as conn:
        conn.execute("INSERT INTO app_settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, str(value)))


def get_post_recognition_ratio(post_id):
    with get_db() as conn:
        rejected = conn.execute("SELECT COUNT(*) AS n FROM recommendations WHERE post_id = ?", (post_id,)).fetchone()["n"]
        reads = conn.execute("SELECT COUNT(*) AS n FROM post_reads WHERE post_id = ?", (post_id,)).fetchone()["n"]
    return rejected / reads if reads else 0


def is_post_recognized(post_id):
    return get_post_recognition_ratio(post_id) <= get_recognition_threshold()


def get_activity(user_hash):
    with get_db() as conn:
        posts = conn.execute("SELECT id, created_at, topic, topics FROM posts WHERE author_hash = ? AND is_temporary = 0 ORDER BY created_at", (user_hash,)).fetchall()
        responses = conn.execute("""
            SELECT a.created_at, a.recognized, p.topic, p.topics
            FROM appendages a JOIN posts p ON p.id = a.post_id
            WHERE a.author_hash = ? AND a.recognized = 1
            ORDER BY a.created_at
        """, (user_hash,)).fetchall()
    days = {}
    for row in posts:
        if not is_post_recognized(row["id"]):
            continue
        day = row["created_at"][:10]
        days.setdefault(day, {"journals": 0, "responses": 0, "topics": set()})
        days[day]["journals"] += 1
        days[day]["topics"].update(json.loads(row["topics"] or "[]") or [row["topic"]])
    for row in responses:
        day = row["created_at"][:10]
        days.setdefault(day, {"journals": 0, "responses": 0, "topics": set()})
        days[day]["responses"] += 1
        days[day]["topics"].update(json.loads(row["topics"] or "[]") or [row["topic"]])
    weeks = {}
    for day, value in days.items():
        week = datetime.fromisoformat(day).date().isocalendar()[:2]
        weeks.setdefault(week, {"journals": 0, "responses": 0, "topics": set()})
        weeks[week]["journals"] += value["journals"]
        weeks[week]["responses"] += value["responses"]
        weeks[week]["topics"].update(value["topics"])
    result = []
    for day, value in sorted(days.items()):
        week = datetime.fromisoformat(day).date().isocalendar()[:2]
        summary = weeks[week]
        week_status = "pending"
        if week < datetime.now(timezone.utc).date().isocalendar()[:2]:
            week_status = "complete" if summary["journals"] >= 3 and summary["responses"] >= 7 and len(summary["topics"]) >= 3 else "incomplete"
        result.append({"date": day, "journals": value["journals"], "responses": value["responses"], "topics": sorted(value["topics"]), "week_status": week_status})
    return result


def get_curator_vote_status(post_id):
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) AS n FROM users WHERE is_curator = 1").fetchone()["n"]
        votes = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(valid), 0) AS valid FROM curator_votes WHERE post_id = ?", (post_id,)).fetchone()
    return {"total": total, "votes": votes["n"], "valid": votes["valid"], "complete": total > 0 and votes["n"] >= total}


def cast_curator_vote(post_id, curator_hash, valid):
    with get_db() as conn:
        conn.execute("INSERT INTO curator_votes(post_id, curator_hash, valid, created_at) VALUES (?, ?, ?, ?) ON CONFLICT(post_id, curator_hash) DO UPDATE SET valid = excluded.valid, created_at = excluded.created_at", (post_id, curator_hash, 1 if valid else 0, now()))
        status = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(valid), 0) AS valid FROM curator_votes WHERE post_id = ?", (post_id,)).fetchone()
        total = conn.execute("SELECT COUNT(*) AS n FROM users WHERE is_curator = 1").fetchone()["n"]
        complete = total > 0 and status["n"] >= total
        if complete and status["valid"] / status["n"] >= float(get_setting("report_valid_ratio", 0.5)):
            conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    return complete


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
    create_user(email)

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
        user_rows = conn.execute("""
            SELECT user_hash, email, name, profile_image, is_curator
            FROM users ORDER BY name, email
        """).fetchall()
        address_rows = conn.execute("""
            SELECT email FROM address_list ORDER BY email
        """).fetchall()

    candidates = {row["email"].lower(): dict(row) for row in user_rows}
    for row in address_rows:
        email = row["email"].lower()
        candidates.setdefault(email, {
            "user_hash": generate_user_hash(email),
            "email": email,
            "name": "",
            "profile_image": "",
            "is_curator": 0,
        })
    return sorted(candidates.values(), key=lambda item: (item["name"] or "", item["email"]))


def delete_post(post_id):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))

    return cursor.rowcount > 0


def create_comment(post_id, parent_id, content, author_hash, appendage_id=None):
    timestamp = now()

    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO comments
            (post_id, appendage_id, parent_id, content, created_at, updated_at, author_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            post_id, appendage_id, parent_id, content,
            timestamp, timestamp, author_hash
        ))

        return cursor.lastrowid


def get_comments(post_id, appendage_id=None):
    with get_db() as conn:
        if appendage_id is None:
            rows = conn.execute("""
            SELECT
                c.id, c.post_id, c.appendage_id, c.parent_id, c.content,
                c.created_at, c.updated_at, c.author_hash, u.email AS author_email,
                u.name AS author_name,
                u.profile_image AS author_image
            FROM comments c
            JOIN users u ON u.user_hash = c.author_hash
            WHERE c.post_id = ? AND c.appendage_id IS NULL
            ORDER BY c.created_at ASC, c.id ASC
            """, (post_id,)).fetchall()
        else:
            rows = conn.execute("""
            SELECT
                c.id, c.post_id, c.appendage_id, c.parent_id, c.content,
                c.created_at, c.updated_at, c.author_hash, u.email AS author_email,
                u.name AS author_name,
                u.profile_image AS author_image
            FROM comments c
            JOIN users u ON u.user_hash = c.author_hash
            WHERE c.post_id = ? AND c.appendage_id = ?
            ORDER BY c.created_at ASC, c.id ASC
            """, (post_id, appendage_id)).fetchall()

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