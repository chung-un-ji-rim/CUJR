import secrets
import requests
import os
from datetime import date
from werkzeug.utils import secure_filename

from flask import (
    Blueprint, request, jsonify, redirect,
    current_app, url_for, Response
)

from database import (
    create_session, get_session, delete_session,
    is_allowed_email, get_address_list, add_address,
    delete_address, get_address, get_public_profile, get_public_profile_by_slug, create_user,
    get_user_profile, update_user_profile,
    generate_user_hash, POST_TOPICS, SENSITIVE_TYPES,
    create_post, get_posts, get_posts_by_author, get_post, update_post,
    delete_post, create_comment, get_comments,
    get_comment, update_comment, delete_comment,
    replace_post_tags, report_post, clear_post_report,
    get_reported_posts, rate_post, toggle_recommendation,
    report_comment, report_appendage, get_reported_comments, get_reported_appendages,
    cast_curator_comment_vote, cast_curator_appendage_vote,
    get_post_user_actions, get_appendages, create_appendage,
    update_appendage, delete_appendage, get_appendage,
    set_curator, is_curator, get_curator_candidates,
    mark_post_read, get_activity, toggle_appendage_recognition,
    get_recognition_threshold, get_post_recognition_ratio, get_setting, set_app_setting, cast_curator_vote,
    register_post_image, get_post_images, get_post_image,
    delete_post_image, assign_post_images, temporary_store_post, get_temporary_post,
    delete_temporary_post
)

auth = Blueprint("auth", __name__)

ADMIN_EMAILS = ("jirimdev@gmail.com", "jangmyeong706@gmail.com", "ryno21030@gmail.com")
POST_LIST_LIMIT = 30
SESSION_COOKIE = "cj_session"
POST_IMAGE_DIR = os.path.join(os.path.dirname(__file__), "uploads", "post_images")
os.makedirs(POST_IMAGE_DIR, exist_ok=True)


def is_admin_email(email):
    return isinstance(email, str) and email.strip().casefold() in {
        admin.casefold() for admin in ADMIN_EMAILS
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
    if offset < 0:
        return None, (jsonify({"error": "게시글 시작 위치가 올바르지 않습니다."}), 400)
    return offset, None


# Google 로그인

@auth.route("/auth/google")
def google_login():
    google = current_app.extensions["google"]
    redirect_uri = url_for("auth.google_callback", _external=True)
    return google.authorize_redirect(redirect_uri)


@auth.route("/auth/google/callback")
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


# 현재 사용자

@auth.route("/api/me")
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


# 계정 설정

@auth.route("/api/account", methods=["PUT"])
def update_account():
    email, error = require_login()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    name = data.get("name")
    profile_image = data.get("profile_image", "")
    hidden_sensitive_types = data.get("hidden_sensitive_types", [])

    if not validate_text(name, 30):
        return jsonify({"error": "이름은 1~30자로 입력해주세요."}), 400

    if not isinstance(profile_image, str):
        return jsonify({"error": "사진 형식이 올바르지 않습니다."}), 400

    if not isinstance(hidden_sensitive_types, list) or any(item not in SENSITIVE_TYPES for item in hidden_sensitive_types):
        return jsonify({"error": "민감 콘텐츠 설정이 올바르지 않습니다."}), 400
    hidden_sensitive_types = list(dict.fromkeys(hidden_sensitive_types))

    if len(profile_image) > 7 * 1024 * 1024:
        return jsonify({"error": "사진 용량이 너무 큽니다."}), 413

    if profile_image and not profile_image.startswith((
        "data:image/jpeg;base64,",
        "data:image/png;base64,",
        "data:image/webp;base64,",
        "data:image/gif;base64,"
    )):
        return jsonify({"error": "지원하지 않는 이미지 형식입니다."}), 400

    create_user(email)
    update_user_profile(email, name.strip(), profile_image, hidden_sensitive_types)

    return jsonify({"message": "프로필이 저장되었습니다."})


# 로그아웃

@auth.route("/auth/logout", methods=["POST"])
def logout():
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        delete_session(token)

    response = jsonify({"message": "로그아웃되었습니다."})
    response.delete_cookie(SESSION_COOKIE, path="/", samesite="Lax")
    return response


# 관리자 주소록

@auth.route("/api/admin/address-list", methods=["GET"])
def admin_get_address_list():
    _, error = require_admin()
    if error:
        return error
    return jsonify({"address_list": get_address_list()})


@auth.route("/api/admin/address-list", methods=["POST"])
def admin_add_address():
    _, error = require_admin()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    values = [
        data.get("email"),
        data.get("hcu_generation"),
        data.get("jirim_generation")
    ]

    if not all(isinstance(v, str) and v.strip() for v in values):
        return jsonify({"error": "모든 항목을 입력해주세요."}), 400

    try:
        address_id = add_address(*values)
        return jsonify({"message": "등록되었습니다.", "id": address_id}), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 409


@auth.route("/api/admin/address-list/<int:address_id>", methods=["DELETE"])
def admin_delete_address(address_id):
    _, error = require_admin()
    if error:
        return error

    for admin_email in ADMIN_EMAILS:
        admin = get_address(admin_email)
        if admin and admin["id"] == address_id:
            return jsonify({"error": "관리자 계정은 삭제할 수 없습니다."}), 403

    if not delete_address(address_id):
        return jsonify({"error": "계정을 찾을 수 없습니다."}), 404

    return jsonify({"message": "삭제되었습니다."})


# 게시글 목록

@auth.route("/api/posts", methods=["GET"])
def api_get_posts():
    email, error = require_login()
    if error:
        return error

    topic = request.args.get("topic")
    before = request.args.get("before")
    offset, error = get_post_offset()
    if error:
        return error

    if topic and topic not in POST_TOPICS:
        return jsonify({"error": "잘못된 주제입니다."}), 400
    if before:
        try:
            date.fromisoformat(before)
        except ValueError:
            return jsonify({"error": "기준 날짜 형식이 올바르지 않습니다."}), 400

    user_hash = generate_user_hash(email)
    hidden = set((get_user_profile(email) or {}).get("hidden_sensitive_types", []))
    posts = [post for post in get_posts() if post["author_hash"] == user_hash or not hidden.intersection(post.get("sensitive_types", []))]

    if before:
        posts = [post for post in posts if post["created_at"][:10] <= before]
    if topic:
        posts = [post for post in posts if post["topic"] == topic]
    total_count = len(posts)
    posts = posts[offset:offset + POST_LIST_LIMIT]

    return jsonify({"posts": posts, "topics": POST_TOPICS, "has_more": offset + len(posts) < total_count, "total_count": total_count})


# 내 게시글 목록
@auth.route("/api/my/posts", methods=["GET"])
def api_get_my_posts():
    email, error = require_login()
    if error:
        return error

    topic = request.args.get("topic")
    before = request.args.get("before")
    offset, error = get_post_offset()
    if error:
        return error
    if topic and topic not in POST_TOPICS:
        return jsonify({"error": "잘못된 주제입니다."}), 400
    if before:
        try:
            date.fromisoformat(before)
        except ValueError:
            return jsonify({"error": "기준 날짜 형식이 올바르지 않습니다."}), 400

    posts = get_posts_by_author(generate_user_hash(email))
    if before:
        posts = [post for post in posts if post["created_at"][:10] <= before]
    if topic:
        posts = [post for post in posts if post["topic"] == topic]
    total_count = len(posts)
    posts = posts[offset:offset + POST_LIST_LIMIT]

    return jsonify({"posts": posts, "topics": POST_TOPICS, "has_more": offset + len(posts) < total_count, "total_count": total_count})


# 게시글 작성

@auth.route("/api/posts", methods=["POST"])
def api_create_post():
    email, error = require_login()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    title = data.get("title")
    content = data.get("content")
    topic = data.get("topic")
    source_info = data.get("source_info", "")
    tags = data.get("tags", [])
    is_notice = data.get("is_notice", False)
    sensitive_types = data.get("sensitive_types", [])
    topics = data.get("topics", [topic])
    if not isinstance(topics, list) or not 1 <= len(topics) <= 3 or any(item not in POST_TOPICS for item in topics):
        return jsonify({"error": "대분야는 1~3개를 선택해야 합니다."}), 400
    topics = list(dict.fromkeys(topics))
    topic = topics[0]

    if not validate_text(title, 100):
        return jsonify({"error": "제목은 1~100자로 입력해주세요."}), 400

    if not validate_text(content, 20000):
        return jsonify({"error": "내용을 확인해주세요."}), 400

    if topic not in POST_TOPICS:
        return jsonify({"error": "올바른 주제를 선택해주세요."}), 400

    if not isinstance(source_info, str) or len(source_info) > 5000:
        return jsonify({"error": "출처 정보는 5000자 이하로 입력해주세요."}), 400

    if not isinstance(tags, list) or len(tags) > 10:
        return jsonify({"error": "태그는 최대 10개까지 입력할 수 있습니다."}), 400

    if any(not isinstance(tag, str) or len(tag.strip()) > 30 for tag in tags):
        return jsonify({"error": "각 태그는 1~30자로 입력해주세요."}), 400

    if not isinstance(is_notice, bool):
        return jsonify({"error": "공지 설정이 올바르지 않습니다."}), 400

    if not isinstance(sensitive_types, list) or any(item not in SENSITIVE_TYPES for item in sensitive_types):
        return jsonify({"error": "민감 콘텐츠 유형이 올바르지 않습니다."}), 400
    sensitive_types = list(dict.fromkeys(sensitive_types))

    if is_notice and not is_admin_email(email):
        return jsonify({"error": "공지글은 완장만 작성할 수 있습니다."}), 403

    user_hash = generate_user_hash(email)
    post_id = create_post(title.strip(), content.strip(), topic, source_info.strip(), tags, user_hash, is_notice, sensitive_types, topics)
    draft_key = data.get("draft_key", "").strip()
    if draft_key:
        assign_post_images(draft_key, post_id, user_hash)

    return jsonify({"message": "게시글이 작성되었습니다.", "id": post_id}), 201


# 게시글 상세

@auth.route("/api/posts/<int:post_id>", methods=["GET"])
def api_get_post(post_id):
    email, error = require_login()
    if error:
        return error

    post = get_post(post_id)
    if not post:
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    viewer_hash = generate_user_hash(email)
    mark_post_read(post_id, viewer_hash)
    hidden = set((get_user_profile(email) or {}).get("hidden_sensitive_types", []))
    if post["author_hash"] != viewer_hash and hidden.intersection(post.get("sensitive_types", [])):
        return jsonify({"error": "이 게시글은 설정한 민감 콘텐츠 유형에 따라 숨겨져 있습니다."}), 404

    actions = get_post_user_actions(post_id, viewer_hash)
    return jsonify({"post": post, "actions": actions})


# 게시글 수정

@auth.route("/api/posts/<int:post_id>", methods=["PUT"])
def api_update_post(post_id):
    email, error = require_login()
    if error:
        return error

    post = get_post(post_id)
    if not post:
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    if post["author_hash"] != generate_user_hash(email):
        return jsonify({"error": "작성자만 수정할 수 있습니다."}), 403

    data = request.get_json(silent=True) or {}
    title = data.get("title")
    content = data.get("content")
    topic = data.get("topic")
    source_info = data.get("source_info", "")
    tags = data.get("tags", [])
    is_notice = data.get("is_notice", bool(post.get("is_notice", 0)))
    sensitive_types = data.get("sensitive_types", post.get("sensitive_types", []))
    topics = data.get("topics", post.get("topics", [topic]))
    if not isinstance(topics, list) or not 1 <= len(topics) <= 3 or any(item not in POST_TOPICS for item in topics):
        return jsonify({"error": "대분야는 1~3개를 선택해야 합니다."}), 400
    topics = list(dict.fromkeys(topics))
    topic = topics[0]

    if not validate_text(title, 100):
        return jsonify({"error": "제목은 1~100자로 입력해주세요."}), 400

    if not validate_text(content, 20000):
        return jsonify({"error": "내용을 확인해주세요."}), 400

    if topic not in POST_TOPICS:
        return jsonify({"error": "올바른 주제를 선택해주세요."}), 400

    if not isinstance(source_info, str) or len(source_info) > 5000:
        return jsonify({"error": "출처 정보는 5000자 이하로 입력해주세요."}), 400

    if not isinstance(tags, list) or len(tags) > 10:
        return jsonify({"error": "태그는 최대 10개까지 입력할 수 있습니다."}), 400

    if any(not isinstance(tag, str) or len(tag.strip()) > 30 for tag in tags):
        return jsonify({"error": "각 태그는 1~30자로 입력해주세요."}), 400

    if not isinstance(is_notice, bool):
        return jsonify({"error": "공지 설정이 올바르지 않습니다."}), 400

    if not isinstance(sensitive_types, list) or any(item not in SENSITIVE_TYPES for item in sensitive_types):
        return jsonify({"error": "민감 콘텐츠 유형이 올바르지 않습니다."}), 400
    sensitive_types = list(dict.fromkeys(sensitive_types))

    if is_notice and not is_admin_email(email):
        return jsonify({"error": "공지글은 완장만 작성할 수 있습니다."}), 403

    update_post(post_id, title.strip(), content.strip(), topic, source_info.strip(), tags, is_notice, sensitive_types, topics)
    return jsonify({"message": "게시글이 수정되었습니다."})


# 게시글 삭제

@auth.route("/api/posts/<int:post_id>", methods=["DELETE"])
def api_delete_post(post_id):
    email, error = require_login()
    if error:
        return error

    post = get_post(post_id)
    if not post:
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    if post["author_hash"] != generate_user_hash(email):
        return jsonify({"error": "작성자만 삭제할 수 있습니다."}), 403

    delete_post(post_id)
    return jsonify({"message": "게시글이 삭제되었습니다."})

# 게시글 임시저장 (새 글 작성 중, 사용자당 1개)
# 정식 작성과 달리 빈 칸을 허용한다. 다만 길이·형식 제한은 정식 작성과 같다.
# 정식 게시는 /api/posts POST가 이 임시저장 행을 정식 글로 전환한다 (create_post).

@auth.route("/api/posts/temporary", methods=["POST"])
def api_store_temporary_post():
    email, error = require_login()
    if error:
        return error

    # force=True: 창을 닫을 때 보내는 keepalive 요청은 CORS 사전요청을 피하려고
    # Content-Type을 text/plain으로 보내므로, 헤더와 상관없이 JSON으로 읽는다.
    data = request.get_json(silent=True, force=True) or {}
    title = data.get("title") or ""
    content = data.get("content") or ""
    source_info = data.get("source_info") or ""
    tags = data.get("tags") or []
    is_notice = data.get("is_notice", False)
    sensitive_types = data.get("sensitive_types") or []
    topics = data.get("topics") or []

    if not isinstance(title, str) or len(title) > 100:
        return jsonify({"error": "제목은 100자 이하로 입력해주세요."}), 400

    if not isinstance(content, str) or len(content) > 20000:
        return jsonify({"error": "내용은 20000자 이하로 입력해주세요."}), 400

    # 제목·본문을 모두 비우고 나갔다면 사용자가 그 글을 버린 것: 기존 임시저장을 지운다
    if not title.strip() and not content.strip():
        delete_temporary_post(generate_user_hash(email))
        return jsonify({"message": "임시저장이 비워졌습니다.", "id": None})

    if not isinstance(topics, list) or len(topics) > 3 or any(item not in POST_TOPICS for item in topics):
        return jsonify({"error": "대분야는 최대 3개까지 선택할 수 있습니다."}), 400
    topics = list(dict.fromkeys(topics))
    topic = topics[0] if topics else ""

    if not isinstance(source_info, str) or len(source_info) > 5000:
        return jsonify({"error": "출처 정보는 5000자 이하로 입력해주세요."}), 400

    if not isinstance(tags, list) or len(tags) > 10:
        return jsonify({"error": "태그는 최대 10개까지 입력할 수 있습니다."}), 400

    if any(not isinstance(tag, str) or len(tag.strip()) > 30 for tag in tags):
        return jsonify({"error": "각 태그는 1~30자로 입력해주세요."}), 400

    if not isinstance(is_notice, bool):
        return jsonify({"error": "공지 설정이 올바르지 않습니다."}), 400

    if not isinstance(sensitive_types, list) or any(item not in SENSITIVE_TYPES for item in sensitive_types):
        return jsonify({"error": "민감 콘텐츠 유형이 올바르지 않습니다."}), 400
    sensitive_types = list(dict.fromkeys(sensitive_types))

    if is_notice and not is_admin_email(email):
        return jsonify({"error": "공지글은 완장만 작성할 수 있습니다."}), 403

    user_hash = generate_user_hash(email)
    post_id = temporary_store_post(title.strip(), content.strip(), topic, source_info.strip(), tags, user_hash, is_notice, sensitive_types, topics)

    # 작성 중 올린 이미지를 임시저장 글에 연결 (게시 때 같은 id가 정식 글이 되므로 그대로 유지됨)
    draft_key = (data.get("draft_key") or "").strip()
    if draft_key:
        assign_post_images(draft_key, post_id, user_hash)

    return jsonify({"message": "임시저장되었습니다.", "id": post_id})


# 임시저장 게시글 불러오기

@auth.route("/api/posts/temporary", methods=["GET"])
def api_get_temporary_post():
    email, error = require_login()
    if error:
        return error

    return jsonify({"temporary": get_temporary_post(generate_user_hash(email))})


# 댓글 목록

@auth.route("/api/posts/<int:post_id>/comments", methods=["GET"])
def api_get_comments(post_id):
    _, error = require_login()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    return jsonify({"comments": get_comments(post_id)})


# 댓글 및 대댓글 작성

@auth.route("/api/posts/<int:post_id>/comments", methods=["POST"])
def api_create_comment(post_id):
    email, error = require_login()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    data = request.get_json(silent=True) or {}
    content = data.get("content")
    parent_id = data.get("parent_id")

    if not validate_text(content, 5000):
        return jsonify({"error": "댓글은 1~5000자로 입력해주세요."}), 400

    if parent_id is not None:
        parent = get_comment(parent_id)

        if not parent or parent["post_id"] != post_id:
            return jsonify({"error": "대상 댓글을 찾을 수 없습니다."}), 404

        if parent["parent_id"] is not None:
            return jsonify({"error": "대댓글에는 다시 답글을 달 수 없습니다."}), 400

    comment_id = create_comment(
        post_id,
        parent_id,
        content.strip(),
        generate_user_hash(email)
    )

    return jsonify({"message": "댓글이 작성되었습니다.", "id": comment_id}), 201


# 댓글 수정

@auth.route("/api/comments/<int:comment_id>", methods=["PUT"])
def api_update_comment(comment_id):
    email, error = require_login()
    if error:
        return error

    comment = get_comment(comment_id)
    if not comment:
        return jsonify({"error": "댓글을 찾을 수 없습니다."}), 404

    if comment["author_hash"] != generate_user_hash(email):
        return jsonify({"error": "작성자만 수정할 수 있습니다."}), 403

    data = request.get_json(silent=True) or {}
    content = data.get("content")

    if not validate_text(content, 5000):
        return jsonify({"error": "댓글 내용을 확인해주세요."}), 400

    update_comment(comment_id, content.strip())
    return jsonify({"message": "댓글이 수정되었습니다."})


# 댓글 삭제

@auth.route("/api/comments/<int:comment_id>", methods=["DELETE"])
def api_delete_comment(comment_id):
    email, error = require_login()
    if error:
        return error

    comment = get_comment(comment_id)
    if not comment:
        return jsonify({"error": "댓글을 찾을 수 없습니다."}), 404

    if comment["author_hash"] != generate_user_hash(email):
        return jsonify({"error": "작성자만 삭제할 수 있습니다."}), 403

    delete_comment(comment_id)
    return jsonify({"message": "댓글이 삭제되었습니다."})


# 게시글 신고
@auth.route("/api/posts/<int:post_id>/report", methods=["POST"])
def api_report_post(post_id):
    email, error = require_login()
    if error:
        return error

    post = get_post(post_id)
    if not post:
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "부적절한 게시글")
    if not isinstance(reason, str) or len(reason.strip()) > 500:
        return jsonify({"error": "신고 사유는 500자 이하로 입력해주세요."}), 400

    reported, report_error = report_post(post_id, generate_user_hash(email), reason.strip())
    if not reported:
        return jsonify({"error": report_error}), 409

    return jsonify({"message": "신고가 접수되었습니다."})


# 퀄리티 평점
def _report_reason():
    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "부적절한 내용")
    return reason if isinstance(reason, str) and len(reason.strip()) <= 500 else None


@auth.route("/api/comments/<int:comment_id>/report", methods=["POST"])
def api_report_comment(comment_id):
    email, error = require_login()
    if error:
        return error
    if not get_comment(comment_id):
        return jsonify({"error": "댓글을 찾을 수 없습니다."}), 404
    reason = _report_reason()
    if reason is None:
        return jsonify({"error": "신고 사유는 500자 이하로 입력해주세요."}), 400
    reported, report_error = report_comment(comment_id, generate_user_hash(email), reason.strip())
    if not reported:
        return jsonify({"error": report_error}), 409
    return jsonify({"message": "신고가 접수되었습니다."})


@auth.route("/api/appendages/<int:appendage_id>/report", methods=["POST"])
def api_report_appendage(appendage_id):
    email, error = require_login()
    if error:
        return error
    if not get_appendage(appendage_id):
        return jsonify({"error": "리스폰스를 찾을 수 없습니다."}), 404
    reason = _report_reason()
    if reason is None:
        return jsonify({"error": "신고 사유는 500자 이하로 입력해주세요."}), 400
    reported, report_error = report_appendage(appendage_id, generate_user_hash(email), reason.strip())
    if not reported:
        return jsonify({"error": report_error}), 409
    return jsonify({"message": "신고가 접수되었습니다."})


@auth.route("/api/posts/<int:post_id>/rating", methods=["POST"])
def api_rate_post(post_id):
    email, error = require_login()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    data = request.get_json(silent=True) or {}
    try:
        score = float(data.get("score"))
    except (TypeError, ValueError):
        return jsonify({"error": "올바른 별점을 선택해주세요."}), 400

    if score not in [i / 2 for i in range(11)]:
        return jsonify({"error": "별점은 0~5점 사이 0.5점 단위로 입력해주세요."}), 400

    rated = rate_post(post_id, generate_user_hash(email), score)
    if not rated:
        return jsonify({"error": "평가를 저장하지 못했습니다."}), 400

    updated_post = get_post(post_id)
    return jsonify({
        "message": "평가가 저장되었습니다.",
        "rating": score,
        "rating_count": updated_post["rating_count"],
        "rating_average": updated_post["rating_average"],
    })


# 추천
@auth.route("/api/posts/<int:post_id>/recommend", methods=["POST"])
def api_toggle_recommend(post_id):
    email, error = require_login()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    recommended = toggle_recommendation(post_id, generate_user_hash(email))
    return jsonify({"recommended": recommended})


@auth.route("/api/posts/<int:post_id>/recognition", methods=["POST"])
def api_toggle_recognition(post_id):
    email, error = require_login()
    if error:
        return error
    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404
    rejected = toggle_recommendation(post_id, generate_user_hash(email))
    return jsonify({"unrecognized": rejected, "recognized": get_post_recognition_ratio(post_id) <= get_recognition_threshold()})


# 리스폰스
@auth.route("/api/posts/<int:post_id>/appendages", methods=["GET"])
def api_get_appendages(post_id):
    _, error = require_login()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    return jsonify({"appendages": get_appendages(post_id)})


@auth.route("/api/posts/<int:post_id>/appendages", methods=["POST"])
def api_create_appendage(post_id):
    email, error = require_login()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    data = request.get_json(silent=True) or {}
    content = data.get("content")
    if not validate_text(content, 5000):
        return jsonify({"error": "리스폰스는 1~5000자로 입력해주세요."}), 400

    author_hash = generate_user_hash(email)
    if any(item["author_hash"] == author_hash for item in get_appendages(post_id)):
        return jsonify({"error": "한 글에는 한 사람당 하나의 리스폰스만 작성할 수 있습니다."}), 409
    appendage_id = create_appendage(post_id, content.strip(), author_hash)
    return jsonify({"message": "리스폰스가 작성되었습니다.", "id": appendage_id}), 201


@auth.route("/api/appendages/<int:appendage_id>/comments", methods=["GET"])
def api_get_appendage_comments(appendage_id):
    _, error = require_login()
    if error:
        return error
    appendage = get_appendage(appendage_id)
    if not appendage:
        return jsonify({"error": "리스폰스를 찾을 수 없습니다."}), 404
    return jsonify({"comments": get_comments(appendage["post_id"], appendage_id)})


@auth.route("/api/appendages/<int:appendage_id>/comments", methods=["POST"])
def api_create_appendage_comment(appendage_id):
    email, error = require_login()
    if error:
        return error
    appendage = get_appendage(appendage_id)
    if not appendage:
        return jsonify({"error": "리스폰스를 찾을 수 없습니다."}), 404

    data = request.get_json(silent=True) or {}
    content = data.get("content")
    parent_id = data.get("parent_id")
    if not validate_text(content, 5000):
        return jsonify({"error": "댓글은 1~5000자로 입력해주세요."}), 400

    if parent_id is not None:
        parent = get_comment(parent_id)
        if not parent or parent["post_id"] != appendage["post_id"] or parent.get("appendage_id") != appendage_id:
            return jsonify({"error": "대상 댓글을 찾을 수 없습니다."}), 404
        if parent["parent_id"] is not None:
            return jsonify({"error": "대댓글에는 다시 답글을 달 수 없습니다."}), 400

    comment_id = create_comment(
        appendage["post_id"], parent_id, content.strip(),
        generate_user_hash(email), appendage_id=appendage_id
    )
    return jsonify({"message": "댓글이 작성되었습니다.", "id": comment_id}), 201


@auth.route("/api/appendages/<int:appendage_id>/recognition", methods=["POST"])
def api_toggle_appendage_recognition(appendage_id):
    email, error = require_login()
    if error:
        return error
    result = toggle_appendage_recognition(appendage_id, generate_user_hash(email))
    if result is None:
        return jsonify({"error": "글 작성자만 리스폰스를 인정할 수 있습니다."}), 403
    return jsonify({"recognized": result})


@auth.route("/api/appendages/<int:appendage_id>", methods=["PUT"])
def api_update_appendage(appendage_id):
    email, error = require_login()
    if error:
        return error

    appendage = get_appendage(appendage_id)
    if not appendage:
        return jsonify({"error": "리스폰스를 찾을 수 없습니다."}), 404

    if appendage["author_hash"] != generate_user_hash(email):
        return jsonify({"error": "작성자만 수정할 수 있습니다."}), 403

    data = request.get_json(silent=True) or {}
    content = data.get("content")
    if not validate_text(content, 5000):
        return jsonify({"error": "리스폰스 내용을 확인해주세요."}), 400

    update_appendage(appendage_id, content.strip())
    return jsonify({"message": "리스폰스가 수정되었습니다."})


@auth.route("/api/appendages/<int:appendage_id>", methods=["DELETE"])
def api_delete_appendage(appendage_id):
    email, error = require_login()
    if error:
        return error

    appendage = get_appendage(appendage_id)
    if not appendage:
        return jsonify({"error": "리스폰스를 찾을 수 없습니다."}), 404

    if appendage["author_hash"] != generate_user_hash(email):
        return jsonify({"error": "작성자만 삭제할 수 있습니다."}), 403

    delete_appendage(appendage_id)
    return jsonify({"message": "리스폰스가 삭제되었습니다."})


# 큐레이터 권한 및 심사
@auth.route("/api/admin/curators", methods=["GET"])
def api_get_curators():
    _, error = require_admin()
    if error:
        return error
    return jsonify({"users": get_curator_candidates()})


@auth.route("/api/admin/curators/<path:email>", methods=["PUT"])
def api_set_curator(email):
    _, error = require_admin()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("enabled"), bool):
        return jsonify({"error": "권한 설정이 올바르지 않습니다."}), 400

    if not set_curator(email, data["enabled"]):
        return jsonify({"error": "사용자를 찾을 수 없습니다."}), 404

    return jsonify({"message": "큐레이터 권한이 변경되었습니다."})


def require_curator():
    email = get_current_email()
    if not email:
        return None, (jsonify({"error": "로그인이 필요합니다."}), 401)
    if not is_curator(email):
        return None, (jsonify({"error": "큐레이터 권한이 필요합니다."}), 403)
    return email, None


@auth.route("/api/curator/reports", methods=["GET"])
def api_get_reported_posts():
    _, error = require_curator()
    if error:
        return error
    return jsonify({"posts": get_reported_posts(), "comments": get_reported_comments(), "appendages": get_reported_appendages()})


@auth.route("/api/curator/posts/<int:post_id>/clear", methods=["POST"])
def api_clear_post_report(post_id):
    _, error = require_curator()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    clear_post_report(post_id)
    return jsonify({"message": "신고 처리가 해제되었습니다."})


@auth.route("/api/curator/posts/<int:post_id>/vote", methods=["POST"])
def api_vote_report(post_id):
    email, error = require_curator()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("valid"), bool):
        return jsonify({"error": "유효 신고 여부가 필요합니다."}), 400
    complete = cast_curator_vote(post_id, generate_user_hash(email), data["valid"])
    return jsonify({"complete": complete})


@auth.route("/api/curator/comments/<int:comment_id>/vote", methods=["POST"])
def api_vote_comment_report(comment_id):
    email, error = require_curator()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("valid"), bool):
        return jsonify({"error": "유효 신고 여부가 필요합니다."}), 400
    return jsonify({"complete": cast_curator_comment_vote(comment_id, generate_user_hash(email), data["valid"])})


@auth.route("/api/curator/appendages/<int:appendage_id>/vote", methods=["POST"])
def api_vote_appendage_report(appendage_id):
    email, error = require_curator()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("valid"), bool):
        return jsonify({"error": "유효 신고 여부가 필요합니다."}), 400
    return jsonify({"complete": cast_curator_appendage_vote(appendage_id, generate_user_hash(email), data["valid"])})


@auth.route("/api/curator/posts/<int:post_id>", methods=["DELETE"])
def api_force_delete_post(post_id):
    _, error = require_curator()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    delete_post(post_id)
    return jsonify({"message": "게시글을 강제 삭제했습니다."})


# 이미지 업로드

@auth.route("/api/profiles/<user_hash>/activity", methods=["GET"])
def api_get_activity(user_hash):
    _, error = require_login()
    if error:
        return error
    if not get_public_profile(user_hash):
        return jsonify({"error": "프로필을 찾을 수 없습니다."}), 404
    return jsonify({"days": get_activity(user_hash), "recognition_threshold": get_recognition_threshold()})


@auth.route("/api/admin/settings", methods=["GET", "PUT"])
def api_settings():
    _, error = require_admin()
    if error:
        return error
    if request.method == "PUT":
        data = request.get_json(silent=True) or {}
        try:
            threshold = float(data.get("recognition_threshold"))
            report_trigger_count = int(data.get("report_trigger_count", get_setting("report_trigger_count", 2)))
            report_valid_ratio = float(data.get("report_valid_ratio", get_setting("report_valid_ratio", 0.5)))
        except (TypeError, ValueError):
            return jsonify({"error": "비율은 숫자여야 합니다."}), 400
        if not 0 <= threshold <= 1 or report_trigger_count < 1 or not 0 <= report_valid_ratio <= 1:
            return jsonify({"error": "비율은 0~1 사이여야 합니다."}), 400
        set_app_setting("recognition_threshold", threshold)
        set_app_setting("report_trigger_count", report_trigger_count)
        set_app_setting("report_valid_ratio", report_valid_ratio)
    return jsonify({
        "recognition_threshold": get_recognition_threshold(),
        "report_trigger_count": int(float(get_setting("report_trigger_count", 2))),
        "report_valid_ratio": float(get_setting("report_valid_ratio", 0.5)),
    })


@auth.route("/api/post-images", methods=["POST"])
def api_upload_post_image():
    email, error = require_login()
    if error:
        return error

    file = request.files.get("image")
    unique_name = request.form.get("unique_name", "").strip()
    draft_key = request.form.get("draft_key", "").strip()
    post_id_text = request.form.get("post_id", "").strip()

    if not file or not file.filename:
        return jsonify({"error": "이미지 파일을 선택해주세요."}), 400

    if not unique_name:
        return jsonify({"error": "이미지 고유 이름을 입력해주세요."}), 400

    if len(unique_name) > 80 or not all(c.isalnum() or c in "-_" for c in unique_name):
        return jsonify({"error": "고유 이름은 영문, 숫자, '-' 또는 '_'만 사용할 수 있습니다."}), 400

    if not file.mimetype.startswith("image/"):
        return jsonify({"error": "이미지 파일만 업로드할 수 있습니다."}), 400

    extension = os.path.splitext(secure_filename(file.filename))[1].lower()
    if extension not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        return jsonify({"error": "JPG, PNG, WEBP, GIF 파일만 사용할 수 있습니다."}), 400

    if not draft_key:
        return jsonify({"error": "글 작성 세션 정보가 필요합니다."}), 400

    filename = f"{unique_name}{extension}"
    image_data = file.read()
    if len(image_data) > 5 * 1024 * 1024:
        return jsonify({"error": "이미지는 5MB 이하만 업로드할 수 있습니다."}), 413

    uploader_hash = generate_user_hash(email)
    post_id = int(post_id_text) if post_id_text.isdigit() else None
    if not register_post_image(
        unique_name, filename, file.mimetype, image_data,
        uploader_hash,
        draft_key=draft_key if post_id is None else "",
        post_id=post_id
    ):
        return jsonify({"error": "이미 사용 중인 고유 이름입니다."}), 409

    return jsonify({
        "message": "이미지가 업로드되었습니다.",
        "unique_name": unique_name,
        "url": f"/api/post-images/{unique_name}",
    }), 201


@auth.route("/api/post-images", methods=["GET"])
def api_get_post_images():
    email, error = require_login()
    if error:
        return error

    draft_key = request.args.get("draft_key", "").strip()
    post_id = request.args.get("post_id", "").strip()
    if post_id:
        images = get_post_images(post_id=int(post_id))
    else:
        images = get_post_images(generate_user_hash(email), draft_key=draft_key)
    for image in images:
        image["url"] = f"/api/post-images/{image['unique_name']}"
    return jsonify({"images": images})


@auth.route("/api/post-images/<unique_name>", methods=["GET"])
def api_get_post_image(unique_name):
    image = get_post_image(unique_name)
    if not image:
        return jsonify({"error": "이미지를 찾을 수 없습니다."}), 404

    return Response(image["image_data"], mimetype=image["mime_type"])


@auth.route("/api/post-images/<unique_name>", methods=["DELETE"])
def api_delete_post_image(unique_name):
    email, error = require_login()
    if error:
        return error

    deleted_name = delete_post_image(unique_name, generate_user_hash(email))
    if not deleted_name:
        return jsonify({"error": "이미지 삭제 권한이 없거나 이미지를 찾을 수 없습니다."}), 404

    filepath = os.path.join(POST_IMAGE_DIR, deleted_name)
    if os.path.isfile(filepath):
        os.remove(filepath)

    return jsonify({"message": "이미지가 삭제되었습니다."})


# 공개 프로필
@auth.route("/api/profiles/<user_hash>", methods=["GET"])
def api_get_public_profile(user_hash):
    email, error = require_login()
    if error:
        return error

    profile = get_public_profile(user_hash)
    if not profile:
        return jsonify({"error": "사용자를 찾을 수 없습니다."}), 404

    topic = request.args.get("topic")
    before = request.args.get("before")
    offset, error = get_post_offset()
    if error:
        return error
    if topic and topic not in POST_TOPICS:
        return jsonify({"error": "잘못된 주제입니다."}), 400
    if before:
        try:
            date.fromisoformat(before)
        except ValueError:
            return jsonify({"error": "기준 날짜 형식이 올바르지 않습니다."}), 400

    posts = get_posts_by_author(user_hash)
    viewer_hash = generate_user_hash(email)
    hidden = set((get_user_profile(email) or {}).get("hidden_sensitive_types", []))
    if user_hash != viewer_hash:
        posts = [post for post in posts if not hidden.intersection(post.get("sensitive_types", []))]
    if before:
        posts = [post for post in posts if post["created_at"][:10] <= before]
    if topic:
        posts = [post for post in posts if post["topic"] == topic]
    total_count = len(posts)
    posts = posts[offset:offset + POST_LIST_LIMIT]

    profile["is_me"] = profile["user_hash"] == generate_user_hash(email)
    return jsonify({"profile": profile, "posts": posts, "topics": POST_TOPICS, "has_more": offset + len(posts) < total_count, "total_count": total_count})


# 슬러그 기반 공개 프로필
@auth.route("/api/profiles/slug/<slug>", methods=["GET"])
def api_get_public_profile_by_slug(slug):
    email, error = require_login()
    if error:
        return error

    profile = get_public_profile_by_slug(slug)
    if not profile:
        return jsonify({"error": "사용자를 찾을 수 없습니다."}), 404

    topic = request.args.get("topic")
    before = request.args.get("before")
    offset, error = get_post_offset()
    if error:
        return error
    if topic and topic not in POST_TOPICS:
        return jsonify({"error": "잘못된 주제입니다."}), 400
    if before:
        try:
            date.fromisoformat(before)
        except ValueError:
            return jsonify({"error": "기준 날짜 형식이 올바르지 않습니다."}), 400

    posts = get_posts_by_author(profile["user_hash"])
    viewer_hash = generate_user_hash(email)
    hidden = set((get_user_profile(email) or {}).get("hidden_sensitive_types", []))
    if profile["user_hash"] != viewer_hash:
        posts = [post for post in posts if not hidden.intersection(post.get("sensitive_types", []))]
    if before:
        posts = [post for post in posts if post["created_at"][:10] <= before]
    if topic:
        posts = [post for post in posts if post["topic"] == topic]
    total_count = len(posts)
    posts = posts[offset:offset + POST_LIST_LIMIT]

    profile["is_me"] = profile["user_hash"] == generate_user_hash(email)
    return jsonify({"profile": profile, "posts": posts, "topics": POST_TOPICS, "has_more": offset + len(posts) < total_count, "total_count": total_count})
