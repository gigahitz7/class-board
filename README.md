# class-board

동네 공방의 원데이 클래스를 등록하고, 보고, 고치고, 지우는 게시판형 웹 서비스입니다. FastAPI, SQLAlchemy, Jinja2로 만들었고 데이터는 SQLite 파일에 저장됩니다.

## 실행

Python 3.10 이상이 필요합니다.

```bash
python3 -m venv .venv                  # 1. 가상환경 만들기
source .venv/bin/activate              #    Windows: .venv\Scripts\activate
pip install -r requirements.txt        # 2. 패키지 설치
uvicorn main:app --reload              # 3. 서버 실행
```

브라우저에서 <http://localhost:8000>을 엽니다. 처음 실행하면 프로젝트 폴더에 `database.db`가 생깁니다.

```bash
python -m unittest                     # 자동 테스트 9개. 임시 DB를 쓰므로 database.db는 그대로입니다
```

저장된 데이터는 DB Browser for SQLite로 `database.db`를 열거나 아래 명령으로 봅니다.

```bash
python -c "import sqlite3; print(sqlite3.connect('database.db').execute('SELECT * FROM classes').fetchall())"
```

## 화면

| 주소 | 방식 | 하는 일 | 다음 화면 |
|---|---|---|---|
| `/` | GET | 홈 | |
| `/classes`, `/classes?q=머그` | GET | 목록, 제목 검색 | |
| `/classes/new` | GET | 등록 폼 | |
| `/classes/new` | POST | 저장 | 303 → 상세 |
| `/classes/{번호}` | GET | 상세(전체 필드) | |
| `/classes/{번호}/edit` | GET | 수정 폼 | |
| `/classes/{번호}/edit` | POST | 저장 | 303 → 상세 |
| `/classes/{번호}/delete` | POST | 삭제 | 303 → 목록 |

없는 번호는 404와 함께 "해당 클래스를 찾을 수 없습니다"를 보여 줍니다.

**관리 대상(모델 1개):** 클래스 — 제목, 강사, 가격, 정원, 소개, 등록일시

## 실행 확인

새 가상환경에 `requirements.txt`만 설치하고 실제로 실행한 출력입니다. 전체 기록은 [docs/run.md](docs/run.md)에 있습니다.

**1. 서버 기동과 홈 화면**

```text
$ (.venv/bin/uvicorn main:app > server.log 2>&1 &) ; sleep 3; grep running server.log
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
$ curl -s -w "상태 코드 %{http_code}\n" http://localhost:8000/ | grep -E "<h1>|<p>|class=\"button|상태"
  <h1>오늘은 어떤 걸<br>만들어 볼까요?</h1>
  <p>동네 공방의 원데이 클래스를 모아 두는 게시판입니다. 클래스를 등록하고, 찾아보고, 고치고, 지울 수 있습니다.</p>
    <a class="button" href="/classes">클래스 목록 보기</a>
    <a class="button plain" href="/classes/new">새 클래스 등록</a>
</html>상태 코드 200
```

**2. 등록 → 303 이동 → 새로고침 세 번 → DB에는 한 건**

```text
$ curl -s -i --data-urlencode "title=물레로 만드는 머그컵" --data-urlencode "teacher=한도예" -d "price=55000&capacity=3" http://localhost:8000/classes/new | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /classes/1?done=created
$ for i in 1 2 3; do curl -s -o /dev/null -w "새로고침 $i: GET %{http_code}\n" "http://localhost:8000/classes/1?done=created"; done
새로고침 1: GET 200
새로고침 2: GET 200
새로고침 3: GET 200
$ ls database.db; python3 -c "import sqlite3; print(sqlite3.connect('database.db').execute('SELECT id, title, teacher, price, capacity FROM classes').fetchall())"
database.db
[(1, '물레로 만드는 머그컵', '한도예', 55000, 3)]
```

등록 응답이 화면이 아니라 "다른 주소를 GET으로 열라"는 303이라, 브라우저에 남는 마지막 요청은 GET입니다. 그래서 새로고침해도 등록이 반복되지 않습니다.

**3. 목록, 상세, 수정, 삭제**

```text
$ curl -s http://localhost:8000/classes | grep -E "<strong>|ticket-price"
        <strong>물레로 만드는 머그컵</strong>
      <span class="ticket-price">55,000원</span>
$ curl -s http://localhost:8000/classes/1 | grep -E "<h1>|<dd>|/edit|/delete|목록으로"
  <h1>물레로 만드는 머그컵</h1>
    <div><dt>강사</dt><dd>한도예</dd></div>
    <div><dt>가격</dt><dd>55,000원</dd></div>
    <div><dt>정원</dt><dd>3명</dd></div>
    <div><dt>등록</dt><dd>2026-12-25 16:21</dd></div>
    <div><dt>번호</dt><dd>1</dd></div>
  <a class="button" href="/classes/1/edit">수정</a>
    <form method="post" action="/classes/1/delete">
  <a class="back" href="/classes">목록으로</a>
$ curl -s -i --data-urlencode "title=물레로 만드는 머그컵" --data-urlencode "teacher=한도예" -d "price=60000&capacity=4" http://localhost:8000/classes/1/edit | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /classes/1?done=updated
$ python3 -c "import sqlite3; print('수정 후', sqlite3.connect('database.db').execute('SELECT id, price, capacity FROM classes').fetchall())"
수정 후 [(1, 60000, 4)]
$ curl -s -i -X POST http://localhost:8000/classes/1/delete | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /classes?done=deleted
$ python3 -c "import sqlite3; print('삭제 후', sqlite3.connect('database.db').execute('SELECT * FROM classes').fetchall())"
삭제 후 []
```

**4. 없는 데이터를 열면**

```text
$ curl -s -w "상태 코드 %{http_code}\n" http://localhost:8000/classes/1 | grep -E "<h1>|<p>|상태"
<h1>해당 클래스를 찾을 수 없습니다</h1>
<p>삭제되었거나 주소가 잘못되었습니다.</p>
<p><a class="button" href="/classes">클래스 목록 보기</a></p>
</html>상태 코드 404
```

**5. 브라우저 화면**

| 홈 | 등록 직후 상세 |
|---|---|
| ![홈](docs/screens/1-home.png) | ![등록 직후](docs/screens/2-created.png) |
| **목록** | **없는 번호** |
| ![목록](docs/screens/3-list.png) | ![없는 클래스](docs/screens/5-missing.png) |

빈칸과 잘못된 값을 넣고 저장했을 때:

![입력 오류](docs/screens/4-invalid.png)

## 요청이 지나가는 길

등록 버튼을 눌렀을 때입니다.

```mermaid
sequenceDiagram
  participant B as 브라우저
  participant R as routers/classes.py
  participant S as services/class_service.py
  participant P as repositories/class_repository.py
  participant D as SQLite
  B->>R: POST /classes/new (폼)
  R->>S: create(form)
  S->>S: ClassInput으로 검사
  S->>P: add(StudioClass)
  P->>D: INSERT, COMMIT
  P-->>S: 번호가 붙은 객체
  S-->>R: 번호
  R-->>B: 303 /classes/1?done=created
  B->>R: GET /classes/1
  R->>S: get(1)
  S->>P: find(1)
  P->>D: SELECT
  S-->>R: ClassView
  R-->>B: detail.html을 그린 화면
```

## 구조

| 폴더 | 역할 | 모르는 것 |
|---|---|---|
| `routers/` | 폼에서 값 꺼내기, 화면 고르기, 리다이렉트 | SQL, 검증 규칙 |
| `services/` | 입력 검사, 없는 데이터 판단 | HTTP, SQL |
| `repositories/` | SQLAlchemy로 저장·조회 | HTTP, 검증 규칙 |
| `models/` | `classes` 표와 짝을 이루는 ORM 클래스 | |
| `schemas/` | 입력값과 화면용 값의 모양(Pydantic) | |
| `templates/`, `static/` | Jinja2 화면, CSS | |
| `database.py` | 연결과 `get_db`(요청마다 세션 하나) | |

나눠 두면 바뀌는 곳이 한 곳으로 좁혀집니다. 데이터베이스를 바꾸면 드라이버와 `database.py`, 가격 상한을 바꾸면 `schemas/`만 고칩니다.

## 설계에서 고른 것

- **GET과 POST를 나눈 이유:** GET은 몇 번을 불러도 데이터가 바뀌지 않아야 합니다. 삭제를 GET 링크로 만들면 검색 로봇이나 브라우저의 미리 읽기가 링크를 따라가다 데이터를 지울 수 있습니다. 그래서 등록, 수정, 삭제는 모두 POST입니다.
- **PRG와 303:** POST의 응답으로 화면을 바로 그리면 새로고침할 때 같은 등록이 반복됩니다. 303은 "이 주소를 GET으로 열라"는 뜻이라 마지막 요청이 GET이 됩니다. 307은 POST를 유지하므로 쓰면 안 됩니다.
- **폼 값을 모두 문자열로 받는 이유:** `price: int = Form()`으로 받으면 숫자가 아닐 때 FastAPI가 JSON 오류를 돌려줍니다. 문자열로 받아 서비스에서 검사하면, 입력한 값을 남긴 채 어느 칸이 왜 틀렸는지 한글로 안내할 수 있습니다.
- **ORM 객체를 화면에 넘기지 않는 이유:** `ClassView`로 바꿔 넘깁니다. 화면이 DB 객체를 실수로 바꾸는 일이 없고, 표의 구조가 바뀌어도 화면은 그대로 둘 수 있습니다.
- **세션을 `Depends(get_db)`로 받는 이유:** 요청이 오면 `SessionLocal()`로 세션을 열고(`yield` 앞), 저장소가 `commit`하고, 응답이 끝나면 `finally`에서 닫습니다. 중간에 오류가 나도 닫히므로 연결이 새지 않습니다.
- **ORM이 저장하는 방식:** 새 객체는 `add` 후 `commit`하면 INSERT가 됩니다. 수정은 조회한 객체의 값만 바꾸고 `commit`하면, SQLAlchemy가 바뀐 칸을 찾아 UPDATE를 보냅니다.

## 폼에 적은 값이 DB에 닿기까지

`가격`에 `55,000`을 적고 저장을 누른 경우입니다.

| 순서 | 위치 | 값의 모습 |
|---|---|---|
| 1 | 브라우저의 `<form method="post">` | `price=55%2C000` (요청 본문의 글자) |
| 2 | `routers/classes.py`의 `read_form` — `Form()` 파라미터 | `"55,000"` (문자열) |
| 3 | `services/class_service.py`의 `_validate` → `schemas`의 `ClassInput` | 쉼표를 빼고 범위를 검사해 `55000` (정수) |
| 4 | `StudioClass(**값)` | ORM 객체의 `price` 속성 |
| 5 | `repositories/class_repository.py`의 `add` → `commit` | `INSERT INTO classes …` |

3번에서 규칙에 어긋나면 `InvalidClass`가 나고, 라우터가 2번의 글자를 그대로 폼에 다시 채워 이유와 함께 보여 줍니다. DB에는 닿지 않습니다.

## 한 파일에 쓰지 않은 이유

라우터 함수 안에서 검사하고 SQL까지 실행하면 코드는 더 짧습니다. 대신 등록과 수정에 같은 검사를 두 번 적게 되고, "제목이 비면 저장하지 않는다" 하나를 시험하려 해도 웹 서버와 DB를 띄우고 폼 요청을 흉내 내야 합니다. 지금은 `ClassInput(...)`만 불러 확인할 수 있습니다. 나눠 두면 규칙은 `services/`와 `schemas/`에 한 번만 있고 두 화면이 함께 씁니다. 파일이 늘고 단순한 조회도 세 단계를 거치는 것은 이 구조의 대가입니다.

`test_layers_do_not_skip`이 라우터에 SQLAlchemy가, 서비스에 FastAPI가 섞이지 않았는지 검사합니다.

## 앞으로 바꾼다면

### 데이터베이스를 PostgreSQL로

| 바꾸는 것 | 내용 |
|---|---|
| 드라이버 | `requirements.txt`에 `psycopg[binary]` 추가. SQLite는 파이썬에 들어 있어 필요 없었음 |
| 연결 문자열 | `database.py`의 `sqlite:///…`를 `postgresql+psycopg://사용자:비밀번호@주소/이름`으로. 비밀번호가 들어가므로 코드가 아니라 환경 변수에서 읽음 |
| 연결 옵션 | `check_same_thread`는 SQLite 전용이라 지움 |
| 데이터 | 옛 `database.db`의 행을 옮기는 작업이 따로 필요 |
| 그대로 두는 것 | 라우터, 서비스, 템플릿, 저장소의 쿼리. SQLAlchemy가 데이터베이스에 맞는 SQL로 바꿔 줌 |

다만 `LIKE`의 대소문자 구분은 다릅니다. SQLite는 영문 대소문자를 구분하지 않고 PostgreSQL은 구분하므로, 검색 결과가 달라지지 않게 `icontains`로 바꿔야 합니다.

### 다른 모델과 관계를 맺으면

지금은 강사 이름이 글자라서 같은 강사의 이름을 고치려면 여러 행을 바꿔야 합니다. `Teacher` 모델을 만들면 이렇게 진행합니다.

1. `models/teacher.py`를 만들고, `StudioClass`에 `teacher_id`(외래 키)와 `relationship`을 더합니다.
2. **이미 있는 표를 바꿉니다.** `create_all`은 없는 표만 만들고 있는 표에 칸을 더하지 않습니다. 그래서 마이그레이션이 필요합니다: 빈칸을 허용해 `teacher_id`를 추가 → 강사 이름을 겹치지 않게 `teachers`에 옮김 → 각 행의 `teacher_id`를 채움 → 빈칸 금지로 바꾸고 옛 `teacher` 칸을 지움. 실무에서는 Alembic으로 이 순서를 파일로 남깁니다.
3. `repositories/`에서 강사를 함께 읽고(`joinedload`), `schemas/`의 입력을 이름에서 강사 번호로 바꿉니다.
4. 폼의 입력칸을 선택 목록으로 바꿉니다. 라우터의 흐름(검사 → 저장 → 303)은 그대로입니다.

다음 미션의 [class-reserve](https://github.com/gigahitz7/class-reserve)가 회원, 클래스, 일정, 예약의 관계를 이렇게 구현한 것입니다.

### 화면(SSR) 대신 JSON API(REST)로

| | 지금 (SSR) | REST로 바꾸면 |
|---|---|---|
| `routers/` | `TemplateResponse`와 303 | **바뀜.** `ClassView`를 JSON으로 돌려주고, 등록은 201, 삭제는 204. 새로고침 문제가 없어 PRG도 필요 없음 |
| 주소와 방식 | `POST /classes/1/edit` | `PUT /classes/1`, `DELETE /classes/1`. HTML 폼은 GET과 POST만 보낼 수 있어 지금은 쓰지 못함 |
| 입력 오류 | 폼을 다시 그림 | 422와 `{칸: 이유}` JSON. `InvalidClass.errors`를 그대로 씀 |
| `templates/` | 있음 | 없어지고, 화면은 React 같은 별도 프로그램이 그림 |
| `services/`, `repositories/`, `models/` | | **그대로 씀.** HTTP도 HTML도 모르기 때문 |

`ClassView`가 Pydantic 모델이라 FastAPI가 바로 JSON으로 바꿀 수 있습니다. 두 방식을 함께 두고 싶으면 `routers/api.py`만 더하면 됩니다.

## 보너스

- **검색:** `GET /classes?q=`와 `LIKE`. 검색어의 `%`, `_`는 글자 그대로 찾습니다.
- **검증:** 빈칸, 숫자가 아닌 값, 범위를 벗어난 값, 긴 글은 저장하지 않고 입력칸 아래에 이유를 보여 줍니다.
- **수정·삭제 흐름:** 상세에서 수정으로 이어지고, 삭제는 한 번 더 눌러야 실행됩니다. 자바스크립트는 쓰지 않습니다.
