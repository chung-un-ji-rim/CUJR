"""DB 연결, 공통 상수, 시각"""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parent.parent
# 서버뿐 아니라 add_local_admin.py 같은 스크립트도 같은 DB를 쓰도록 여기서 .env를 읽는다
# (이미 설정된 환경변수는 덮어쓰지 않음)
load_dotenv(BACKEND_DIR / ".env")

# 배포 서버에서는 DB_PATH로 저장소 밖 경로를 지정한다: sessions.db가 git에 들어 있어 git pull과 충돌하기 때문
DB_PATH = Path(os.getenv("DB_PATH") or BACKEND_DIR / "sessions.db")
POST_TOPICS = [
    "철학·사상", "역사·문명", "언어·문학", "사회",
    "정치·법", "경제·경영", "수학·논리", "자연과학",
    "생명·의학", "기술·공학", "예술·창작",
    "생활·라이프", "취미·여가", "스포츠"
]
SENSITIVE_TYPES = ["politics", "sex", "violence", "crime", "medical"]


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
