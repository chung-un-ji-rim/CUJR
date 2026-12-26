"""테이블 생성과 마이그레이션 (서버 시작 시 init_db)"""
import hashlib

from database.core import get_db
from database.profile_images import image_version


def _user_hash(email):
    return hashlib.sha256((email.strip().lower() + "chungunjirim").encode()).hexdigest()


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
            CREATE TABLE IF NOT EXISTS users (
                user_hash TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                name TEXT NOT NULL DEFAULT '',
                profile_image TEXT NOT NULL DEFAULT '',
                profile_image_version TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                joined_at TEXT NOT NULL DEFAULT '',
                member_status TEXT NOT NULL DEFAULT 'active',
                is_curator INTEGER NOT NULL DEFAULT 0,
                hidden_sensitive_types TEXT NOT NULL DEFAULT '[]',
                hcu_generation TEXT NOT NULL DEFAULT '',
                jirim_generation TEXT NOT NULL DEFAULT '' -- 폐지됨. 기존 DB와 맞추려고 남겨 두며 쓰지 않는다
            )
        """)

        # 회원이 받은 꾸미기 아이템. 모두가 가진 기본 테마는 저장하지 않는다
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_items (
                user_hash TEXT NOT NULL,
                item_type TEXT NOT NULL,
                item_id TEXT NOT NULL,
                acquired_at TEXT NOT NULL,
                PRIMARY KEY(user_hash, item_type, item_id)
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
                post_type TEXT NOT NULL DEFAULT '',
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
            CREATE TABLE IF NOT EXISTS bookmarks (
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
        if "post_type" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN post_type TEXT NOT NULL DEFAULT ''")

        if "is_curator" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN is_curator INTEGER NOT NULL DEFAULT 0")
        if "hidden_sensitive_types" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN hidden_sensitive_types TEXT NOT NULL DEFAULT '[]'")
        if "hcu_generation" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN hcu_generation TEXT NOT NULL DEFAULT ''")
        if "jirim_generation" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN jirim_generation TEXT NOT NULL DEFAULT ''")

        if "profile_image_version" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN profile_image_version TEXT NOT NULL DEFAULT ''")
        for row in conn.execute("""
            SELECT user_hash, profile_image FROM users
            WHERE profile_image_version = '' AND profile_image LIKE 'data:%'
        """).fetchall():
            conn.execute(
                "UPDATE users SET profile_image_version = ? WHERE user_hash = ?",
                (image_version(row["profile_image"]), row["user_hash"]),
            )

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
                WHEN joined_at = '' THEN date(created_at, '+9 hours')
                ELSE joined_at
            END,
            member_status = CASE
                WHEN member_status IN ('adapting', 'active', 'dormant', 'exited')
                    THEN member_status
                ELSE 'active'
            END
        """)

        # address_list → users 일회성 마이그레이션
        has_address_list = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='address_list'"
        ).fetchone()

        if has_address_list:
            rows = conn.execute(
                "SELECT email, hcu_generation, jirim_generation, created_at FROM address_list"
            ).fetchall()
            for row in rows:
                uh = _user_hash(row["email"])
                conn.execute("""
                    INSERT OR IGNORE INTO users
                    (user_hash, email, name, profile_image, created_at, joined_at,
                     member_status, hcu_generation, jirim_generation)
                    VALUES (?, ?, '', '', ?, ?, 'active', ?, ?)
                """, (uh, row["email"], row["created_at"],
                      row["created_at"][:10], row["hcu_generation"], row["jirim_generation"]))
                conn.execute("""
                    UPDATE users SET hcu_generation = ?, jirim_generation = ?
                    WHERE email = ?
                """, (row["hcu_generation"], row["jirim_generation"], row["email"]))

            # 2410으로 시작하는 계정 삭제 (연관 데이터 포함)
            users_2410 = conn.execute(
                "SELECT user_hash FROM users WHERE email LIKE '2410%'"
            ).fetchall()
            for u in users_2410:
                uh = u["user_hash"]
                conn.execute("DELETE FROM posts WHERE author_hash = ?", (uh,))
                conn.execute("DELETE FROM comments WHERE author_hash = ?", (uh,))
                conn.execute("DELETE FROM appendages WHERE author_hash = ?", (uh,))
                conn.execute("DELETE FROM post_images WHERE uploaded_by = ?", (uh,))
            conn.execute("DELETE FROM users WHERE email LIKE '2410%'")

            conn.execute("DROP TABLE address_list")
