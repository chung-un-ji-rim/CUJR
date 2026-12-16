"""계정 설정"""
from flask import Blueprint, request, jsonify

from database.core import SENSITIVE_TYPES
from database.users import create_user, update_user_profile
from api.common import (
    require_login,
    validate_text,
)

account_bp = Blueprint("account", __name__)


@account_bp.route("/api/account", methods=["PUT"])
def update_account():
    email, error = require_login()
    if error:
        return error

    data = request.get_json(silent=True) or {}
    name = data.get("name")
    profile_image = data.get("profile_image", "")
    hidden_sensitive_types = data.get("hidden_sensitive_types", [])

    if not validate_text(name, 30):
        return jsonify({"error": "이름은 1~30자로 입력해주세요."}), 400

    if not isinstance(profile_image, str):
        return jsonify({"error": "사진 형식이 올바르지 않습니다."}), 400

    if not isinstance(hidden_sensitive_types, list) or any(item not in SENSITIVE_TYPES for item in hidden_sensitive_types):
        return jsonify({"error": "민감 콘텐츠 설정이 올바르지 않습니다."}), 400
    hidden_sensitive_types = list(dict.fromkeys(hidden_sensitive_types))

    if len(profile_image) > 7 * 1024 * 1024:
        return jsonify({"error": "사진 용량이 너무 큽니다."}), 413

    if profile_image and not profile_image.startswith((
        "data:image/jpeg;base64,",
        "data:image/png;base64,",
        "data:image/webp;base64,",
        "data:image/gif;base64,"
    )):
        return jsonify({"error": "지원하지 않는 이미지 형식입니다."}), 400

    create_user(email)
    update_user_profile(email, name.strip(), profile_image, hidden_sensitive_types)

    return jsonify({"message": "프로필이 저장되었습니다."})
