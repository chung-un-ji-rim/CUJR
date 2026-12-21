
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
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
