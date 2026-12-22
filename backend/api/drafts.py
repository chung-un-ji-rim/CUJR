"""게시글 임시저장 (새 글 작성 중, 사용자당 1개)"""
from flask import Blueprint, request, jsonify

from post_settings import POST_TOPICS, POST_TYPES, MAX_POST_TOPICS, SENSITIVE_TYPES, LIMITS
from database.users import generate_user_hash
from database.drafts import temporary_store_post, get_temporary_post, delete_temporary_post
from database.images import assign_post_images
from api.common import (
    is_admin_email,
    require_login,
)

drafts_bp = Blueprint("drafts", __name__)


@drafts_bp.route("/api/posts/temporary", methods=["POST"])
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
    post_type = data.get("post_type") or ""

    if not isinstance(title, str) or len(title) > LIMITS["title"]:
        return jsonify({"error": f"제목은 {LIMITS['title']}자 이하로 입력해주세요."}), 400

    if not isinstance(content, str) or len(content) > LIMITS["content"]:
        return jsonify({"error": f"내용은 {LIMITS['content']}자 이하로 입력해주세요."}), 400

    # 제목·본문을 모두 비우고 나갔다면 사용자가 그 글을 버린 것: 기존 임시저장을 지운다
    if not title.strip() and not content.strip():
        delete_temporary_post(generate_user_hash(email))
        return jsonify({"message": "임시저장이 비워졌습니다.", "id": None})

    if not isinstance(topics, list) or len(topics) > MAX_POST_TOPICS or any(item not in POST_TOPICS for item in topics):
        return jsonify({"error": f"대분야는 최대 {MAX_POST_TOPICS}개까지 선택할 수 있습니다."}), 400
    topics = list(dict.fromkeys(topics))
    topic = topics[0] if topics else ""

    if not isinstance(source_info, str) or len(source_info) > LIMITS["source_info"]:
        return jsonify({"error": f"출처 정보는 {LIMITS['source_info']}자 이하로 입력해주세요."}), 400

    if not isinstance(tags, list) or len(tags) > LIMITS["tags"]:
        return jsonify({"error": f"태그는 최대 {LIMITS['tags']}개까지 입력할 수 있습니다."}), 400

    if any(not isinstance(tag, str) or len(tag.strip()) > LIMITS["tag_length"] for tag in tags):
        return jsonify({"error": f"각 태그는 1~{LIMITS['tag_length']}자로 입력해주세요."}), 400

    if not isinstance(is_notice, bool):
        return jsonify({"error": "공지 설정이 올바르지 않습니다."}), 400

    if not isinstance(sensitive_types, list) or any(item not in SENSITIVE_TYPES for item in sensitive_types):
        return jsonify({"error": "민감 콘텐츠 유형이 올바르지 않습니다."}), 400
    sensitive_types = list(dict.fromkeys(sensitive_types))

    # 임시저장은 아직 고르지 않은 상태('')도 허용
    if post_type not in POST_TYPES and post_type != "":
        return jsonify({"error": "글 유형이 올바르지 않습니다."}), 400

    if is_notice and not is_admin_email(email):
        return jsonify({"error": "공지글은 완장만 작성할 수 있습니다."}), 403

    user_hash = generate_user_hash(email)
    post_id = temporary_store_post(title.strip(), content.strip(), topic, source_info.strip(), tags, user_hash, is_notice, sensitive_types, topics, post_type)

    # 작성 중 올린 이미지를 임시저장 글에 연결 (게시 때 같은 id가 정식 글이 되므로 그대로 유지됨)
    draft_key = (data.get("draft_key") or "").strip()
    if draft_key:
        assign_post_images(draft_key, post_id, user_hash)

    return jsonify({"message": "임시저장되었습니다.", "id": post_id})


@drafts_bp.route("/api/posts/temporary", methods=["GET"])
def api_get_temporary_post():
    email, error = require_login()
    if error:
        return error

    return jsonify({"temporary": get_temporary_post(generate_user_hash(email))})
