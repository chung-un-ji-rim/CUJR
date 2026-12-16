
import mimetypes
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, abort, send_from_directory
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix
from authlib.integrations.flask_client import OAuth

from database import init_db
from api import register_api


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

# ngrok 같은 HTTPS 프록시 뒤에서 실행할 때만 켠다.
# 켜면 X-Forwarded-Proto/Host를 믿어서, 구글 로그인 콜백 주소를 https://<프록시 주소>로 만든다.
# 프록시 없이 직접 노출된 서버에서 켜면 요청자가 헤더로 주소를 속일 수 있으니 주의.
TRUST_PROXY = (
    os.getenv("TRUST_PROXY", "false").lower() == "true"
)

# 배포(PythonAnywhere 등)에서 Flask가 빌드된 화면(frontend/dist)도 함께 내보낼지.
# 화면과 API가 한 주소에 있어야 SameSite=Lax 로그인 쿠키가 그대로 전달된다.
SERVE_FRONTEND = (
    os.getenv("SERVE_FRONTEND", "false").lower() == "true"
)
FRONTEND_DIST = Path(
    os.getenv("FRONTEND_DIST", BASE_DIR.parent / "frontend" / "dist")
).resolve()

if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
    raise RuntimeError("Google OAuth 환경변수가 설정되지 않았습니다.")

if not FLASK_SECRET_KEY:
    raise RuntimeError("FLASK_SECRET_KEY가 설정되지 않았습니다.")


app = Flask(__name__)

if TRUST_PROXY:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

app.config["SECRET_KEY"] = FLASK_SECRET_KEY
app.config["FRONTEND_URL"] = FRONTEND_URL
app.config["COOKIE_SECURE"] = COOKIE_SECURE
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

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

google = oauth.register(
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
    mimetypes.add_type("application/manifest+json", ".webmanifest")

    # 파일 이름에 해시가 붙어 내용이 바뀌면 이름도 바뀌는 파일: 오래 캐시
    LONG_CACHE_PREFIXES = ("assets/",)
    # 새 버전을 바로 알아채야 하는 파일: 캐시하지 않음
    NO_CACHE_FILES = {"index.html", "sw.js", "registerSW.js", "manifest.webmanifest"}

    def send_frontend_file(path):
        response = send_from_directory(FRONTEND_DIST, path)
        if path in NO_CACHE_FILES:
            response.headers["Cache-Control"] = "no-cache"
        elif path.startswith(LONG_CACHE_PREFIXES):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def frontend(path):
        # API·로그인 경로 중 없는 주소는 화면이 아니라 404
        if path.startswith(("api/", "auth/")):
            abort(404)
        if path and (FRONTEND_DIST / path).is_file():
            return send_frontend_file(path)
        # 그 외 경로(/home, /post/1 등)는 Vue 라우터가 처리하도록 index.html
        return send_frontend_file("index.html")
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
        debug=True
    )
