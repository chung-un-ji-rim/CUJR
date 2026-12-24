"""저장한 글: 저장, 저장 취소, 목록"""
from flask import Blueprint, request, jsonify

from post_settings import POST_TOPICS
from database.users import get_user_profile, generate_user_hash
from database.posts import get_post
from database.bookmarks import add_bookmark, remove_bookmark, get_bookmarked_posts
from api.common import (
    require_login,
    get_post_offset,
    POST_LIST_LIMIT,
)

bookmarks_bp = Blueprint("bookmarks", __name__)


@bookmarks_bp.route("/api/posts/<int:post_id>/bookmark", methods=["PUT"])
def api_add_bookmark(post_id):
    email, error = require_login()
    if error:
        return error

    if not get_post(post_id):
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    add_bookmark(post_id, generate_user_hash(email))
    return jsonify({"bookmarked": True})


@bookmarks_bp.route("/api/posts/<int:post_id>/bookmark", methods=["DELETE"])
def api_remove_bookmark(post_id):
    email, error = require_login()
    if error:
        return error

    remove_bookmark(post_id, generate_user_hash(email))
    return jsonify({"bookmarked": False})


@bookmarks_bp.route("/api/my/bookmarks", methods=["GET"])
def api_get_my_bookmarks():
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
        post for post in get_bookmarked_posts(user_hash)
        if post["author_hash"] == user_hash or not hidden.intersection(post.get("sensitive_types", []))
    ]
    if topic:
        posts = [post for post in posts if post["topic"] == topic]
    total_count = len(posts)
    posts = posts[offset:offset + POST_LIST_LIMIT]

    return jsonify({"posts": posts, "topics": POST_TOPICS, "has_more": offset + len(posts) < total_count, "total_count": total_count})
