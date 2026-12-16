# AGENTS.md

이 저장소에서 작업하는 AI 코딩 에이전트와 개발자를 위한 안내입니다. 코드를 바꾸기 전에 끝까지 읽어 주세요.

## 프로젝트

청운지림 지식공동체의 지식 기록 서비스입니다. 회원은 게시글(지식 기록)을 쓰고, 다른 글에 리스폰스와 댓글을 달고, 평점·추천·신고를 합니다. 큐레이터가 신고를 심사하고, 관리자(완장)가 주소록과 설정을 관리합니다.

- **백엔드**: Flask + SQLite (`backend/`)
- **프론트엔드**: Vue 3 + Vite SPA (`frontend/`)
- 둘 사이에 공유하는 타입이나 검증 코드는 없습니다. 필드 이름과 규칙은 양쪽을 직접 맞춰야 합니다.

### 기능의 기준

기능을 제안하거나 구현할 때 기준은 아래 순서입니다.

1. 의제 확정사안
2. `지식공동체 시스템 기능 개요` 검토본 (취소선 = 범위 제외)
3. 기능명세서 v1.0

**명세서 v1.0을 그대로 구현하지 마세요.** 상당 부분이 폐지되거나 범위에서 빠졌습니다 (예: 3일·3분야 규칙 폐지, 큐레이터는 관리자가 지정, 거버넌스·가입절차 제외). 아직 테스트 중인 규칙의 기준값은 코드에 고정하지 말고 설정(`database/settings.py`, `/api/admin/settings`)으로 빼 주세요.

## 실행

### 백엔드 (<http://localhost:5000>)

```bash
cd backend
python -m venv ../.venv            # 처음 한 번 (저장소 루트에 .venv)
../.venv/Scripts/activate          # Windows. macOS/Linux: source ../.venv/bin/activate
pip install -r requirements.txt
python app.py
```

`backend/.env`가 필요합니다 (git에 올리지 않음).

| 변수 | 필수 | 설명 |
| --- | --- | --- |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | ✅ | 구글 로그인 |
| `FLASK_SECRET_KEY` | ✅ | Flask 비밀키 |
| `FRONTEND_URL` | | 로그인 후 돌아갈 주소. 기본값 `http://localhost:5173` |
| `COOKIE_SECURE` | | `true`면 HTTPS 전용 쿠키 |
| `TRUST_PROXY` | | `true`면 프록시의 `X-Forwarded-*` 헤더를 믿음 (ngrok 등 HTTPS 프록시 뒤에서만) |
| `SERVE_FRONTEND` | | `true`면 Flask가 `frontend/dist`도 함께 내보냄 (배포용, 화면과 API를 한 주소로) |
| `FRONTEND_DIST` | | 내보낼 화면 빌드 경로. 기본값 `frontend/dist` |
| `DB_PATH` | | SQLite 파일 경로. 기본값 `backend/sessions.db`. 배포 서버는 저장소 밖 경로 사용 |
| `LOCAL_ADMIN_EMAILS` | | 로컬 전용 관리자 이메일 (쉼표 구분) |

- `python app.py`는 디버그 모드라 `.py` 파일을 고치면 자동으로 재시작됩니다. 하지만 **`.env`를 바꿨을 때는 자동 재시작이 안 되니** 직접 재시작하세요.
- DB 파일은 `backend/sessions.db`입니다. 서버 시작 시 `init_db()`가 테이블을 만들고 빠진 컬럼을 추가합니다.

**로컬에서 내 계정으로 로그인하기**: 로그인은 주소록(`address_list`)에 있는 이메일만 됩니다.

```bash
python backend/add_local_admin.py 내이메일@gmail.com --hcu 22 --jirim 1    # 관리자 권한 제외: --no-admin
```

### 프론트엔드 (<http://localhost:5173>)

```bash
cd frontend
npm install
npm run dev        # 빌드: npm run build, 포맷: npm run format
```

- Vite 프록시는 없습니다. 프론트는 `VITE_API_URL`(기본 `http://localhost:5000`)로 백엔드에 직접 요청하고, 백엔드는 CORS + 쿠키로 받습니다.
- 개발할 때는 :5173을 여세요.

### 테스트와 린트

자동 테스트와 린트 설정은 없습니다. 변경한 뒤에는 최소한 아래를 확인하세요.

- 백엔드: `python -m pyflakes backend/api backend/database backend/app.py`, 그리고 바꾼 API를 직접 호출
- 프론트: `npm run build`가 성공하는지

**테스트에서 실제 `sessions.db`를 건드리지 마세요.** 임시 DB를 쓰려면 `database.core.DB_PATH`를 바꿔야 합니다. `database.DB_PATH`를 바꾸면 실제 연결에는 반영되지 않습니다. `app.py`는 import하는 순간 `init_db()`를 실행하므로, **앱을 import하기 전에** 경로를 바꾸세요.

```python
import tempfile
from pathlib import Path
import database.core
database.core.DB_PATH = Path(tempfile.mkdtemp()) / "test.db"
from app import app   # 이 다음에 import
```

## 구조

```text
backend/
  app.py              Flask 앱, CORS, 구글 OAuth, register_api(app), init_db()
  api/                HTTP 라우트 (기능별 블루프린트)
    common.py         상수, require_login / require_admin, validate_text, get_post_offset
    auth.py account.py admin.py posts.py drafts.py comments.py evaluations.py
    appendages.py reports.py curator.py images.py profiles.py
    __init__.py       BLUEPRINTS 목록, register_api
  database/           SQL과 DB 접근 함수 (기능별 모듈)
    core.py           get_db, DB_PATH, POST_TOPICS, SENSITIVE_TYPES, now
    schema.py         init_db: CREATE TABLE + 마이그레이션
    users.py sessions.py address_list.py settings.py posts.py drafts.py comments.py
    appendages.py evaluations.py reports.py curator.py activity.py images.py
    __init__.py       모든 이름을 다시 내보냄 (기존 `from database import X` 호환)
  add_local_admin.py  로컬 개발용 계정 등록 매크로
frontend/src/
  views/              화면 (라우트 하나당 파일 하나)
  router/index.js     라우트
  theme.js            테마·글꼴 설정 (localStorage)
  assets/theme.css    색 팔레트 (CSS 변수)
  assets/fonts.css    글꼴 규칙
```

## 백엔드 규칙

### API

- 새 라우트는 해당 기능의 `api/<기능>.py`에 추가합니다. 새 기능 영역이면 `api/<기능>.py`를 만들고 `api/__init__.py`의 `BLUEPRINTS`에 등록합니다.
- 로그인 확인은 `email, error = require_login()` 다음 `if error: return error`로 합니다. 관리자는 `require_admin()`, 큐레이터는 `api/curator.py`의 `require_curator()`를 씁니다.
- 응답은 JSON입니다. 실패는 `jsonify({"error": "한국어 메시지"}), 상태코드` 형식입니다. 이 메시지는 사용자 화면에 그대로 뜨므로 내부 용어(appendage 등) 대신 화면 용어(리스폰스 등)를 씁니다.
- **작성자 확인(수정·삭제)은 반드시 서버에서 다시 합니다.** 프론트가 버튼을 숨겨도 서버 확인을 생략하지 마세요.
- 사용자 식별: 세션 쿠키 `cj_session` → 이메일 → `generate_user_hash(email)`. DB의 작성자 컬럼(`author_hash` 등)에는 이메일이 아니라 이 해시를 저장합니다.
- 관리자 목록은 `api/common.py`의 `ADMIN_EMAILS`입니다. **로컬 테스트용으로 본인 이메일을 여기에 넣고 커밋하지 마세요.** 로컬에서는 `.env`의 `LOCAL_ADMIN_EMAILS`를 씁니다.

### DB

- DB 함수는 `database/<기능>.py`에 둡니다. API에서는 `from database.posts import get_post`처럼 해당 모듈에서 직접 import합니다.
- 모듈 의존은 한 방향입니다 (`core` ← `settings` ← `posts` ← `drafts` 등). 순환 import를 만들지 마세요.
- `with get_db() as conn:` 블록은 정상 종료 시 commit, 예외 시 rollback합니다. 직접 commit하지 않습니다.
- SQL에는 항상 `?` 자리표시자를 씁니다. 문자열로 값을 끼워 넣지 마세요.
- **컬럼을 추가할 때는 두 곳을 같이 고칩니다.** `schema.py`의 `CREATE TABLE`과, 그 아래 마이그레이션 블록(`PRAGMA table_info` → `ALTER TABLE ... ADD COLUMN`)입니다. 두 곳의 타입과 기본값이 같아야 합니다. `CREATE TABLE IF NOT EXISTS`는 이미 있는 테이블을 바꾸지 않기 때문에, 마이그레이션 블록이 없으면 기존 DB에는 컬럼이 생기지 않습니다.
- 게시글에 필드를 추가할 때는 같이 맞출 곳이 많습니다. `schema.py`, `database/posts.py`의 생성·수정·조회, `api/posts.py`의 검증, 프론트 `PostWriteView.vue`(작성·수정)와 `PostView.vue`(상세)입니다.

### 게시글 임시저장 (`posts.is_temporary`)

- 임시저장 글은 `posts` 테이블에 `is_temporary = 1`로 들어갑니다. 사용자당 하나입니다.
- **사용자에게 보여주는 게시글 조회는 반드시 `is_temporary = 0` 조건을 넣어야 합니다.** 빠뜨리면 남의 임시저장이 목록이나 통계에 나옵니다.
- 정식 게시(`create_post`)는 임시저장 행이 있으면 그 행을 정식 글로 바꿉니다. 이때 `created_at`을 게시 시각으로 정합니다.

## 프론트엔드 규칙

- 요청은 `fetch(`${API_URL}/api/...`, { credentials: 'include' })` 형식입니다. 쿠키 인증이라 `credentials`를 빼면 안 됩니다.
- **색은 hex로 쓰지 말고 `var(--color-...)`를 씁니다.** 토큰과 의미는 `assets/theme.css` 맨 위에 있습니다. 다크 모드 값은 파일 안에 두 번 들어 있습니다(직접 선택 / OS 설정). 색을 고칠 때는 두 곳을 같이 고치세요.
- 버튼 위 글자색은 배경에 맞는 `--color-on-primary`, `--color-on-danger`, `--color-on-accent`를 씁니다. 다크 모드에서는 이 값이 흰색이 아닐 수 있습니다.
- 테마·글꼴 설정은 `theme.js`에 있고 `localStorage`의 `cj-theme`, `cj-font`에 저장됩니다. 같은 키를 `index.html`의 인라인 스크립트도 읽습니다(첫 화면 깜빡임 방지). 키나 값을 바꾸면 두 곳을 같이 바꾸세요.
- 글꼴 CSS는 선택했을 때만 동적으로 불러옵니다 (`theme.js`의 `FONT_LOADERS`). `main.js`에서 글꼴 CSS를 정적으로 import하지 마세요. 한글 글꼴 선언만으로도 수백 KB가 늘어납니다.
- 게시글 본문은 마크다운입니다. `marked`로 변환한 뒤 **반드시 `DOMPurify.sanitize`를 거쳐서** `v-html`에 넣습니다. 밑줄은 `<u>` 태그로 저장합니다.
- 화면 문구는 한국어로 씁니다.

## Git

- **`main`에 직접 커밋하지 않습니다.** 브랜치를 만들고 push한 뒤 `gh pr create`로 PR을 열고, PR에서 머지합니다.
- 커밋 메시지는 `feat:`, `fix:`, `chore:`, `docs:` 접두어에 한국어 요약을 씁니다.
- **커밋하면 안 되는 파일**: `backend/sessions.db`(사용자·세션 데이터), `backend/.env`, `__pycache__/`, `frontend/dist`. 이 저장소는 **공개**입니다. `sessions.db`와 일부 `__pycache__`는 과거에 추적이 시작돼 아직 git에 남아 있으니, `git add .` 대신 바꾼 파일을 지정해서 커밋하세요.
- 브랜치를 바꾸면 git에 추적된 `sessions.db`도 그 브랜치 버전으로 바뀝니다. 로그인이 안 되면 `add_local_admin.py`를 다시 실행하세요.
