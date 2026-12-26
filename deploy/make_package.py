"""PythonAnywhere에 올릴 파일을 deploy/out/에 만든다.

  python deploy/make_package.py             화면을 빌드해 dist.zip을, DB를 복사해 sessions-<시각>.db를 만든다
  python deploy/make_package.py --skip-build  이미 빌드한 frontend/dist를 쓴다
  python deploy/make_package.py --only dist   화면만 (화면을 고쳐 다시 올릴 때)
  python deploy/make_package.py --only db     DB만 (서버에서 백업할 때도 쓴다)

DB 복사본에는 회원 정보와 글이 모두 들어 있다. 남에게 보내거나 git에 올리지 말 것.
로그인 세션은 주소가 바뀌면 쓸 수 없으므로 복사본에서 뺀다. 원본 DB는 읽기만 한다.
"""
import argparse
import shutil
import sqlite3
import subprocess
import zipfile
from contextlib import closing
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "frontend" / "dist"
DB = ROOT / "backend" / "sessions.db"
OUT = ROOT / "deploy" / "out"


def pack_dist(skip_build):
    if not skip_build:
        npm = shutil.which("npm")
        if not npm:
            raise SystemExit("npm을 찾을 수 없습니다. Node.js를 설치하거나 --skip-build를 붙이세요.")
        subprocess.run([npm, "run", "build"], cwd=ROOT / "frontend", check=True)
    if not (DIST / "index.html").is_file():
        raise SystemExit("frontend/dist가 없습니다. --skip-build 없이 실행하세요.")

    target = OUT / "dist.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(DIST.rglob("*")):
            if path.is_file():
                archive.write(path, "dist/" + path.relative_to(DIST).as_posix())
    return target


def copy_db():
    if not DB.is_file():
        raise SystemExit("backend/sessions.db가 없습니다.")
    target = OUT / f"sessions-{datetime.now():%Y%m%d-%H%M%S}.db"
    with closing(sqlite3.connect(f"{DB.as_uri()}?mode=ro", uri=True)) as source, \
            closing(sqlite3.connect(target)) as copy:
        source.backup(copy)  # 서버가 켜져 있어도 깨지지 않게 복사한다
        copy.execute("DELETE FROM sessions")
        copy.commit()
        copy.execute("VACUUM")
        if copy.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise SystemExit("DB 복사본이 손상되었습니다. 올리지 마세요.")
    return target


def main():
    parser = argparse.ArgumentParser(description="PythonAnywhere에 올릴 파일을 만든다")
    parser.add_argument("--skip-build", action="store_true", help="이미 빌드한 화면을 쓴다")
    parser.add_argument("--only", choices=("dist", "db"), help="하나만 만든다")
    args = parser.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    made = []
    if args.only != "db":
        made.append(pack_dist(args.skip_build))
    if args.only != "dist":
        made.append(copy_db())
    for path in made:
        print(f"{path}  ({path.stat().st_size / 1024 / 1024:.1f}MB)")


if __name__ == "__main__":
    main()
