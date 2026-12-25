"""API 공통: 상수와 인증·검증 도우미 (여러 기능 모듈에서 함께 씀)"""
import os

from flask import request, jsonify

from database.sessions import get_session


ADMIN_EMAILS = ("jirimdev@gmail.com", "jangmyeong706@gmail.com")
POST_LIST_LIMIT = 30
SESSION_COOKIE = "cj_session"
POST_IMAGE_DIR = os.path.join(os.path.dirname(__file__), "uploads", "post_images")
os.makedirs(POST_IMAGE_DIR, exist_ok=True)


def local_admin_emails():
    # 로컬 개발용 관리자: backend/.env의 LOCAL_ADMIN_EMAILS (쉼표로 구분, git에 안 올라감)
    # app.py가 auth를 import한 뒤에 .env를 읽으므로, 모듈 로드 시점이 아니라 호출 시점에 읽는다.
    return tuple(item.strip() for item in os.getenv("LOCAL_ADMIN_EMAILS", "").split(",") if item.strip())


def is_admin_email(email):
    return isinstance(email, str) and email.strip().casefold() in {
        admin.casefold() for admin in ADMIN_EMAILS + local_admin_emails()
    }


def get_current_email():
    token = request.cookies.get(SESSION_COOKIE)
    return get_session(token) if token else None


def require_admin():
    email = get_current_email()

    if not email:
        return None, (jsonify({"error": "로그인이 필요합니다."}), 401)

    if not is_admin_email(email):
        return None, (jsonify({"error": "관리자 권한이 필요합니다."}), 403)

    return email, None


def require_login():
    email = get_current_email()

    if not email:
        return None, (jsonify({"error": "로그인이 필요합니다."}), 401)

    return email, None


def validate_text(value, max_length):
    return (
        isinstance(value, str)
        and bool(value.strip())
        and len(value.strip()) <= max_length
    )


def get_post_offset():
    raw_offset = request.args.get("offset", "0")
    try:
        offset = int(raw_offset)
    except (TypeError, ValueError):
        return None, (jsonify({"error": "게시글 시작 위치가 올바르지 않습니다."}), 400)
    if not 0 <= offset < 2**63:  # SQLite 정수 범위
        return None, (jsonify({"error": "게시글 시작 위치가 올바르지 않습니다."}), 400)
    return offset, None
