# PythonAnywhere로 옮기기

지금은 컴퓨터에서 서버 세 개(백엔드, 화면, ngrok)를 켜 두어야 합니다. PythonAnywhere에서는 Flask 하나가 화면과 API를 같이 내보내므로 컴퓨터를 꺼도 됩니다. DB는 지금처럼 SQLite 파일(`sessions.db`) 하나이고, 게시글 이미지와 프로필 사진도 그 안에 있습니다.

아래에서 `<사용자이름>`은 모두 PythonAnywhere 사용자 이름으로 바꿉니다.

## 0. 요금제 고르기

2026년 12월에 확인한 값입니다. 가입 전에 [요금 안내](https://www.pythonanywhere.com/pricing/)를 다시 확인하세요.

| | 무료 (Beginner) | Developer (월 $10) |
| --- | --- | --- |
| 동시에 처리하는 요청 (web worker) | 1개 | 3개 |
| 저장 공간 | 512MB | 5GB |
| 웹 앱 유지 | 1개월마다 직접 연장해야 함 | 계속 |
| 자동 작업 (백업 등) | 없음 | 있음 |
| 내 도메인 | 안 됨 | 됨 |

무료로 먼저 시험하고, 회원에게 공개할 때 유료로 바꾸는 것을 권합니다. 무료는 요청을 한 번에 하나씩 처리해 여러 명이 동시에 쓰면 느려집니다. 구글 로그인에 필요한 주소는 무료 계정에서도 접속이 허용됩니다.

사용자 이름이 그대로 사이트 주소(`https://<사용자이름>.pythonanywhere.com`)가 되니 신중하게 고르세요. `eu.pythonanywhere.com`에서 가입했다면 주소는 `https://<사용자이름>.eu.pythonanywhere.com`입니다. 아래의 주소도 모두 이렇게 바꿉니다.

## 1. 구글 로그인 주소 추가

Google Cloud Console → API 및 서비스 → 사용자 인증 정보 → 지금 쓰는 OAuth 클라이언트의 **승인된 리디렉션 URI**에 추가합니다. 기존 주소는 지우지 마세요.

```text
https://<사용자이름>.pythonanywhere.com/auth/google/callback
```

## 2. 코드 받기

PythonAnywhere의 **Consoles → Bash**에서 실행합니다. 파이썬은 3.12로 개발했습니다. 3.12가 없으면 3.13을 쓰고, 4번에서도 같은 버전을 고르세요.

```bash
git clone --depth 1 https://github.com/chung-un-ji-rim/CUJR.git ~/CUJR
mkvirtualenv --python=/usr/bin/python3.12 cujr
pip install -r ~/CUJR/backend/requirements.txt
```

## 3. 화면, DB, 설정 올리기

**내 컴퓨터**의 저장소 루트에서 실행합니다. `deploy/out/`에 `dist.zip`과 `sessions-<시각>.db`가 생깁니다.

```powershell
python deploy/make_package.py
```

> 실제로 옮기는 날에는 **기존 서버를 먼저 끄고** 이 명령을 실행하세요. 복사한 뒤에 기존 사이트에 올라온 글은 새 사이트로 넘어오지 않습니다.

두 파일을 PythonAnywhere의 **Files** 탭에서 홈 폴더(`/home/<사용자이름>`)에 올리고, Bash에서 제자리에 둡니다. `sessions.db`가 이미 있으면 덮어쓰지 않고 멈춥니다.

```bash
cd ~ && unzip -q dist.zip -d ~/CUJR/frontend && rm dist.zip
[ -e ~/CUJR/backend/sessions.db ] && echo "이미 DB가 있습니다" || mv ~/sessions-*.db ~/CUJR/backend/sessions.db
```

설정 파일을 만들고 값을 채웁니다. 설명은 파일 안에 있습니다.

```bash
cp ~/CUJR/deploy/pythonanywhere.env.example ~/CUJR/backend/.env
chmod 600 ~/CUJR/backend/.env ~/CUJR/backend/sessions.db
nano ~/CUJR/backend/.env
```

컴퓨터의 `.env`를 통째로 복사하지 마세요. `PREVIEW_LOGIN=true`가 들어 있으면 누구나 로그인할 수 있게 됩니다.

웹 앱을 켜기 전에 설정이 맞는지 확인합니다. `준비됐습니다`가 나와야 합니다.

```bash
workon cujr && cd ~/CUJR/backend && python -c "import app; print('준비됐습니다')"
```

## 4. 웹 앱 만들기

**Web** 탭에서 합니다.

1. **Add a new web app → Manual configuration** → 2번에서 쓴 파이썬 버전. (Flask를 고르지 마세요. 예제 앱이 만들어집니다.)
2. **Virtualenv**: `cujr`
3. **WSGI configuration file**을 열어 내용을 모두 지우고 [pythonanywhere_wsgi.py](pythonanywhere_wsgi.py)의 내용을 붙여 넣은 뒤 `<사용자이름>`을 바꿉니다.
4. **Static files**에 한 줄을 추가합니다. 화면 파일을 Flask 대신 PythonAnywhere가 바로 내보내서 빨라집니다.

   | URL | Directory |
   | --- | --- |
   | `/assets/` | `/home/<사용자이름>/CUJR/frontend/dist/assets` |

   다른 폴더는 추가하지 마세요. 특히 `backend`를 넣으면 DB와 비밀키가 공개됩니다.
5. **Force HTTPS**를 켭니다.
6. 맨 위의 **Reload**를 누릅니다.

## 5. 확인

- [ ] `https://<사용자이름>.pythonanywhere.com`에 로그인 화면이 나온다
- [ ] "로그인 없이 둘러보기" 버튼이 **보이지 않는다**
- [ ] 구글 로그인이 되고, 주소록에 없는 계정은 거절된다
- [ ] 기존 글, 댓글, 이미지, 프로필 사진이 보인다
- [ ] 글 화면(`/post/번호`)에서 새로고침해도 화면이 나온다
- [ ] 시험 글을 쓰고 이미지를 올린 뒤 지울 수 있다
- [ ] 휴대폰에서 앱으로 설치된다

오류가 나면 Web 탭의 **Error log** 맨 아래를 보세요.

| 증상 | 확인할 것 |
| --- | --- |
| `redirect_uri_mismatch` | 1번의 주소와 `.env`의 `FRONTEND_URL`이 정확히 같은지 (`https`, 끝의 `/`) |
| 로그인한 뒤 다시 로그인 화면 | `https://`로 열었는지, `COOKIE_SECURE=true`인지 |
| `빌드한 화면이 없습니다` | `~/CUJR/frontend/dist/index.html`이 있는지 |
| `.env`를 고쳤는데 그대로 | Web 탭에서 **Reload** |

## 시험용 DB를 실제 DB로 바꾸기

시험 삼아 먼저 올렸다면, 실제로 옮기는 날에 DB만 바꿉니다. **시험하는 동안 새 사이트에 쓴 글은 사라집니다.**

1. 기존 서버를 끄고, 내 컴퓨터에서 `python deploy/make_package.py --only db`를 실행합니다.
2. 새로 생긴 `sessions-<시각>.db`를 Files 탭에서 홈 폴더에 올립니다.
3. Bash에서 바꾼 뒤 Web 탭에서 **Reload**를 누릅니다. 시험용 DB는 `sessions-test.db`로 남습니다.

```bash
cd ~/CUJR/backend && ls ~/sessions-*.db && mv sessions.db sessions-test.db && mv ~/sessions-*.db sessions.db && chmod 600 sessions.db
```

## 6. 회원에게 알릴 것

- 주소가 바뀌고, 한 번 다시 로그인해야 합니다.
- 설치한 앱은 옛 주소를 엽니다. 지우고 새 주소에서 다시 설치해야 합니다.
- 꾸미기, 화면 밝기, 글꼴은 기기와 주소별로 저장돼서 다시 골라야 합니다.

새 사이트가 며칠 문제없이 돌아갈 때까지 기존 컴퓨터의 `sessions.db`를 지우지 마세요. 문제가 생기면 기존 방식(`start-ngrok.ps1`)으로 되돌릴 수 있습니다. 단, 그동안 새 사이트에 쓴 글은 옛 DB에 없습니다.

## 옮긴 뒤 업데이트하기

DB는 다시 올리지 않습니다. **서버의 DB가 원본입니다.**

```bash
cd ~/CUJR && git pull
workon cujr && pip install -r backend/requirements.txt
```

화면이 바뀌었으면 내 컴퓨터에서 `python deploy/make_package.py --only dist`를 실행해 `dist.zip`을 올리고 바꿉니다.

```bash
cd ~/CUJR/frontend && unzip -q ~/dist.zip -d new && rm -rf dist && mv new/dist dist && rmdir new && rm ~/dist.zip
```

마지막으로 Web 탭에서 **Reload**를 누릅니다.

## 백업

```bash
python3 ~/CUJR/deploy/make_package.py --only db
```

`~/CUJR/deploy/out/`에 날짜가 붙은 복사본이 생깁니다. Files 탭에서 내 컴퓨터로 내려받아 두세요. 유료 계정은 **Tasks** 탭에 이 명령을 매일 실행하도록 등록할 수 있습니다. 오래된 복사본은 자동으로 지워지지 않으니 저장 공간을 가끔 확인하세요.
