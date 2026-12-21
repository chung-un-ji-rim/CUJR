"""큐레이터: 신고 심사, 투표, 강제 삭제"""
from flask import Blueprint, request, jsonify

from database.users import generate_user_hash
from database.posts import get_post, delete_post
from database.reports import clear_post_report, get_reported_posts, get_reported_comments, get_reported_appendages
from database.curator import cast_curator_comment_vote, cast_curator_appendage_vote, is_curator, cast_curator_vote
from api.common import (
    get_current_email,
)

curator_bp = Blueprint("curator", __name__)


def require_curator():
    email = get_current_email()
    if not email:
        return None, (jsonify({"error": "로그인이 필요합니다."}), 401)
    if not is_curator(email):
        return None, (jsonify({"error": "큐레이터 권한이 필요합니다."}), 403)
    return email, None


@curator_bp.route("/api/curator/reports", methods=["GET"])
def api_get_reported_posts():
    _, error = require_curator()
    if error:
        return error
    return jsonify({"posts": get_reported_posts(), "comments": get_reported_comments(), "appendages": get_reported_appendages()})


@curator_bp.route("/api/curator/posts/<int:post_id>/clear", methods=["POST"])
def api_clear_post_report(post_id):
    _, error = require_curator()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    clear_post_report(post_id)
    return jsonify({"message": "신고 처리가 해제되었습니다."})


@curator_bp.route("/api/curator/posts/<int:post_id>/vote", methods=["POST"])
def api_vote_report(post_id):
    email, error = require_curator()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("valid"), bool):
        return jsonify({"error": "유효 신고 여부가 필요합니다."}), 400
    complete = cast_curator_vote(post_id, generate_user_hash(email), data["valid"])
    return jsonify({"complete": complete})


@curator_bp.route("/api/curator/comments/<int:comment_id>/vote", methods=["POST"])
def api_vote_comment_report(comment_id):
    email, error = require_curator()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("valid"), bool):
        return jsonify({"error": "유효 신고 여부가 필요합니다."}), 400
    return jsonify({"complete": cast_curator_comment_vote(comment_id, generate_user_hash(email), data["valid"])})


@curator_bp.route("/api/curator/appendages/<int:appendage_id>/vote", methods=["POST"])
def api_vote_appendage_report(appendage_id):
    email, error = require_curator()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("valid"), bool):
        return jsonify({"error": "유효 신고 여부가 필요합니다."}), 400
    return jsonify({"complete": cast_curator_appendage_vote(appendage_id, generate_user_hash(email), data["valid"])})


@curator_bp.route("/api/curator/posts/<int:post_id>", methods=["DELETE"])
def api_force_delete_post(post_id):
    _, error = require_curator()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    delete_post(post_id)
    return jsonify({"message": "게시글을 강제 삭제했습니다."})
