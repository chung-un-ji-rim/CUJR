"""DB 연결, 공통 상수, 시각"""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent.parent / "sessions.db"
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
