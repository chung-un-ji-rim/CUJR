"""게시글: 목록, 내 글, 작성, 상세, 수정, 삭제"""
import unicodedata
from datetime import date

from flask import Blueprint, request, jsonify

from post_settings import POST_TOPICS, POST_TYPES, MAX_POST_TOPICS, SENSITIVE_TYPES, SENSITIVE_TYPE_OPTIONS, LIMITS
from database.users import get_user_profile, generate_user_hash
from database.posts import SEARCH_FIELDS, create_post, find_posts, get_post, update_post, delete_post
from database.evaluations import get_post_user_actions, mark_post_read
from database.bookmarks import is_bookmarked
from database.images import assign_post_images
from api.common import (
    is_admin_email,
    require_login,
    validate_text,
    get_post_offset,
    POST_LIST_LIMIT,
)

posts_bp = Blueprint("posts", __name__)


@posts_bp.route("/api/post-options", methods=["GET"])
def api_get_post_options():
    """화면에서 쓰는 글 선택지. 값은 backend/post_settings.json 한 곳에서만 관리한다."""
    return jsonify({
        "topics": POST_TOPICS,
        "types": POST_TYPES,
        "max_topics": MAX_POST_TOPICS,
        "sensitive_types": SENSITIVE_TYPE_OPTIONS,
        "limits": LIMITS,
    })


@posts_bp.route("/api/posts", methods=["GET"])
def api_get_posts():
    email, error = require_login()
    if error:
        return error

    topic = request.args.get("topic")
    at = request.args.get("at")
    offset, error = get_post_offset()
    if error:
        return error

    if topic and topic not in POST_TOPICS:
        return jsonify({"error": "잘못된 주제입니다."}), 400
    if at:
        try:
            date.fromisoformat(at)
        except ValueError:
            return jsonify({"error": "기준 날짜 형식이 올바르지 않습니다."}), 400

    # 맥에서 온 글자는 자모가 풀려 있을 수 있어 하나로 합친다
    search = unicodedata.normalize("NFC", request.args.get("q", "")).strip()
    search_field = request.args.get("in") or None
    if len(search) > LIMITS["search"]:
        return jsonify({"error": f"검색어는 {LIMITS['search']}자 이하로 입력해주세요."}), 400
    if search_field and search_field not in SEARCH_FIELDS:
        return jsonify({"error": "잘못된 검색 범위입니다."}), 400

    user_hash = generate_user_hash(email)
    hidden = (get_user_profile(email) or {}).get("hidden_sensitive_types", [])
    posts, total_count = find_posts(POST_LIST_LIMIT, offset, user_hash, hidden_types=hidden, topic=topic, day=at,
                                    search=search, search_field=search_field)

    return jsonify({"posts": posts, "topics": POST_TOPICS, "has_more": offset + len(posts) < total_count, "total_count": total_count})


@posts_bp.route("/api/my/posts", methods=["GET"])
def api_get_my_posts():
    email, error = require_login()
    if error:
        return error

    topic = request.args.get("topic")
    at = request.args.get("at")
    offset, error = get_post_offset()
    if error:
        return error
    if topic and topic not in POST_TOPICS:
        return jsonify({"error": "잘못된 주제입니다."}), 400
    if at:
        try:
            date.fromisoformat(at)
        except ValueError:
            return jsonify({"error": "기준 날짜 형식이 올바르지 않습니다."}), 400

    user_hash = generate_user_hash(email)
    posts, total_count = find_posts(POST_LIST_LIMIT, offset, user_hash, author_hash=user_hash, topic=topic, day=at)

    return jsonify({"posts": posts, "topics": POST_TOPICS, "has_more": offset + len(posts) < total_count, "total_count": total_count})


@posts_bp.route("/api/posts", methods=["POST"])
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
    post_type = data.get("post_type", "")
    if not isinstance(topics, list) or not 1 <= len(topics) <= MAX_POST_TOPICS or any(item not in POST_TOPICS for item in topics):
        return jsonify({"error": f"대분야는 1~{MAX_POST_TOPICS}개를 선택해야 합니다."}), 400
    topics = list(dict.fromkeys(topics))
    topic = topics[0]

    if not validate_text(title, LIMITS["title"]):
        return jsonify({"error": f"제목은 1~{LIMITS['title']}자로 입력해주세요."}), 400

    if not validate_text(content, LIMITS["content"]):
        return jsonify({"error": "내용을 확인해주세요."}), 400

    if topic not in POST_TOPICS:
        return jsonify({"error": "올바른 주제를 선택해주세요."}), 400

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

    if post_type not in POST_TYPES and not (is_notice and post_type == ""):
        return jsonify({"error": f"글 유형({'·'.join(POST_TYPES)})을 선택해주세요."}), 400

    if is_notice and not is_admin_email(email):
        return jsonify({"error": "공지글은 완장만 작성할 수 있습니다."}), 403

    user_hash = generate_user_hash(email)
    post_id = create_post(title.strip(), content.strip(), topic, source_info.strip(), tags, user_hash, is_notice, sensitive_types, topics, post_type)
    draft_key = data.get("draft_key", "").strip()
    if draft_key:
        assign_post_images(draft_key, post_id, user_hash)

    return jsonify({"message": "게시글이 작성되었습니다.", "id": post_id}), 201


@posts_bp.route("/api/posts/<int:post_id>", methods=["GET"])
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
    actions["bookmarked"] = is_bookmarked(post_id, viewer_hash)
    return jsonify({"post": post, "actions": actions})


@posts_bp.route("/api/posts/<int:post_id>", methods=["PUT"])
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
    post_type = data.get("post_type", post.get("post_type", ""))
    if not isinstance(topics, list) or not 1 <= len(topics) <= MAX_POST_TOPICS or any(item not in POST_TOPICS for item in topics):
        return jsonify({"error": f"대분야는 1~{MAX_POST_TOPICS}개를 선택해야 합니다."}), 400
    topics = list(dict.fromkeys(topics))
    topic = topics[0]

    if not validate_text(title, LIMITS["title"]):
        return jsonify({"error": f"제목은 1~{LIMITS['title']}자로 입력해주세요."}), 400

    if not validate_text(content, LIMITS["content"]):
        return jsonify({"error": "내용을 확인해주세요."}), 400

    if topic not in POST_TOPICS:
        return jsonify({"error": "올바른 주제를 선택해주세요."}), 400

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

    if post_type not in POST_TYPES and post_type != "":
        return jsonify({"error": f"글 유형({'·'.join(POST_TYPES)})을 선택해주세요."}), 400

    if is_notice and not is_admin_email(email):
        return jsonify({"error": "공지글은 완장만 작성할 수 있습니다."}), 403

    update_post(post_id, title.strip(), content.strip(), topic, source_info.strip(), tags, is_notice, sensitive_types, topics, post_type)
    return jsonify({"message": "게시글이 수정되었습니다."})


@posts_bp.route("/api/posts/<int:post_id>", methods=["DELETE"])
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
