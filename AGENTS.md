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
python -m venv .venv               # 처음 한 번 (backend/.venv, git에서 무시됨)
.venv\Scripts\activate             # Windows. macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

`backend/.env`가 필요합니다 (git에 올리지 않음).

| 변수 | 필수 | 설명 |
| --- | --- | --- |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | ✅ | 구글 로그인 (`PREVIEW_LOGIN=true`면 생략 가능, 구글 버튼이 숨겨짐) |
| `FLASK_SECRET_KEY` | ✅ | Flask 비밀키 |
| `FRONTEND_URL` | | 로그인 후 돌아갈 주소. 기본값 `http://localhost:5173` |
| `COOKIE_SECURE` | | `true`면 HTTPS 전용 쿠키 |
| `TRUST_PROXY` | | `true`면 프록시의 `X-Forwarded-*` 헤더를 믿음 (HTTPS 프록시 뒤에서만) |
| `SERVE_FRONTEND` | | `true`면 백엔드가 `frontend/dist`의 화면도 내보냄. `FRONTEND_URL`이 이 서버의 공개 주소여야 함 (PythonAnywhere용) |
| `LOCAL_ADMIN_EMAILS` | | 로컬 전용 관리자 이메일 (쉼표 구분) |
| `PREVIEW_LOGIN` | | `true`면 로그인 화면에 "로그인 없이 둘러보기"가 생기고, 누구나 공용 게스트 계정으로 로그인됨. **미리보기 서버에서만 켜세요** |
| `PREVIEW_EMAIL` | | 게스트 계정 이메일. 기본값 `preview@chungunjirim.local` (관리자 아님. 완장 화면까지 보려면 `LOCAL_ADMIN_EMAILS`에 추가) |

- `python app.py`는 디버그 모드라 `.py` 파일을 고치면 자동으로 재시작됩니다. 하지만 **`.env`를 바꿨을 때는 자동 재시작이 안 되니** 직접 재시작하세요.
- DB 파일은 `backend/sessions.db`입니다. 서버 시작 시 `init_db()`가 테이블을 만들고 빠진 컬럼을 추가합니다.
- DB를 스크립트로 직접 고칠 때(게시글 초기화, 주소록 일괄 추가 등)는 먼저 `sqlite3`의 `backup()`으로 `backend/sessions.backup-<시각>.db`를 만드세요. `/backend/*.db` 규칙으로 git에서 무시됩니다.

**로컬에서 내 계정으로 로그인하기**: 로그인은 주소록(`address_list`)에 있는 이메일만 됩니다.

```bash
python backend/add_local_admin.py 내이메일@gmail.com --name 홍길동 --hcu 22    # 관리자 권한 제외: --no-admin
```

### 프론트엔드 (<http://localhost:5173>)

```bash
cd frontend
npm install
npm run dev        # 빌드: npm run build, 포맷: npm run format
```

- 개발 서버(`npm run dev`)에는 Vite 프록시가 없습니다. 프론트는 `http://localhost:5000`으로 백엔드에 직접 요청하고, 백엔드는 CORS + 쿠키로 받습니다.
- 개발할 때는 :5173을 여세요.
- **빌드 결과는 지금 열려 있는 주소로 API를 요청합니다.** 도메인이 바뀌어도 다시 빌드할 필요가 없지만, 화면을 서비스하는 서버가 `/api`, `/auth`를 백엔드로 넘겨야 합니다 (`npm run preview`는 설정돼 있음).
- `VITE_API_URL`은 화면과 API의 주소가 다르게 배포할 때만 지정합니다. 빌드할 때 코드에 박히므로 평소에는 비워 두세요.

### ngrok으로 외부 공개 (휴대폰 테스트)

`npm run preview`(:4173)가 빌드 결과를 서비스하면서 `/api`, `/auth`를 백엔드(:5000)로 넘깁니다(`vite.config.js`의 `preview.proxy`). ngrok은 :4173 하나만 열면 됩니다. 로그인 쿠키가 `SameSite=Lax`라 화면과 API가 같은 주소여야 하기 때문입니다.

1. ngrok 대시보드에서 고정 도메인을 받습니다 (무료 1개).
2. 구글 OAuth 클라이언트의 승인된 리디렉션 URI에 `https://<도메인>/auth/google/callback`을 추가합니다.
3. `backend/.env`: `FRONTEND_URL=https://<도메인>`, `COOKIE_SECURE=true`, `TRUST_PROXY=true`
4. 저장소 루트에서 `powershell -ExecutionPolicy Bypass -File .\start-ngrok.ps1`을 실행합니다. 프론트를 빌드한 뒤, 이미 켜진 서버를 끄고 백엔드·프리뷰·ngrok을 그 창 하나에서 켭니다. 다시 켤 때도 같은 명령을 실행하면 됩니다. Ctrl+C를 누르거나 창을 닫으면 셋 다 꺼지고, 하나가 멈춰도 나머지를 같이 끕니다. 프론트를 안 바꿨으면 `-SkipBuild`를 붙이세요.

- 로컬 개발로 돌아갈 때는 `.env`의 세 값을 `http://localhost:5173`, `false`, `false`로 되돌리고 백엔드를 재시작하세요. 안 그러면 localhost 로그인이 실패합니다.
- 공개용 백엔드는 `python serve.py`(waitress)로 실행합니다. `start-ngrok.ps1`의 기본값이고, `-Dev`를 붙이면 `app.py`로 켭니다(휴대폰으로 확인하며 고칠 때만 잠깐). `python app.py`는 `debug=True`라 오류 화면에 코드가 노출되고 접속이 몰리면 연결을 거부하니 외부에 공개하지 마세요. `serve.py`는 자동 재시작이 없어서 **코드, `.env`, `post_settings.json`을 바꾸면 직접 재시작**해야 합니다.
- **문서·설명에 `<도메인>` 같은 자리표시자를 쓸 때, 그 값을 그대로 빌드나 `.env`에 넣지 마세요.** 실제로 `https://<ngrok-domain>`이 빌드에 들어가 로그인 버튼이 멈춘 적이 있습니다.

### PythonAnywhere 배포

서버를 하나만 켤 수 있어서 Flask가 화면까지 내보냅니다(`SERVE_FRONTEND=true`, `backend/frontend_files.py`). 캐시 규칙은 `vite.config.js`의 `assetCacheHeaders`와 같게 유지하세요. 순서는 [deploy/README.md](deploy/README.md)에 있습니다.

### PWA (앱 설치)

- `vite-plugin-pwa`가 manifest와 서비스 워커를 만듭니다. **서비스 워커와 설치는 빌드 결과(`npm run preview`)에서만 동작합니다.** `npm run dev`에서는 확인할 수 없습니다.
- 첫 방문자는 서비스 워커가 미리 받는 파일 수만큼 요청을 보냅니다(ngrok 무료 플랜은 월 20,000건). `workbox.globPatterns`에는 꼭 필요한 화면 코드만 넣고, 캐시 헤더는 `assetCacheHeaders`가 붙입니다.
- `src/install.js`가 `beforeinstallprompt`를 받아 둡니다. 이 이벤트는 화면이 뜨기 전에 올 수 있어서 `main.js`에서 **가장 먼저** import합니다. 순서를 바꾸지 마세요.
- 설치 버튼은 `components/InstallAppButton.vue`입니다 (로그인 화면, 계정 설정). iOS Safari는 설치 API가 없어서 "공유 → 홈 화면에 추가" 안내를, 카카오톡 등 앱 내 브라우저는 "다른 브라우저로 열기" 안내를 보여줍니다.
- 안드로이드에 설치된 앱의 아래쪽 바는 페이지의 `theme-color`가 아니라 manifest 색을 따릅니다. 그래서 빌드할 때 `manifests/<스킨>-<밝기>.webmanifest`를 만들고(`vite.config.js`의 `skinManifests`) `theme.js`가 연결합니다. manifest의 `id`를 바꾸면 다른 앱으로 취급되니 바꾸지 마세요.
- `vite.config.js`의 `useCredentials: true`를 지우지 마세요. ngrok 무료 플랜은 경고 화면을 통과한 쿠키가 없는 요청에 경고 HTML(`ERR_NGROK_6024`)을 돌려주는데, manifest는 기본적으로 쿠키 없이 요청돼서 설치가 안 됩니다.

### 테스트와 린트

자동 테스트와 린트 설정은 없습니다. 변경한 뒤에는 최소한 아래를 확인하세요.

- 백엔드: `python -m pyflakes backend/api backend/database backend/app.py backend/serve.py`, 그리고 바꾼 API를 직접 호출
- 프론트: `npm run build`가 성공하는지

**테스트에서 실제 `sessions.db`를 건드리지 마세요.** 임시 DB를 쓰려면 `database.core.DB_PATH`를 바꿔야 합니다. `app.py`는 import하는 순간 `init_db()`를 실행하므로, **앱을 import하기 전에** 경로를 바꾸세요.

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
  app.py              Flask 앱, CORS, 구글 OAuth, register_api(app), init_db(). 직접 실행하면 개발 서버
  serve.py            외부 공개용 실행 (waitress, 127.0.0.1:5000)
  api/                HTTP 라우트 (기능별 블루프린트)
    common.py         상수, require_login / require_admin, validate_text, get_post_offset
    auth.py account.py admin.py posts.py drafts.py comments.py evaluations.py
    bookmarks.py appendages.py reports.py curator.py images.py profiles.py inventory.py
    __init__.py       BLUEPRINTS 목록, register_api
  database/           SQL과 DB 접근 함수 (기능별 모듈)
    core.py           DB 연결(get_db, DB_PATH)과 시각 도우미(now, local_date, local_today)만
    recognition.py    일지 인정 규칙 (3명 이상이고 30% 이상이면 미인정, 1주만 집계). 리스폰스 작성 기간(1주)도 여기. 기준값은 여기에만 둘 것
    schema.py         init_db: CREATE TABLE + 마이그레이션
    profile_images.py 프로필 사진 주소(profile_image_sql)와 원본 조회
    users.py sessions.py address_list.py settings.py posts.py drafts.py comments.py
    appendages.py evaluations.py bookmarks.py reports.py curator.py activity.py images.py inventory.py
    __init__.py       비어 있음. 이름을 다시 내보내지 않으니 `from database.<모듈> import X`로 쓸 것
  post_settings.json  글 설정(대분야·대분야 최대 개수·글 유형·민감 유형과 이름·입력 제한 limits)의 유일한 원본. 화면은 /api/post-options로 받음
  post_settings.py    post_settings.json을 읽어 POST_TOPICS·MAX_POST_TOPICS·POST_TYPES·SENSITIVE_TYPES·LIMITS로 내보냄 (DB와 무관한 설정이라 database 밖에 둠)
  image_convert.py    업로드한 이미지를 WebP로 변환 (to_webp), 프로필 사진 축소 (to_thumbnail)
  add_local_admin.py  로컬 개발용 계정 등록 매크로
start-ngrok.ps1       ngrok 공개용 실행 스크립트 (빌드 + 서버 3개)
frontend/src/
  views/              화면 (라우트 하나당 파일 하나)
  components/         여러 화면에서 쓰는 컴포넌트 (AppLogo, RichEditor, InstallAppButton)
  router/index.js     라우트
  config.js           API_URL(백엔드 주소)과 profileImageSrc(프로필 사진 주소)를 정의하는 유일한 곳. 다른 파일은 여기서 import
  me.js               내 정보(fetchMe). 1분 동안 기억하므로 로그아웃·프로필 변경·401 뒤에는 clearMe()를 부를 것
  postListCache.js    홈 글 목록과 검색 결과를 1분 동안 기억. 글이나 댓글을 쓰고 고치고 지우는 기능을 추가하면 성공 뒤에 clearPostLists()를 부를 것
  install.js          PWA 설치 상태 (main.js에서 가장 먼저 import)
  post_settings.js    글 설정을 서버에서 받아 두는 곳. 대분야·글 유형·민감 유형 목록과 글자 수 제한(limits)을 화면에 직접 적지 말고 여기서 꺼내 쓸 것
  theme.js            테마·글꼴 설정 (localStorage)
  assets/theme.css    색 팔레트와 형태 (CSS 변수)
  intro/              청운(기본)·클래식 테마의 로그인 화면 구름 연출. 그림은 clouds/, 시간과 높이는 CloudIntro.vue 위쪽 값
  skins/              꾸미기 테마(스킨). 추가 방법은 skins/README.md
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
- `database/` 모듈은 `post_settings`를 import하지 않습니다. 글 설정 검증은 API(`api/`)에서 합니다.
- 글자 수·개수·이미지 크기 제한은 숫자로 적지 말고 `post_settings.LIMITS["title"]`처럼 씁니다. 값을 바꿀 때는 `post_settings.json`의 `limits`만 고치면 서버 검사와 화면 입력칸이 같이 바뀝니다.
- 사용자가 올린 이미지는 저장하기 전에 `image_convert.to_webp()`를 거칩니다. JPG·PNG·GIF(움직이는 것 포함)를 WebP로 바꾸고, 작아지지 않으면 원본을 돌려주므로 MIME은 반드시 돌려받은 값을 쓰세요. 용량 제한은 변환 전 원본에 적용합니다.
- **글 목록은 `database/posts.py`의 `find_posts()`로 조회합니다.** 거르기와 페이지 나누기를 SQL에서 끝냅니다. 전체 글을 읽은 뒤 파이썬에서 거르지 마세요. 목록의 `content`는 미리보기용 앞부분(`LIST_CONTENT_LENGTH`)뿐이니 전문은 `get_post()`로 받습니다. 글 검색(`search`)도 여기 조건이며, 검색 범위는 같은 파일의 `SEARCH_FIELDS`입니다.
- **응답에 `users.profile_image`를 그대로 넣지 마세요.** 사진 원본(data URL)이라 수백 KB입니다. SQL에서 `profile_image_sql("u")`로 주소(`/api/profile-images/<해시>?v=<버전>`)를 만들고, 화면에서는 `profileImageSrc()`로 감쌉니다. 사진을 저장하는 코드는 `profile_image_version`도 `image_version()`으로 같이 저장해야 합니다.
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
- **모서리와 테두리도 변수를 씁니다.** `border-radius: calc(10px * var(--radius-scale))`, `border: var(--border-width) var(--border-style) var(--color-border)`, 프로필 사진은 `var(--radius-avatar)`, 카드 그림자는 `var(--shadow-surface)`입니다. 카드 상자에는 규칙 **맨 끝에** `border-image: var(--frame); background-image: var(--surface-image);`도 넣습니다(이미지 스킨용). 버튼·분류표·프로필·구분선·상단바용 변수는 `theme.css`의 "이미지 스킨" 아래에 있습니다. `border` 단축 속성은 `border-image`를 지우니 항상 그 앞에 적습니다. 화면 최상위 요소의 배경은 `transparent`로 둡니다. px로 적으면 스킨을 바꿔도 그 부분만 그대로 남습니다.
- 버튼 위 글자색은 배경에 맞는 `--color-on-primary`, `--color-on-danger`, `--color-on-accent`를 씁니다. 다크 모드에서는 이 값이 흰색이 아닐 수 있습니다.
- 테마·글꼴 설정은 `theme.js`에 있고 `localStorage`의 `cj-theme`(밝기), `cj-skin`(스킨), `cj-font`에 저장됩니다. 같은 키를 `index.html`의 인라인 스크립트도 읽습니다(첫 화면 깜빡임 방지). 키나 값을 바꾸면 두 곳을 같이 바꾸세요.
- 꾸미기 화면(`/inventory`): 어떤 스킨을 쓸 수 있는지는 서버가 정합니다(`database/inventory.py`). 기본 테마인 `cheongun`(청운)과 예전 기본 모양인 `default`(클래식)는 모두가, 나머지는 관리자(완장)이거나 `user_items`에 받은 기록이 있는 회원만 씁니다. 장착한 스킨은 기기에만 저장되고, `frontend/src/inventory.js`가 홈과 꾸미기 화면을 열 때 쓸 수 있는지 확인합니다. 스킨 CSS는 누구에게나 내려가므로 이 잠금은 보안 장치가 아닙니다. 지급과 회수는 관리자 API(`/api/admin/skins`)만 있고 화면은 없습니다. 자동 획득 규칙은 아직 미정입니다.
- 글꼴 CSS는 선택했을 때만 동적으로 불러옵니다 (`theme.js`의 `FONT_LOADERS`). `main.js`에서 글꼴 CSS를 정적으로 import하지 마세요. 한글 글꼴 선언만으로도 수백 KB가 늘어납니다.
- 게시글 본문은 마크다운입니다. `marked`로 변환한 뒤 **반드시 `DOMPurify.sanitize`를 거쳐서** `v-html`에 넣습니다. 밑줄은 `<u>` 태그로 저장합니다.
- 화면 문구는 한국어로 씁니다.

## Git

- **`main`에 직접 커밋하지 않습니다.** 브랜치를 만들고 push한 뒤 `gh pr create`로 PR을 열고, PR에서 머지합니다.
- 커밋 메시지는 `feat:`, `fix:`, `chore:`, `docs:` 접두어에 한국어 요약을 씁니다.
- **커밋하면 안 되는 파일**: `backend/sessions.db`(사용자·세션 데이터), `backend/.env`, `__pycache__/`, `frontend/dist`. 이 저장소는 **공개**입니다. 그래도 `git add .` 대신 바꾼 파일을 지정해서 커밋하세요.
- `sessions.db`는 추적이 해제됐지만 **과거 커밋 기록에는 남아 있습니다.** 아직 `sessions.db`를 추적하던 옛 브랜치로 전환하거나, 추적 해제 커밋을 처음 pull할 때 git이 로컬 `sessions.db`를 지우거나 덮어쓸 수 있으니 먼저 복사해 두세요. DB가 비면 서버가 새로 만들고, 로그인은 `add_local_admin.py`로 다시 등록하면 됩니다.
