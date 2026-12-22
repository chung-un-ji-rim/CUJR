"""신고: 게시글, 댓글, 리스폰스"""
from flask import Blueprint, request, jsonify

from post_settings import LIMITS
from database.users import generate_user_hash
from database.posts import get_post
from database.comments import get_comment
from database.appendages import get_appendage
from database.reports import report_post, report_comment, report_appendage
from api.common import (
    require_login,
)

reports_bp = Blueprint("reports", __name__)

REASON_TOO_LONG = f"신고 사유는 {LIMITS['report_reason']}자 이하로 입력해주세요."


def _report_reason():
    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "부적절한 내용")
    return reason if isinstance(reason, str) and len(reason.strip()) <= LIMITS["report_reason"] else None


@reports_bp.route("/api/posts/<int:post_id>/report", methods=["POST"])
def api_report_post(post_id):
    email, error = require_login()
    if error:
        return error

    post = get_post(post_id)
    if not post:
        return jsonify({"error": "게시글을 찾을 수 없습니다."}), 404

    data = request.get_json(silent=True) or {}
    reason = data.get("reason", "부적절한 게시글")
    if not isinstance(reason, str) or len(reason.strip()) > LIMITS["report_reason"]:
        return jsonify({"error": REASON_TOO_LONG}), 400

    reported, report_error = report_post(post_id, generate_user_hash(email), reason.strip())
    if not reported:
        return jsonify({"error": report_error}), 409

    return jsonify({"message": "신고가 접수되었습니다."})


@reports_bp.route("/api/comments/<int:comment_id>/report", methods=["POST"])
def api_report_comment(comment_id):
    email, error = require_login()
    if error:
        return error
    if not get_comment(comment_id):
        return jsonify({"error": "댓글을 찾을 수 없습니다."}), 404
    reason = _report_reason()
    if reason is None:
        return jsonify({"error": REASON_TOO_LONG}), 400
    reported, report_error = report_comment(comment_id, generate_user_hash(email), reason.strip())
    if not reported:
        return jsonify({"error": report_error}), 409
    return jsonify({"message": "신고가 접수되었습니다."})


@reports_bp.route("/api/appendages/<int:appendage_id>/report", methods=["POST"])
def api_report_appendage(appendage_id):
    email, error = require_login()
    if error:
        return error
    if not get_appendage(appendage_id):
        return jsonify({"error": "리스폰스를 찾을 수 없습니다."}), 404
    reason = _report_reason()
    if reason is None:
        return jsonify({"error": REASON_TOO_LONG}), 400
    reported, report_error = report_appendage(appendage_id, generate_user_hash(email), reason.strip())
    if not reported:
        return jsonify({"error": report_error}), 409
    return jsonify({"message": "신고가 접수되었습니다."})
