
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix
from authlib.integrations.flask_client import OAuth

from database.schema import init_db
from post_settings import LIMITS, megabytes
from api import register_api
from frontend_files import register_frontend


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY")

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:5173"
)

COOKIE_SECURE = (
    os.getenv("COOKIE_SECURE", "false").lower() == "true"
)

# HTTPS 프록시(nginx, 터널 등) 뒤에서 실행할 때만 켠다.
# 켜면 X-Forwarded-Proto/Host를 믿어서, 구글 로그인 콜백 주소를 https://<프록시 주소>로 만든다.
# 프록시 없이 직접 노출된 서버에서 켜면 요청자가 헤더로 주소를 속일 수 있으니 주의.
TRUST_PROXY = (
    os.getenv("TRUST_PROXY", "false").lower() == "true"
)

# 화면(frontend/dist)도 이 서버가 내보낸다. 이때 FRONTEND_URL은 이 서버의 공개 주소여야 한다 (deploy/README.md)
SERVE_FRONTEND = (
    os.getenv("SERVE_FRONTEND", "false").lower() == "true"
)

# 미리보기용: 구글 로그인 없이 공용 게스트 계정으로 들어갈 수 있게 한다 (POST /auth/preview).
# 켜 두면 주소를 아는 누구나 로그인되니, 미리보기 서버에서만 켠다.
PREVIEW_LOGIN = (
    os.getenv("PREVIEW_LOGIN", "false").lower() == "true"
)
PREVIEW_EMAIL = os.getenv("PREVIEW_EMAIL", "preview@chungunjirim.local").strip().lower()

GOOGLE_CONFIGURED = bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET)

# 미리보기 모드에서는 구글 키가 없어도 실행된다 (구글 로그인 버튼만 숨겨짐)
if not GOOGLE_CONFIGURED and not PREVIEW_LOGIN:
    raise RuntimeError("Google OAuth 환경변수가 설정되지 않았습니다.")

if not FLASK_SECRET_KEY:
    raise RuntimeError("FLASK_SECRET_KEY가 설정되지 않았습니다.")


app = Flask(__name__)

if TRUST_PROXY:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

app.config["SECRET_KEY"] = FLASK_SECRET_KEY
# 한글을 \uXXXX(글자당 6바이트) 대신 UTF-8(3바이트)로 보내 응답 크기를 줄인다
app.json.ensure_ascii = False
app.config["FRONTEND_URL"] = FRONTEND_URL
app.config["COOKIE_SECURE"] = COOKIE_SECURE
app.config["SERVE_FRONTEND"] = SERVE_FRONTEND
# 요청 전체 크기 상한: post_settings.json의 이미지 제한보다 커야 한다 (프로필 사진은 base64라 약 4/3배) + 여유 1MB
app.config["MAX_CONTENT_LENGTH"] = max(
    megabytes(LIMITS["post_image_mb"]),
    megabytes(LIMITS["profile_image_mb"]) * 4 // 3,
) + megabytes(1)
app.config["PREVIEW_LOGIN"] = PREVIEW_LOGIN
app.config["PREVIEW_EMAIL"] = PREVIEW_EMAIL

if PREVIEW_LOGIN:
    app.logger.warning(
        "PREVIEW_LOGIN이 켜져 있습니다: 누구나 %s 계정으로 로그인할 수 있습니다.", PREVIEW_EMAIL
    )

# 화면과 API가 같은 주소면 필요 없다. 켜 두면 Vary: Origin이 붙어 서비스 워커가 캐시를 못 쓴다
if not SERVE_FRONTEND:
    CORS(
        app,
        supports_credentials=True,
        origins=list({
            FRONTEND_URL,
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        })
    )

oauth = OAuth(app)

google = None if not GOOGLE_CONFIGURED else oauth.register(
    name="google",
    client_id=GOOGLE_CLIENT_ID,
    client_secret=GOOGLE_CLIENT_SECRET,
    server_metadata_url=(
        "https://accounts.google.com/.well-known/openid-configuration"
    ),
    client_kwargs={
        "scope": "openid email profile"
    }
)

app.extensions["google"] = google

register_api(app)

init_db()


if SERVE_FRONTEND:
    register_frontend(app)
else:
    @app.route("/")
    def index():
        return {
            "message": "Chungun Jirim Backend",
            "status": "running"
        }


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
        # .py 말고도 글 설정 파일을 고치면 자동 재시작
        extra_files=[str(BASE_DIR / "post_settings.json")]
    )
