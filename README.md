# 청운지림 (CUJR)

**현대청운고 지식공동체 공식 활동기록 시스템**

청운지림은 지식공동체 회원들이 지식(Knowledge)을 기록하고 서로 반응하며, 공동체 운영규칙에 따른 활동을 공식적으로 남기기 위한 웹 서비스입니다. 이 시스템의 DB가 공동체 공식 활동기록의 기준(Source of Truth)이 되는 것을 목표로 합니다. 전체 기능 범위는 레포 루트의 `지식공동체 시스템 전체 기능명세서 v1.0.txt`를 따릅니다.

> **현재 상태: 개발 초기**
> 로그인, 지식 작성·수정·삭제, 댓글·첨언·추천·별점·신고, 관리자·큐레이터 화면까지 만들어져 있습니다. 활동일 계산, PASS, 적응기간, 큐레이터 추첨, 거버넌스 같은 운영규칙 자동화 기능은 아직 없습니다.

---

## 기술 스택

| 구분 | 사용 기술 |
|---|---|
| 백엔드 | Python, [Flask](https://flask.palletsprojects.com/), SQLite |
| 로그인 | Google OAuth ([Authlib](https://docs.authlib.org/)) + 자체 세션 쿠키 |
| 프론트엔드 | [Vue 3](https://vuejs.org/), [Vite](https://vite.dev/), vue-router, [lucide](https://lucide.dev/) 아이콘 |

---

## 실행 방법

백엔드와 프론트엔드를 각각 실행해야 합니다.

### 1. 준비물

- Python 3.12 이상
- Node.js 22.18 이상 (또는 24.12 이상)
- Google Cloud 콘솔에서 발급한 OAuth 클라이언트 ID / Secret

### 2. 백엔드

`backend/.env` 파일을 만들고 다음 값을 넣습니다. 이 파일은 git에 올라가지 않습니다.

```env
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
FLASK_SECRET_KEY=아무_긴_무작위_문자열
# 선택
FRONTEND_URL=http://localhost:5173
COOKIE_SECURE=false
```

Google OAuth 설정의 "승인된 리디렉션 URI"에는 `http://localhost:5000/auth/google/callback`을 등록합니다.

```bash
cd backend
pip install flask flask-cors authlib python-dotenv requests
python onetime.py    # 처음 한 번만: 관리자 이메일을 가입 허용 명단에 등록
python app.py        # http://localhost:5000
```

반드시 `backend` 폴더 안에서 실행해야 합니다. DB 파일(`backend/sessions.db`)은 처음 실행할 때 자동으로 만들어지고, 새 컬럼이 생기면 서버 시작 시 자동으로 추가됩니다.

### 3. 프론트엔드

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173
```

브라우저에서 `http://localhost:5173`으로 접속합니다. 프론트엔드는 `http://localhost:5000`의 백엔드를 직접 호출합니다.

---

## 주요 기능

**로그인**
구글 계정으로만 로그인할 수 있으며, 관리자가 가입 허용 명단에 등록한 이메일만 들어올 수 있습니다. 회원은 계정 페이지에서 이름과 프로필 사진을 바꿀 수 있습니다.

**지식**
제목, 본문, 14개 공식 대분야, 출처정보, 자유태그(최대 10개)를 붙여 작성합니다. 작성자 본인만 수정·삭제할 수 있고, 피드는 대분야별로 걸러 볼 수 있습니다.

**반응**
댓글과 대댓글(한 단계까지), 본문을 보충하는 첨언, 추천, 0~5점(0.5점 단위) 별점을 남길 수 있습니다.

**신고와 큐레이터**
한 사람이 한 글에 한 번 신고할 수 있고, 신고가 5건 쌓이면 글이 차단되어 큐레이터 화면에 올라갑니다. 큐레이터는 신고를 해제하거나 글을 삭제할 수 있습니다.

**관리자**
관리자 화면에서 가입 허용 명단(이메일, HCU 기수, 지림 기수)을 관리하고 회원에게 큐레이터 권한을 부여·회수합니다.

---

## 화면 구성

| 경로 | 화면 |
|---|---|
| `/` | 로그인 |
| `/home` | 지식 피드 |
| `/post/write`, `/post/:id/edit` | 지식 작성 / 수정 |
| `/post/:id` | 지식 상세 (댓글, 첨언, 추천, 별점, 신고) |
| `/account` | 계정 설정 |
| `/curator` | 큐레이터 신고 처리 |
| `/wanjang` | 관리자 (허용 명단, 큐레이터 권한) |

---

## 폴더 구조

```
CUJR/
├── backend/
│   ├── app.py          # Flask 앱 설정, CORS, Google OAuth, 서버 실행
│   ├── auth.py         # 모든 API 라우트
│   ├── database.py     # DB 테이블 생성·마이그레이션과 모든 SQL
│   └── onetime.py      # 관리자 이메일 최초 등록 스크립트
├── frontend/
│   └── src/
│       ├── router/     # 화면 경로 설정
│       └── views/      # 화면별 Vue 컴포넌트
└── 지식공동체 시스템 전체 기능명세서 v1.0.txt
```

---

## 앞으로의 계획

기능명세서를 기준으로 다음 순서로 진행할 예정입니다.

1. **기반 정리** — 개발 환경과 보안 설정 정비
2. **지식 활동 보완** — 저장(Save), 검색·태그·연도 필터, 민감 콘텐츠 설정, 수정 이력과 숨김 처리
3. **활동 엔진** — 한국 시간 기준 활동일 계산, 3일·3분야, 28일 활동률, PASS, 휴면
4. **가입·적응과 Founding Phase**
5. **큐레이터 체계** — 무작위 추첨, 큐레이터 Inbox, 2인 합의, 감사 로그
6. **기록물** — Weekly, Monthly, Annual, Knowledge Tree
7. **거버넌스와 공동체 운영** — 안건·투표, 회원자격 심의, 알림, 정기모임
8. **운영 안정성** — 관리자 다중화, 백업·복구, 장애 대응

---

## 협업

`main` 브랜치에 직접 커밋하지 않고, 브랜치를 만들어 작업한 뒤 Pull Request로 합칩니다.

## 라이선스

[MIT License](./LICENSE)
