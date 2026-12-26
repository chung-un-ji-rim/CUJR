# 청운지림

청운지림 지식공동체의 지식 기록 서비스입니다. 회원이 지식을 글로 남기고, 서로의 글에 리스폰스와 댓글을 달며, 평가와 신고로 기록의 질을 함께 관리합니다.

- **백엔드**: Flask + SQLite (`backend/`)
- **프론트엔드**: Vue 3 + Vite SPA, PWA로 설치 가능 (`frontend/`)

## 주요 기능

- **게시글**: 대분야·글 유형(정보·분석·의견·경험·취미)·자유 태그·출처·민감 콘텐츠 표시. 본문은 마크다운이고 이미지를 넣을 수 있으며, 임시저장이 됩니다.
- **글 검색**: 제목·내용·작성자·태그로 찾기. `#태그`로 쓰면 그 태그가 달린 글만 나옵니다.
- **리스폰스와 댓글**: 글에 대한 응답 글(리스폰스)과 댓글·답글.
- **평가와 신고**: 평점·추천, 신고된 글은 큐레이터(최대 2명)가 심사합니다.
- **프로필과 내 활동**: 회원별 글 목록과 활동 기록.
- **완장(관리자)**: 가입 가능한 이메일 주소록, 설정 관리.
- **로그인**: 구글 로그인이며, 주소록에 등록된 이메일만 들어올 수 있습니다.

## 빠르게 실행하기

Python 3.12와 Node.js가 필요합니다.

### 1. 백엔드 (<http://localhost:5000>)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate             # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

실행 전에 `backend/.env`를 만드세요. 이 파일은 git에 올리지 않습니다.

```env
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
FLASK_SECRET_KEY=아무도-모르는-긴-문자열
```

| 변수 | 필수 | 설명 |
| --- | --- | --- |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | ✅ | 구글 로그인용. `PREVIEW_LOGIN=true`면 생략할 수 있습니다 |
| `FLASK_SECRET_KEY` | ✅ | 세션 서명용 비밀키 |
| `FRONTEND_URL` | | 로그인 후 돌아갈 주소. 기본값 `http://localhost:5173` |
| `COOKIE_SECURE` | | `true`면 HTTPS에서만 쿠키 전송 |
| `TRUST_PROXY` | | `true`면 프록시의 `X-Forwarded-*` 헤더를 믿음 (HTTPS 프록시 뒤에서만) |
| `SERVE_FRONTEND` | | `true`면 백엔드가 `frontend/dist`의 화면도 내보냄. `FRONTEND_URL`이 이 서버의 공개 주소여야 함 (PythonAnywhere용) |
| `LOCAL_ADMIN_EMAILS` | | 로컬 전용 관리자 이메일 (쉼표로 구분) |
| `PREVIEW_LOGIN` | | `true`면 구글 없이 공용 게스트 계정으로 둘러볼 수 있음. **미리보기 서버에서만 켜세요** |
| `PREVIEW_EMAIL` | | 게스트 계정 이메일. 기본값 `preview@chungunjirim.local` |

DB(`backend/sessions.db`)는 서버를 처음 켤 때 자동으로 만들어집니다.

**내 계정으로 로그인하기**: 로그인은 주소록에 있는 이메일만 되므로 먼저 등록합니다.

```bash
python backend/add_local_admin.py 내이메일@gmail.com --name 홍길동 --hcu 22   # 관리자 권한 없이: --no-admin
```

### 2. 프론트엔드 (<http://localhost:5173>)

```bash
cd frontend
npm install
npm run dev
```

개발할 때는 <http://localhost:5173>을 엽니다. 개발 서버에서는 프론트가 `http://localhost:5000`으로 백엔드에 요청하고, 빌드 결과는 지금 열려 있는 주소로 요청합니다. 그래서 도메인이 바뀌어도 다시 빌드할 필요가 없습니다.

## 휴대폰에서 테스트하기 (ngrok)

빌드 결과를 `npm run preview`(:4173)로 띄우고 ngrok으로 그 포트 하나만 공개합니다. 프리뷰 서버가 `/api`, `/auth` 요청을 백엔드로 넘겨 줍니다.

1. ngrok 고정 도메인을 받고, 구글 OAuth 리디렉션 URI에 `https://<도메인>/auth/google/callback`을 추가합니다.
2. `backend/.env`에 `FRONTEND_URL=https://<도메인>`, `COOKIE_SECURE=true`, `TRUST_PROXY=true`를 넣습니다.
3. 저장소 루트에서 실행합니다. 빌드 후 백엔드·프리뷰·ngrok을 창 하나에서 켭니다. 이미 켜져 있으면 끄고 다시 켭니다.

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\start-ngrok.ps1   # 프론트를 안 바꿨으면 -SkipBuild, 백엔드를 app.py로 켜려면 -Dev
   ```

로컬 개발로 돌아갈 때는 `.env`의 세 값을 원래대로 되돌리고 백엔드를 재시작하세요.

## PythonAnywhere에 올리기

[deploy/README.md](deploy/README.md)를 순서대로 따라 하세요.

## 설정 바꾸기

자주 바뀌는 값은 한 곳에 모아 두었습니다. 여기만 고치면 서버 검사와 화면이 같이 바뀝니다.

| 바꿀 것 | 파일 |
| --- | --- |
| 대분야 목록, 대분야 최대 개수, 글 유형, 민감 콘텐츠 유형 | `backend/post_settings.json` |
| 글자 수·태그 개수·이미지 크기 제한 | `backend/post_settings.json`의 `limits` |
| 백엔드 주소 (프론트) | `frontend/src/config.js` (`VITE_API_URL`) |
| 색과 다크 모드 | `frontend/src/assets/theme.css` |
| 꾸미기 테마(스킨) 추가 | `frontend/src/skins/` (방법은 그 안의 `README.md`) |

`post_settings.json`을 고친 뒤에는 백엔드가 자동으로 재시작됩니다(`python app.py`로 실행 중일 때). `start-ngrok.ps1`(`python serve.py`)로 실행 중이면 스크립트를 다시 실행해야 합니다. 화면은 새로고침하면 반영됩니다.

## 폴더 구조

```text
backend/
  app.py              Flask 앱, 구글 로그인, 라우트 등록 (개발용 실행)
  serve.py            외부 공개용 실행 (waitress)
  api/                HTTP 라우트 (기능별 파일)
  database/           DB 접근 함수 (기능별 파일), schema.py에 테이블 정의
  post_settings.json  글 설정과 입력 제한
  add_local_admin.py  로컬 계정 등록 도구
frontend/src/
  views/              화면 (라우트 하나당 파일 하나)
  components/         공용 컴포넌트
  router/             라우트
  post_settings.js    서버의 글 설정을 받아 화면에 제공
start-ngrok.ps1       ngrok 공개용 실행 스크립트
```

## 기여하기

- `main`에 직접 커밋하지 말고, 브랜치를 만든 뒤 PR로 머지합니다.
- 커밋 메시지는 `feat:`, `fix:`, `chore:`, `docs:` 접두어에 한국어 요약을 씁니다.
- 이 저장소는 공개입니다. `backend/.env`, `backend/sessions.db`, `frontend/dist`는 절대 커밋하지 마세요.
- 자동 테스트는 없습니다. 바꾼 뒤에는 바꾼 API를 직접 호출해 보고, `npm run build`가 성공하는지 확인하세요.

코드 규칙과 주의할 점은 [AGENTS.md](AGENTS.md)에 자세히 있습니다.

## 라이선스

[MIT License](LICENSE)
