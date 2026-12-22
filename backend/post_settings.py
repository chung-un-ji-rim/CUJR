"""글 설정과 입력 제한: post_settings.json을 읽어 상수로 내보낸다.

DB와 상관없는 설정이라 database 패키지가 아니라 여기에 둔다. API 검증과 /api/post-options가 이 값을 쓰고,
화면(frontend/src/post_settings.js)은 /api/post-options로 같은 값을 받아 쓴다.
"""
import json
from pathlib import Path

POST_SETTINGS_PATH = Path(__file__).resolve().parent / "post_settings.json"

with open(POST_SETTINGS_PATH, encoding="utf-8") as settings_file:
    _settings = json.load(settings_file)

# 대분야 목록
POST_TOPICS = _settings["topics"]
# 글 하나에 고를 수 있는 대분야 최대 개수
MAX_POST_TOPICS = _settings["max_topics"]
# 글 유형: 화면에서 제목 앞에 [정보]처럼 붙는다. 공지글은 비워 둘 수 있다('').
POST_TYPES = _settings["types"]
# 민감 콘텐츠 유형: DB에는 value(politics 등)를 저장하고, 화면에는 label(정치 등)을 보여준다
SENSITIVE_TYPE_OPTIONS = _settings["sensitive_types"]
SENSITIVE_TYPES = [option["value"] for option in SENSITIVE_TYPE_OPTIONS]
# 입력 제한: LIMITS["title"]처럼 쓴다. 글자 수(자), 개수(개), 이미지(MB)
LIMITS = _settings["limits"]


def megabytes(value):
    return value * 1024 * 1024
