"""계정 설정"""
import base64
import binascii

from flask import Blueprint, request, jsonify

from post_settings import SENSITIVE_TYPES, LIMITS, megabytes
from image_convert import to_webp
from database.users import create_user, get_user_profile, update_user_profile
from database.profile_images import PROFILE_IMAGE_PATH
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

    if not validate_text(name, LIMITS["name"]):
        return jsonify({"error": f"이름은 1~{LIMITS['name']}자로 입력해주세요."}), 400

    if not isinstance(profile_image, str):
        return jsonify({"error": "사진 형식이 올바르지 않습니다."}), 400

    if not isinstance(hidden_sensitive_types, list) or any(item not in SENSITIVE_TYPES for item in hidden_sensitive_types):
        return jsonify({"error": "민감 콘텐츠 설정이 올바르지 않습니다."}), 400
    hidden_sensitive_types = list(dict.fromkeys(hidden_sensitive_types))

    # 사진을 바꾸지 않으면 화면은 /api/me에서 받은 주소를 그대로 보낸다
    current_image = (get_user_profile(email) or {}).get("profile_image")
    if profile_image and (profile_image == current_image or profile_image.startswith(PROFILE_IMAGE_PATH)):
        profile_image = None

    # 사진은 base64 문자열로 오므로 원본보다 약 4/3배 길다 (+ "data:image/...;base64," 머리글)
    if profile_image and len(profile_image) > megabytes(LIMITS["profile_image_mb"]) * 4 // 3 + 100:
        return jsonify({"error": f"사진은 {LIMITS['profile_image_mb']}MB 이하만 사용할 수 있습니다."}), 413

    if profile_image and not profile_image.startswith((
        "data:image/jpeg;base64,",
        "data:image/png;base64,",
        "data:image/webp;base64,",
        "data:image/gif;base64,"
    )):
        return jsonify({"error": "지원하지 않는 이미지 형식입니다."}), 400

    if profile_image:
        try:
            image_data, mime_type = to_webp(base64.b64decode(profile_image.split(",", 1)[1], validate=True))
        except ValueError as e:
            message = "사진 형식이 올바르지 않습니다." if isinstance(e, binascii.Error) else str(e)
            return jsonify({"error": message}), 400
        profile_image = f"data:{mime_type};base64,{base64.b64encode(image_data).decode()}"

    create_user(email)
    update_user_profile(email, name.strip(), profile_image, hidden_sensitive_types)

    return jsonify({"message": "프로필이 저장되었습니다."})
