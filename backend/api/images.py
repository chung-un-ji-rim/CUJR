"""게시글 이미지 업로드·조회·삭제, 프로필 사진 조회"""
import base64
import os
from functools import lru_cache

from werkzeug.utils import secure_filename

from flask import Blueprint, request, jsonify, Response

from post_settings import LIMITS, megabytes
from image_convert import EXTENSIONS, to_thumbnail, to_webp
from database.users import generate_user_hash
from database.images import register_post_image, get_post_images, get_post_image, delete_post_image
from database.profile_images import get_profile_image_data, get_profile_image_version
from api.common import (
    require_login,
    POST_IMAGE_DIR,
)

images_bp = Blueprint("images", __name__)


@images_bp.route("/api/post-images", methods=["POST"])
def api_upload_post_image():
    email, error = require_login()
    if error:
        return error

    file = request.files.get("image")
    unique_name = request.form.get("unique_name", "").strip()
    draft_key = request.form.get("draft_key", "").strip()
    post_id_text = request.form.get("post_id", "").strip()

    if not file or not file.filename:
        return jsonify({"error": "이미지 파일을 선택해주세요."}), 400

    if not unique_name:
        return jsonify({"error": "이미지 고유 이름을 입력해주세요."}), 400

    if len(unique_name) > LIMITS["image_name"] or not all(c.isalnum() or c in "-_" for c in unique_name):
        return jsonify({"error": "고유 이름은 영문, 숫자, '-' 또는 '_'만 사용할 수 있습니다."}), 400

    if not file.mimetype.startswith("image/"):
        return jsonify({"error": "이미지 파일만 업로드할 수 있습니다."}), 400

    extension = os.path.splitext(secure_filename(file.filename))[1].lower()
    if extension not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        return jsonify({"error": "JPG, PNG, WEBP, GIF 파일만 사용할 수 있습니다."}), 400

    if not draft_key:
        return jsonify({"error": "글 작성 세션 정보가 필요합니다."}), 400

    image_data = file.read()
    if len(image_data) > megabytes(LIMITS["post_image_mb"]):
        return jsonify({"error": f"이미지는 {LIMITS['post_image_mb']}MB 이하만 업로드할 수 있습니다."}), 413

    try:
        image_data, mime_type = to_webp(image_data)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    filename = f"{unique_name}{EXTENSIONS[mime_type]}"

    uploader_hash = generate_user_hash(email)
    post_id = int(post_id_text) if post_id_text.isdigit() else None
    if not register_post_image(
        unique_name, filename, mime_type, image_data,
        uploader_hash,
        draft_key=draft_key if post_id is None else "",
        post_id=post_id
    ):
        return jsonify({"error": "이미 사용 중인 고유 이름입니다."}), 409

    return jsonify({
        "message": "이미지가 업로드되었습니다.",
        "unique_name": unique_name,
        "url": f"/api/post-images/{unique_name}",
    }), 201


@images_bp.route("/api/post-images", methods=["GET"])
def api_get_post_images():
    email, error = require_login()
    if error:
        return error

    draft_key = request.args.get("draft_key", "").strip()
    post_id = request.args.get("post_id", "").strip()
    if post_id:
        images = get_post_images(post_id=int(post_id))
    else:
        images = get_post_images(generate_user_hash(email), draft_key=draft_key)
    for image in images:
        image["url"] = f"/api/post-images/{image['unique_name']}"
    return jsonify({"images": images})


@images_bp.route("/api/post-images/<unique_name>", methods=["GET"])
def api_get_post_image(unique_name):
    image = get_post_image(unique_name)
    if not image:
        return jsonify({"error": "이미지를 찾을 수 없습니다."}), 404

    return Response(image["image_data"], mimetype=image["mime_type"])


@images_bp.route("/api/post-images/<unique_name>", methods=["DELETE"])
def api_delete_post_image(unique_name):
    email, error = require_login()
    if error:
        return error

    deleted_name = delete_post_image(unique_name, generate_user_hash(email))
    if not deleted_name:
        return jsonify({"error": "이미지 삭제 권한이 없거나 이미지를 찾을 수 없습니다."}), 404

    filepath = os.path.join(POST_IMAGE_DIR, deleted_name)
    if os.path.isfile(filepath):
        os.remove(filepath)

    return jsonify({"message": "이미지가 삭제되었습니다."})


@lru_cache(maxsize=128)
def load_profile_thumbnail(user_hash, version):
    # version은 사진이 바뀌면 새로 만들게 하는 캐시 키
    header, data = get_profile_image_data(user_hash).split(",", 1)
    mime_type = header.removeprefix("data:").split(";")[0]
    return to_thumbnail(base64.b64decode(data), mime_type)


@images_bp.route("/api/profile-images/<user_hash>", methods=["GET"])
def api_get_profile_image(user_hash):
    _, error = require_login()
    if error:
        return error

    version = get_profile_image_version(user_hash)
    if not version:
        return jsonify({"error": "사진을 찾을 수 없습니다."}), 404

    image_data, mime_type = load_profile_thumbnail(user_hash, version)
    response = Response(image_data, mimetype=mime_type)
    # 사진이 바뀌면 주소의 v도 바뀌므로 오래 캐시해도 된다. 옛 주소로 온 요청은 캐시하지 않는다
    is_current = request.args.get("v") == version
    response.headers["Cache-Control"] = "private, max-age=31536000, immutable" if is_current else "no-store"
    return response
