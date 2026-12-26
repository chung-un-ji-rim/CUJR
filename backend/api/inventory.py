"""꾸미기: 내 테마 조회, 관리자의 테마 지급과 회수"""
import re

from flask import Blueprint, request, jsonify

from database.inventory import (
    get_user_skins,
    get_skin_grants,
    grant_skin,
    revoke_skin,
)
from database.users import generate_user_hash
from api.common import require_login, require_admin, is_admin_email

inventory_bp = Blueprint("inventory", __name__)

# 테마 목록의 원본은 프론트(skins/index.js)라 서버는 id 형식만 확인한다
# 모두가 쓸 수 있는 테마. skins/index.js의 free와 같아야 한다
FREE_SKINS = ("cheongun", "default")
SKIN_ID = re.compile(r"[a-z]+(-[a-z]+)*")


def check_skin_id(skin_id):
    if len(skin_id) > 40 or not SKIN_ID.fullmatch(skin_id):
        return jsonify({"error": "테마를 찾을 수 없습니다."}), 404
    if skin_id in FREE_SKINS:
        return jsonify({"error": "이 테마는 모두가 가지고 있습니다."}), 400
    return None


@inventory_bp.route("/api/inventory", methods=["GET"])
def api_get_inventory():
    email, error = require_login()
    if error:
        return error
    # FREE_SKINS는 모두가, 나머지는 관리자이거나 지급받은 회원만 쓸 수 있다
    return jsonify({
        "owns_all": is_admin_email(email),
        "skins": get_user_skins(generate_user_hash(email)),
    })


@inventory_bp.route("/api/admin/skins", methods=["GET"])
def api_get_skin_grants():
    _, error = require_admin()
    if error:
        return error
    return jsonify({"grants": get_skin_grants()})


@inventory_bp.route("/api/admin/skins/<skin_id>/users/<user_hash>", methods=["PUT", "DELETE"])
def api_grant_skin(skin_id, user_hash):
    _, error = require_admin()
    if error:
        return error
    error = check_skin_id(skin_id)
    if error:
        return error

    if request.method == "DELETE":
        revoke_skin(user_hash, skin_id)
    elif not grant_skin(user_hash, skin_id):
        return jsonify({"error": "회원을 찾을 수 없습니다."}), 404
    return jsonify({"grants": get_skin_grants()})
