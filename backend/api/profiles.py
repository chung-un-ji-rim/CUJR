"""공개 프로필과 활동 기록"""
from datetime import date

from flask import Blueprint, request, jsonify

from post_settings import POST_TOPICS
from database.core import local_date
from database.users import get_public_profile, get_public_profile_by_slug, get_user_profile, generate_user_hash
from database.settings import get_recognition_threshold
from database.posts import get_posts_by_author
from database.activity import get_activity
from api.common import (
    require_login,
    get_post_offset,
    POST_LIST_LIMIT,
)

profiles_bp = Blueprint("profiles", __name__)


@profiles_bp.route("/api/profiles/<user_hash>/activity", methods=["GET"])
def api_get_activity(user_hash):
    _, error = require_login()
    if error:
        return error
    if not get_public_profile(user_hash):
        return jsonify({"error": "프로필을 찾을 수 없습니다."}), 404
    return jsonify({"days": get_activity(user_hash), "recognition_threshold": get_recognition_threshold()})


@profiles_bp.route("/api/profiles/<user_hash>", methods=["GET"])
def api_get_public_profile(user_hash):
    email, error = require_login()
    if error:
        return error

    profile = get_public_profile(user_hash)
    if not profile:
        return jsonify({"error": "사용자를 찾을 수 없습니다."}), 404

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

    posts = get_posts_by_author(user_hash)
    viewer_hash = generate_user_hash(email)
    hidden = set((get_user_profile(email) or {}).get("hidden_sensitive_types", []))
    if user_hash != viewer_hash:
        posts = [post for post in posts if not hidden.intersection(post.get("sensitive_types", []))]
    if at:
        posts = [post for post in posts if local_date(post["created_at"]) == at]
    if topic:
        posts = [post for post in posts if post["topic"] == topic]
    total_count = len(posts)
    posts = posts[offset:offset + POST_LIST_LIMIT]

    profile["is_me"] = profile["user_hash"] == generate_user_hash(email)
    return jsonify({"profile": profile, "posts": posts, "topics": POST_TOPICS, "has_more": offset + len(posts) < total_count, "total_count": total_count})


@profiles_bp.route("/api/profiles/slug/<slug>", methods=["GET"])
def api_get_public_profile_by_slug(slug):
    email, error = require_login()
    if error:
        return error

    profile = get_public_profile_by_slug(slug)
    if not profile:
        return jsonify({"error": "사용자를 찾을 수 없습니다."}), 404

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

    posts = get_posts_by_author(profile["user_hash"])
    viewer_hash = generate_user_hash(email)
    hidden = set((get_user_profile(email) or {}).get("hidden_sensitive_types", []))
    if profile["user_hash"] != viewer_hash:
        posts = [post for post in posts if not hidden.intersection(post.get("sensitive_types", []))]
    if at:
        posts = [post for post in posts if local_date(post["created_at"]) == at]
    if topic:
        posts = [post for post in posts if post["topic"] == topic]
    total_count = len(posts)
    posts = posts[offset:offset + POST_LIST_LIMIT]

    profile["is_me"] = profile["user_hash"] == generate_user_hash(email)
    return jsonify({"profile": profile, "posts": posts, "topics": POST_TOPICS, "has_more": offset + len(posts) < total_count, "total_count": total_count})
