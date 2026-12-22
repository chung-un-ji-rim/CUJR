"""로컬 개발용: 내 이메일을 로그인 허용 목록과 관리자에 추가한다.

사용법 (저장소 루트나 backend 어디서든):
    python backend/add_local_admin.py 내이메일@gmail.com --hcu 22 --jirim 1

하는 일
  1. 로컬 DB(backend/sessions.db)의 address_list에 이메일을 추가한다. 이미 있으면 건너뛴다.
  2. backend/.env의 LOCAL_ADMIN_EMAILS에 이메일을 추가한다. auth.is_admin_email이 이 값을 관리자로 인정한다.

둘 다 이 컴퓨터에만 적용된다. sessions.db와 .env는 .gitignore 대상이라 커밋되지 않는다.
관리자 권한은 백엔드를 재시작해야 반영된다 (.env는 서버 시작 시 읽음).
"""
import argparse
import re
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
ENV_PATH = BACKEND_DIR / ".env"
ENV_KEY = "LOCAL_ADMIN_EMAILS"

sys.path.insert(0, str(BACKEND_DIR))
from database.schema import init_db  # noqa: E402  (경로 설정 뒤에 import)
from database.address_list import is_allowed_email, add_address  # noqa: E402


def add_to_address_list(email, hcu, jirim):
    init_db()  # 테이블이 없는 새 DB에서도 동작하도록
    if is_allowed_email(email):
        print(f"[허용 목록] 이미 등록됨: {email}")
        return
    add_address(email, hcu, jirim)
    print(f"[허용 목록] 추가함: {email} (청운 {hcu}기, 지림 {jirim}기)")


def add_to_local_admins(email):
    lines = ENV_PATH.read_text(encoding="utf-8").splitlines() if ENV_PATH.exists() else []
    pattern = re.compile(rf"^\s*{ENV_KEY}\s*=(.*)$")

    for i, line in enumerate(lines):
        match = pattern.match(line)
        if not match:
            continue
        current = [item.strip() for item in match.group(1).strip().strip('"\'').split(",") if item.strip()]
        if email in (item.lower() for item in current):
            print(f"[관리자] 이미 등록됨: {email}")
            return
        lines[i] = f"{ENV_KEY}={','.join(current + [email])}"
        break
    else:
        lines.append(f"{ENV_KEY}={email}")

    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[관리자] 추가함: {email} → {ENV_PATH.name}의 {ENV_KEY}")


def main():
    parser = argparse.ArgumentParser(description="로컬 DB 허용 목록과 로컬 관리자에 이메일을 추가합니다.")
    parser.add_argument("email")
    parser.add_argument("--hcu", required=True, help="청운 기수 (예: 22)")
    parser.add_argument("--jirim", required=True, help="지림 기수 (예: 1)")
    parser.add_argument("--no-admin", action="store_true", help="허용 목록에만 추가하고 관리자는 추가하지 않음")
    args = parser.parse_args()

    email = args.email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        parser.error(f"이메일 형식이 아닙니다: {args.email}")

    add_to_address_list(email, args.hcu, args.jirim)
    if not args.no_admin:
        add_to_local_admins(email)
        print("관리자 권한은 백엔드를 재시작해야 적용됩니다.")


if __name__ == "__main__":
    main()
