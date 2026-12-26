# PythonAnywhere의 Web 탭 → "WSGI configuration file"에 이 내용을 통째로 붙여 넣는다.
# <사용자이름>만 바꾼다. 이 파일 자체는 서버에서 실행되지 않는다.
import sys

path = "/home/<사용자이름>/CUJR/backend"
if path not in sys.path:
    sys.path.insert(0, path)

from app import app as application  # noqa: E402,F401
