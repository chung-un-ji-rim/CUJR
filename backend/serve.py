"""외부 공개용 서버 실행 (waitress). 개발할 때는 자동 재시작되는 `python app.py`를 쓴다.

실행: python serve.py
"""
import logging

from waitress import serve

from app import app


if __name__ == "__main__":
    # 요청이 잠깐 밀릴 때마다 찍히는 "Task queue depth" 경고는 끈다
    logging.getLogger("waitress.queue").setLevel(logging.ERROR)
    print("청운지림 백엔드: http://127.0.0.1:5000 (끄려면 Ctrl+C)", flush=True)
    serve(
        app,
        # 화면 서버(:4173)가 같은 컴퓨터에서 넘겨주므로 밖에서 직접 들어오는 길은 열지 않는다
        host="127.0.0.1",
        port=5000,
        threads=16,
        # 기본값 100은 여러 명이 동시에 접속하면 모자란다. Windows에서는 512를 넘길 수 없다
        connection_limit=450,
        # 기본값(True)은 X-Forwarded-*를 지워서 구글 로그인 콜백 주소가 http://localhost로 만들어진다.
        # 헤더를 믿을지는 app.py의 TRUST_PROXY가 정한다
        clear_untrusted_proxy_headers=False,
    )
