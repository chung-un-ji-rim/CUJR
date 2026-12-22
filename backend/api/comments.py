"""게시글 댓글·대댓글"""
from flask import Blueprint, request, jsonify

from post_settings import LIMITS
from database.users import generate_user_hash
from database.posts import get_post
from database.comments import create_comment, get_comments, get_comment, update_comment, delete_comment
from api.common import (
    require_login,
    validate_text,
)

comments_bp = Blueprint("comments", __name__)


@comments_bp.route("/api/posts/<int:post_id>/comments", methods=["GET"])
def api_get_comments(post_id):
    _, error = require_login()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    return jsonify({"comments": get_comments(post_id)})


@comments_bp.route("/api/posts/<int:post_id>/comments", methods=["POST"])
def api_create_comment(post_id):
    email, error = require_login()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    data = request.get_json(silent=True) or {}
    content = data.get("content")
    parent_id = data.get("parent_id")

    if not validate_text(content, LIMITS["comment"]):
        return jsonify({"error": f"댓글은 1~{LIMITS['comment']}자로 입력해주세요."}), 400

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


@comments_bp.route("/api/comments/<int:comment_id>", methods=["PUT"])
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

    if not validate_text(content, LIMITS["comment"]):
        return jsonify({"error": "댓글 내용을 확인해주세요."}), 400

    update_comment(comment_id, content.strip())
    return jsonify({"message": "댓글이 수정되었습니다."})


@comments_bp.route("/api/comments/<int:comment_id>", methods=["DELETE"])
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
