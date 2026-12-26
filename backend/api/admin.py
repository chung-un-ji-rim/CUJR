"""관리자(완장): 주소록, 큐레이터 지정, 앱 설정"""
from flask import Blueprint, request, jsonify

from post_settings import LIMITS
from database.address_list import get_address_list, add_address, delete_address
from database.settings import get_setting, set_app_setting
from database.curator import MAX_CURATORS, set_curator, get_curator_candidates, get_curator_names
from database.users import generate_user_hash
from api.common import (
    require_admin,
    validate_text,
    ADMIN_EMAILS,
)

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/api/admin/address-list", methods=["GET"])
def admin_get_address_list():
    _, error = require_admin()
    if error:
        return error
    return jsonify({"address_list": get_address_list()})


@admin_bp.route("/api/admin/address-list", methods=["POST"])
def admin_add_address():
    _, error = require_admin()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    name = data.get("name")
    required = [data.get("email"), data.get("hcu_generation")]

    if not all(isinstance(v, str) and v.strip() for v in [*required, name]):
        return jsonify({"error": "모든 항목을 입력해주세요."}), 400

    if not validate_text(name, LIMITS["name"]):
        return jsonify({"error": f"이름은 1~{LIMITS['name']}자로 입력해주세요."}), 400

    try:
        address_id = add_address(*required, name=name)
        return jsonify({"message": "등록되었습니다.", "id": address_id}), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 409


@admin_bp.route("/api/admin/address-list/<user_hash>", methods=["DELETE"])
def admin_delete_address(user_hash):
    _, error = require_admin()
    if error:
        return error

    for admin_email in ADMIN_EMAILS:
        if generate_user_hash(admin_email) == user_hash:
            return jsonify({"error": "관리자 계정은 삭제할 수 없습니다."}), 403

    if not delete_address(user_hash):
        return jsonify({"error": "계정을 찾을 수 없습니다."}), 404

    return jsonify({"message": "삭제되었습니다."})


@admin_bp.route("/api/admin/curators", methods=["GET"])
def api_get_curators():
    _, error = require_admin()
    if error:
        return error
    return jsonify({"users": get_curator_candidates()})


@admin_bp.route("/api/admin/curators/<path:email>", methods=["PUT"])
def api_set_curator(email):
    _, error = require_admin()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    if not isinstance(data.get("enabled"), bool):
        return jsonify({"error": "권한 설정이 올바르지 않습니다."}), 400

    if not set_curator(email, data["enabled"]):
        names = get_curator_names()
        if data["enabled"] and len(names) >= MAX_CURATORS:
            return jsonify({"error": f"큐레이터는 {MAX_CURATORS}명까지 지정할 수 있습니다. 먼저 {', '.join(names)} 중 한 명을 해제해주세요."}), 409
        return jsonify({"error": "사용자를 찾을 수 없습니다."}), 404

    return jsonify({"message": "큐레이터 권한이 변경되었습니다."})


@admin_bp.route("/api/admin/settings", methods=["GET", "PUT"])
def api_settings():
    _, error = require_admin()
    if error:
        return error
    if request.method == "PUT":
        data = request.get_json(silent=True) or {}
        try:
            report_trigger_count = int(data.get("report_trigger_count", get_setting("report_trigger_count", 2)))
            report_valid_ratio = float(data.get("report_valid_ratio", get_setting("report_valid_ratio", 0.5)))
        except (TypeError, ValueError):
            return jsonify({"error": "비율은 숫자여야 합니다."}), 400
        if report_trigger_count < 1 or not 0 <= report_valid_ratio <= 1:
            return jsonify({"error": "비율은 0~1 사이여야 합니다."}), 400
        set_app_setting("report_trigger_count", report_trigger_count)
        set_app_setting("report_valid_ratio", report_valid_ratio)
    return jsonify({
        "report_trigger_count": int(float(get_setting("report_trigger_count", 2))),
        "report_valid_ratio": float(get_setting("report_valid_ratio", 0.5)),
    })
