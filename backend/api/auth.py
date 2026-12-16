"""Google 로그인, 로그아웃, 현재 사용자"""
import secrets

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


@auth_bp.route("/auth/google")
def google_login():
    google = current_app.extensions["google"]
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

        create_user(email, userinfo.get("picture", ""), userinfo.get("name", ""))

        session_token = secrets.token_urlsafe(32)
        create_session(session_token, email)

        response = redirect(current_app.config["FRONTEND_URL"] + "/home")
        response.set_cookie(
            SESSION_COOKIE,
            session_token,
            httponly=True,
            secure=current_app.config["COOKIE_SECURE"],
            samesite="Lax",
            max_age=60 * 60 * 24 * 7,
            path="/"
        )
        return response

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
