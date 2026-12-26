"""Google 로그인, 미리보기 로그인, 로그아웃, 현재 사용자"""
import secrets
from urllib.parse import urlsplit

from flask import Blueprint, request, jsonify, redirect, current_app, url_for

from database.sessions import create_session, delete_session
from database.users import create_user, get_user_profile
from database.address_list import is_allowed_email
from database.curator import is_curator
from api.common import (
    is_admin_email,
    require_login,
    SESSION_COOKIE,
)

auth_bp = Blueprint("auth", __name__)

SESSION_MAX_AGE = 60 * 60 * 24 * 7


def start_session(response, email):
    """세션을 만들고 쿠키를 response에 붙인다."""
    session_token = secrets.token_urlsafe(32)
    create_session(session_token, email)
    response.set_cookie(
        SESSION_COOKIE,
        session_token,
        httponly=True,
        secure=current_app.config["COOKIE_SECURE"],
        samesite="Lax",
        max_age=SESSION_MAX_AGE,
        path="/"
    )
    return response


@auth_bp.route("/api/auth/options")
def get_auth_options():
    """로그인 화면이 어떤 로그인 버튼을 보여줄지"""
    return jsonify({
        "google_login": current_app.extensions["google"] is not None,
        "preview_login": current_app.config["PREVIEW_LOGIN"],
    })


@auth_bp.route("/auth/preview", methods=["POST"])
def preview_login():
    """미리보기 서버 전용: 구글 로그인 없이 공용 게스트 계정으로 로그인"""
    if not current_app.config["PREVIEW_LOGIN"]:
        return jsonify({"error": "사용할 수 없는 기능입니다."}), 404

    email = current_app.config["PREVIEW_EMAIL"]
    create_user(email, name="미리보기")
    return start_session(jsonify({"message": "미리보기 계정으로 로그인되었습니다."}), email)


def should_login_on_frontend_url():
    """FRONTEND_URL이 아닌 주소(예: localhost:4173)로 연 화면에서 로그인을 눌렀는지.

    구글은 등록된 콜백 주소만 허용하고, 로그인 후에는 FRONTEND_URL로 돌아가므로 로그인도 거기서 시작해야 한다.
    화면과 API가 같은 주소일 때만 해당한다: 개발 서버(:5173 → :5000)처럼 주소가 다르면
    FRONTEND_URL에 /auth가 없을 수 있어 넘기지 않는다. 넘어간 뒤에는 Referer와 Host가 달라 반복되지 않는다.
    """
    frontend = urlsplit(current_app.config["FRONTEND_URL"])
    page_host = urlsplit(request.headers.get("Referer", "")).netloc
    return (
        frontend.hostname not in ("localhost", "127.0.0.1")
        and page_host == request.host
        and request.host != frontend.netloc
    )


@auth_bp.route("/auth/google")
def google_login():
    google = current_app.extensions["google"]
    if google is None:
        return redirect(current_app.config["FRONTEND_URL"] + "/?error=login_failed")
    if should_login_on_frontend_url():
        return redirect(current_app.config["FRONTEND_URL"].rstrip("/") + "/auth/google")
    if current_app.config["SERVE_FRONTEND"]:
        # 화면과 API가 같은 주소다. 호스팅의 프록시 헤더에 기대지 않고 공개 주소로 만든다
        redirect_uri = current_app.config["FRONTEND_URL"].rstrip("/") + url_for("auth.google_callback")
    else:
        redirect_uri = url_for("auth.google_callback", _external=True)
    # select_account: 매번 구글 계정 선택 화면을 띄운다.
    # 없으면 구글이 마지막 계정으로 자동 로그인해서, 허용되지 않은 계정으로 실패한 뒤 다른 계정을 고를 수 없다.
    return google.authorize_redirect(redirect_uri, prompt="select_account")


@auth_bp.route("/auth/google/callback")
def google_callback():
    google = current_app.extensions["google"]

    try:
        token = google.authorize_access_token()
        userinfo = token.get("userinfo")

        if not userinfo:
            userinfo = google.get("userinfo").json()

        email = userinfo.get("email", "").strip().lower()
        verified = userinfo.get("email_verified", False)

        if not email or verified not in (True, "true", "True", 1):
            return redirect(current_app.config["FRONTEND_URL"] + "/?error=invalid_email")

        if not is_allowed_email(email):
            return redirect(current_app.config["FRONTEND_URL"] + "/?error=not_allowed")

        # 이름은 본명만 쓰므로 구글 표시 이름(별명일 수 있음)으로 채우지 않는다
        create_user(email, userinfo.get("picture", ""))

        return start_session(redirect(current_app.config["FRONTEND_URL"] + "/home"), email)

    except Exception:
        current_app.logger.exception("Google 로그인 오류")
        return redirect(current_app.config["FRONTEND_URL"] + "/?error=login_failed")


@auth_bp.route("/api/me")
def get_me():
    email, error = require_login()
    if error:
        return error

    profile = get_user_profile(email)

    if not profile:
        create_user(email)
        profile = get_user_profile(email)

    return jsonify({
        "email": email,
        "user_hash": profile["user_hash"],
        "name": profile["name"],
        "profile_image": profile["profile_image"],
        "joined_at": profile["joined_at"],
        "member_status": profile["member_status"],
        "is_admin": is_admin_email(email),
        "is_curator": is_curator(email),
        "hidden_sensitive_types": profile.get("hidden_sensitive_types", [])
    })


@auth_bp.route("/auth/logout", methods=["POST"])
def logout():
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        delete_session(token)

    response = jsonify({"message": "로그아웃되었습니다."})
    response.delete_cookie(SESSION_COOKIE, path="/", samesite="Lax")
    return response
