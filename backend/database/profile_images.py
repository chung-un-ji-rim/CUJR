"""프로필 사진 주소와 원본 조회

사진은 users.profile_image에 data URL로 저장하지만, 응답에는 사진 대신 주소를 넣는다.
(목록에 같은 사진이 글마다 통째로 들어가는 것을 막고, 브라우저가 사진을 캐시하게 한다)
"""
import hashlib

from database.core import get_db


PROFILE_IMAGE_PATH = "/api/profile-images/"


def image_version(profile_image):
    """사진이 바뀌면 주소도 바뀌도록 붙이는 값. 서버에 저장한 사진(data URL)이 아니면 빈 값."""
    if not profile_image.startswith("data:"):
        return ""
    return hashlib.sha256(profile_image.encode("utf-8")).hexdigest()[:16]


def profile_image_sql(user):
    """화면에 내려줄 사진 주소를 만드는 SQL. 구글 사진처럼 외부 주소면 그대로 쓴다. 별칭만 넣고 사용자 입력은 넣지 말 것."""
    return (
        f"CASE WHEN {user}.profile_image_version != ''"
        f" THEN '{PROFILE_IMAGE_PATH}' || {user}.user_hash || '?v=' || {user}.profile_image_version"
        f" ELSE {user}.profile_image END"
    )


def get_profile_image_version(user_hash):
    with get_db() as conn:
        row = conn.execute(
            "SELECT profile_image_version FROM users WHERE user_hash = ?", (user_hash,)
        ).fetchone()
    return row["profile_image_version"] if row else ""


def get_profile_image_data(user_hash):
    """저장된 data URL 원본"""
    with get_db() as conn:
        row = conn.execute("SELECT profile_image FROM users WHERE user_hash = ?", (user_hash,)).fetchone()
    return row["profile_image"] if row else ""
