"""빌드한 화면(frontend/dist)을 Flask가 직접 내보낸다 (PythonAnywhere처럼 서버를 하나만 켤 수 있는 곳).

.env의 SERVE_FRONTEND=true일 때만 켜진다. 로컬 개발(:5173)과 ngrok(:4173)에서는 쓰지 않는다.
캐시 규칙은 frontend/vite.config.js의 assetCacheHeaders와 같게 둔다.
"""
import re
from pathlib import Path

from flask import jsonify, send_from_directory

DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"

# 파일 형식을 운영체제 설정에 맡기면 서버마다 달라진다. 틀리면 브라우저가 실행하지 않는 것만 직접 정한다
MIME_TYPES = {
    ".js": "text/javascript",
    ".css": "text/css",
    ".svg": "image/svg+xml",
    ".webp": "image/webp",
    ".woff2": "font/woff2",
    ".webmanifest": "application/manifest+json",
}
DAY_CACHED = re.compile(r"(manifests/.+\.webmanifest|[\w-]+\.(png|ico|webmanifest))")


def register_frontend(app):
    if not (DIST_DIR / "index.html").is_file():
        raise RuntimeError(f"SERVE_FRONTEND=true인데 빌드한 화면이 없습니다: {DIST_DIR}")

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def frontend(path):
        if path.split("/")[0] in ("api", "auth"):
            return jsonify({"error": "찾을 수 없습니다."}), 404

        if path and (DIST_DIR / path).is_file():
            response = send_from_directory(DIST_DIR, path, mimetype=MIME_TYPES.get(Path(path).suffix))
            if path.startswith("assets/"):  # 이름에 해시가 있어 내용이 바뀌면 이름도 바뀐다
                response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
            elif DAY_CACHED.fullmatch(path):
                response.headers["Cache-Control"] = "public, max-age=86400"
            return response

        # 새로 배포한 뒤 옛 화면이 찾는 파일. index.html을 주면 코드로 읽다가 오류가 난다
        if path.startswith("assets/"):
            return jsonify({"error": "찾을 수 없습니다."}), 404

        # 나머지 주소(/home, /post/3 등)는 화면의 vue-router가 처리한다
        return send_from_directory(DIST_DIR, "index.html")
