"""DB 연결과 시각 도우미 (글 설정은 backend/post_settings.py)"""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent.parent / "sessions.db"


# 한국은 서머타임이 없어서 고정 오프셋으로 충분하다 (Windows에서 tzdata 설치 불필요)
KST = timezone(timedelta(hours=9), "KST")


def now():
    return datetime.now(timezone.utc).isoformat()


def local_date(timestamp):
    """UTC ISO 시각 문자열을 한국 날짜 문자열(YYYY-MM-DD)로 바꾼다."""
    moment = datetime.fromisoformat(timestamp)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(KST).date().isoformat()


def local_today():
    return datetime.now(KST).date()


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
