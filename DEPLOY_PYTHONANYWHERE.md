# PythonAnywhere 배포 안내

PythonAnywhere 무료 계정으로 청운지림을 HTTPS 주소에 올리는 순서입니다. 아래에서 `USERNAME`은 PythonAnywhere 아이디로 바꿔 읽으세요. 배포 주소는 `https://USERNAME.pythonanywhere.com`입니다.

## 구조

Flask 하나가 화면(`frontend/dist`)과 API(`/api`, `/auth`)를 같은 주소로 내보냅니다. 화면과 API가 같은 주소에 있어야 로그인 쿠키(`SameSite=Lax`)가 전달됩니다.

| 항목 | 위치 |
| --- | --- |
| 코드 | `/home/USERNAME/CUJR` (git 저장소) |
| 화면 빌드 | `/home/USERNAME/CUJR/frontend/dist` (PC에서 빌드해 올림) |
| DB | `/home/USERNAME/cujr-data/sessions.db` (저장소 밖) |
| 업로드 이미지 | `/home/USERNAME/CUJR/backend/uploads` (git에서 제외됨) |

DB를 저장소 밖에 두는 이유는 `backend/sessions.db`가 git에 들어 있어서, 서버에서 데이터가 바뀐 뒤 `git pull`을 하면 충돌하기 때문입니다.

## 처음 배포

### 1. PC에서 화면 빌드

```powershell
cd frontend
npm install
npm run pack:dist
```

`frontend/dist.zip`이 만들어집니다. `VITE_API_URL`은 설정하지 않습니다. 설정하지 않으면 배포 빌드는 화면과 같은 주소로 API를 호출합니다.

### 2. 코드 받기 (PythonAnywhere의 Bash 콘솔)

Dashboard → **Consoles → Bash**를 엽니다.

```bash
git clone https://github.com/chung-un-ji-rim/CUJR.git
cd CUJR
git checkout main          # 배포할 브랜치
mkdir -p ~/cujr-data
```

### 3. 화면 빌드 올리기

**Files** 탭에서 `/home/USERNAME/CUJR/frontend/`로 이동해 `dist.zip`을 업로드한 뒤, Bash 콘솔에서 압축을 풉니다.

```bash
cd ~/CUJR/frontend
rm -rf dist && unzip -q dist.zip && rm dist.zip
ls dist   # index.html, assets/ 등이 보이면 성공
```

### 4. 가상환경과 패키지

```bash
mkvirtualenv cujr --python=/usr/bin/python3.12
pip install -r ~/CUJR/backend/requirements.txt
```

다음에 콘솔을 열 때는 `workon cujr`로 가상환경을 켭니다.

### 5. `backend/.env` 만들기

```bash
nano ~/CUJR/backend/.env
```

```ini
GOOGLE_CLIENT_ID=구글_클라이언트_ID
GOOGLE_CLIENT_SECRET=구글_클라이언트_시크릿
FLASK_SECRET_KEY=아래_명령으로_만든_값
FRONTEND_URL=https://USERNAME.pythonanywhere.com
COOKIE_SECURE=true
TRUST_PROXY=true
SERVE_FRONTEND=true
DB_PATH=/home/USERNAME/cujr-data/sessions.db
```

`FLASK_SECRET_KEY`는 로컬과 다른 새 값을 씁니다.

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 6. 웹 앱 만들기 (Web 탭)

1. **Add a new web app**을 누릅니다. 도메인은 기본값을 쓰고, 프레임워크는 **Manual configuration**, 파이썬은 **3.12**를 고릅니다.
2. **Virtualenv** 칸에 `/home/USERNAME/.virtualenvs/cujr`를 입력합니다.
3. **WSGI configuration file** 링크를 눌러 내용을 전부 지우고 아래로 바꿉니다.

   ```python
   import sys

   path = "/home/USERNAME/CUJR/backend"
   if path not in sys.path:
       sys.path.insert(0, path)

   from app import app as application  # noqa: E402
   ```

4. **Static files**에 아래 항목을 추가합니다. 선택 사항이지만, 추가하면 화면 파일을 Flask 대신 PythonAnywhere가 직접 보내서 빨라집니다.

   | URL | Directory |
   | --- | --- |
   | `/assets/` | `/home/USERNAME/CUJR/frontend/dist/assets/` |

5. **Force HTTPS**를 켭니다.
6. 맨 위의 **Reload** 버튼을 누릅니다.

### 7. 구글 로그인 콜백 등록

Google Cloud Console → 사용자 인증 정보 → `.env`에 넣은 클라이언트의 **승인된 리디렉션 URI**에 아래 주소를 추가하고 저장합니다. 반영까지 몇 분 걸릴 수 있습니다.

```text
https://USERNAME.pythonanywhere.com/auth/google/callback
```

### 8. 가입 허용 이메일과 관리자 등록

새 DB에는 가입 허용 목록이 비어 있습니다. Bash 콘솔에서 등록합니다.

```bash
workon cujr
cd ~/CUJR/backend
python add_local_admin.py 이메일 --hcu 22 --jirim 1          # 관리자로 등록
python add_local_admin.py 이메일 --hcu 22 --jirim 1 --no-admin  # 일반 회원으로만 허용
```

관리자 권한은 `.env`의 `LOCAL_ADMIN_EMAILS`에 저장되므로, 등록한 뒤 Web 탭에서 **Reload**를 누릅니다.

### 9. 확인

`https://USERNAME.pythonanywhere.com`에 접속해 로그인합니다. 안 되면 Web 탭의 **Error log**를 확인하세요.

## 업데이트

```bash
# PythonAnywhere Bash 콘솔
cd ~/CUJR && git pull
workon cujr && pip install -r backend/requirements.txt   # 패키지가 바뀐 경우만
```

화면이 바뀌었으면 PC에서 `npm run pack:dist`를 다시 실행해 3번처럼 올립니다. 마지막으로 Web 탭에서 **Reload**를 누릅니다.

## 문제 해결

| 증상 | 원인과 해결 |
| --- | --- |
| 구글 화면에 `400 redirect_uri_mismatch` | 7번 콜백 주소가 그 클라이언트에 등록되지 않았거나 아직 반영되지 않았습니다. 주소가 `https://`로 시작하는지, 끝에 `/`가 없는지 확인하세요. |
| 로그인 후 `/?error=login_failed` | Error log에서 `Google 로그인 오류`를 찾으세요. `ProxyError`나 `403 Forbidden`이 보이면 무료 계정의 외부 접속 제한에 걸린 것입니다. |
| `등록되지 않은 이메일 주소입니다` | 8번으로 가입 허용 목록에 이메일을 추가하세요. |
| 화면이 예전 그대로 | 서비스 워커가 예전 화면을 보여주는 경우입니다. 한 번 새로고침하거나, 홈 화면 앱을 완전히 종료했다 다시 여세요. |
| 사이트가 꺼짐 | 무료 계정은 3개월마다 Web 탭에서 **Run until 3 months from today**를 눌러 연장해야 합니다. |
