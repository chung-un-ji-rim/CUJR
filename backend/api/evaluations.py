"""게시글 평가: 퀄리티 평점, 추천, 인정"""
from flask import Blueprint, request, jsonify

from database.users import generate_user_hash
from database.settings import get_recognition_threshold
from database.posts import get_post
from database.evaluations import rate_post, toggle_recommendation, get_post_recognition_ratio
from api.common import (
    require_login,
)

evaluations_bp = Blueprint("evaluations", __name__)


@evaluations_bp.route("/api/posts/<int:post_id>/rating", methods=["POST"])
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


@evaluations_bp.route("/api/posts/<int:post_id>/recommend", methods=["POST"])
def api_toggle_recommend(post_id):
    email, error = require_login()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    recommended = toggle_recommendation(post_id, generate_user_hash(email))
    return jsonify({"recommended": recommended})


@evaluations_bp.route("/api/posts/<int:post_id>/recognition", methods=["POST"])
def api_toggle_recognition(post_id):
    email, error = require_login()
    if error:
        return error
    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404
    rejected = toggle_recommendation(post_id, generate_user_hash(email))
    return jsonify({"unrecognized": rejected, "recognized": get_post_recognition_ratio(post_id) <= get_recognition_threshold()})
