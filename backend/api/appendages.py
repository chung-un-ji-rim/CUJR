"""리스폰스와 리스폰스 댓글"""
from flask import Blueprint, request, jsonify

from post_settings import LIMITS, POST_TOPICS
from database.users import get_user_profile, generate_user_hash
from database.posts import get_post
from database.comments import create_comment, get_comments, get_comment
from database.appendages import get_appendages, create_appendage, update_appendage, delete_appendage, get_appendage, get_responded_posts, toggle_appendage_recognition
from api.common import (
    require_login,
    validate_text,
    get_post_offset,
    POST_LIST_LIMIT,
)

appendages_bp = Blueprint("appendages", __name__)


@appendages_bp.route("/api/posts/<int:post_id>/appendages", methods=["GET"])
def api_get_appendages(post_id):
    _, error = require_login()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    return jsonify({"appendages": get_appendages(post_id)})


@appendages_bp.route("/api/posts/<int:post_id>/appendages", methods=["POST"])
def api_create_appendage(post_id):
    email, error = require_login()
    if error:
        return error

    post = get_post(post_id)
    if not post:
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404
    author_hash = generate_user_hash(email)
    if post["author_hash"] == author_hash:
        return jsonify({"error": "본인 글에는 리스폰스를 작성할 수 없습니다."}), 403
    if not post["response_open"]:
        return jsonify({"error": "작성된 지 1주가 지난 글에는 리스폰스를 작성할 수 없습니다."}), 409

    data = request.get_json(silent=True) or {}
    content = data.get("content")
    if not validate_text(content, LIMITS["response"]):
        return jsonify({"error": f"리스폰스는 1~{LIMITS['response']}자로 입력해주세요."}), 400

    if any(item["author_hash"] == author_hash for item in get_appendages(post_id)):
        return jsonify({"error": "한 글에는 한 사람당 하나의 리스폰스만 작성할 수 있습니다."}), 409
    appendage_id = create_appendage(post_id, content.strip(), author_hash)
    return jsonify({"message": "리스폰스가 작성되었습니다.", "id": appendage_id}), 201


@appendages_bp.route("/api/my/responses", methods=["GET"])
def api_get_my_responses():
    email, error = require_login()
    if error:
        return error

    topic = request.args.get("topic")
    offset, error = get_post_offset()
    if error:
        return error
    if topic and topic not in POST_TOPICS:
        return jsonify({"error": "잘못된 주제입니다."}), 400

    user_hash = generate_user_hash(email)
    hidden = set((get_user_profile(email) or {}).get("hidden_sensitive_types", []))
    posts = [
        post for post in get_responded_posts(user_hash)
        if post["author_hash"] == user_hash or not hidden.intersection(post.get("sensitive_types", []))
    ]
    if topic:
        posts = [post for post in posts if post["topic"] == topic]
    total_count = len(posts)
    posts = posts[offset:offset + POST_LIST_LIMIT]

    return jsonify({"posts": posts, "topics": POST_TOPICS, "has_more": offset + len(posts) < total_count, "total_count": total_count})


@appendages_bp.route("/api/appendages/<int:appendage_id>/comments", methods=["GET"])
def api_get_appendage_comments(appendage_id):
    _, error = require_login()
    if error:
        return error
    appendage = get_appendage(appendage_id)
    if not appendage:
        return jsonify({"error": "리스폰스를 찾을 수 없습니다."}), 404
    return jsonify({"comments": get_comments(appendage["post_id"], appendage_id)})


@appendages_bp.route("/api/appendages/<int:appendage_id>/comments", methods=["POST"])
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
    if not validate_text(content, LIMITS["comment"]):
        return jsonify({"error": f"댓글은 1~{LIMITS['comment']}자로 입력해주세요."}), 400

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


@appendages_bp.route("/api/appendages/<int:appendage_id>/recognition", methods=["POST"])
def api_toggle_appendage_recognition(appendage_id):
    email, error = require_login()
    if error:
        return error
    result = toggle_appendage_recognition(appendage_id, generate_user_hash(email))
    if result is None:
        return jsonify({"error": "글 작성자만 리스폰스를 인정할 수 있습니다."}), 403
    return jsonify({"recognized": result})


@appendages_bp.route("/api/appendages/<int:appendage_id>", methods=["PUT"])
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
    if not validate_text(content, LIMITS["response"]):
        return jsonify({"error": "리스폰스 내용을 확인해주세요."}), 400

    update_appendage(appendage_id, content.strip())
    return jsonify({"message": "리스폰스가 수정되었습니다."})


@appendages_bp.route("/api/appendages/<int:appendage_id>", methods=["DELETE"])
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
