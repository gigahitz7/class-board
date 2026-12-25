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

나눠 두면 바뀌는 곳이 한 곳으로 좁혀집니다. 데이터베이스를 바꾸면 `repositories/`와 `database.py`, 가격 상한을 바꾸면 `schemas/`만 고칩니다.

## 설계에서 고른 것

- **GET과 POST를 나눈 이유:** GET은 몇 번을 불러도 데이터가 바뀌지 않아야 합니다. 삭제를 GET 링크로 만들면 검색 로봇이나 브라우저의 미리 읽기가 링크를 따라가다 데이터를 지울 수 있습니다. 그래서 등록, 수정, 삭제는 모두 POST입니다.
- **PRG와 303:** POST의 응답으로 화면을 바로 그리면 새로고침할 때 같은 등록이 반복됩니다. 303은 "이 주소를 GET으로 열라"는 뜻이라 마지막 요청이 GET이 됩니다. 307은 POST를 유지하므로 쓰면 안 됩니다.
- **폼 값을 모두 문자열로 받는 이유:** `price: int = Form()`으로 받으면 숫자가 아닐 때 FastAPI가 JSON 오류를 돌려줍니다. 문자열로 받아 서비스에서 검사하면, 입력한 값을 남긴 채 어느 칸이 왜 틀렸는지 한글로 안내할 수 있습니다.
- **ORM 객체를 화면에 넘기지 않는 이유:** `ClassView`로 바꿔 넘깁니다. 화면이 DB 객체를 실수로 바꾸는 일이 없고, 표의 구조가 바뀌어도 화면은 그대로 둘 수 있습니다.
- **세션을 `Depends(get_db)`로 받는 이유:** 요청마다 새 세션을 열고, 중간에 오류가 나도 `finally`에서 닫습니다.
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

라우터 함수 안에서 검사하고 SQL까지 실행하면 코드는 더 짧습니다. 대신 등록과 수정에 같은 검사를 두 번 적게 되고, 규칙 하나를 시험하려 해도 웹 서버를 띄워야 합니다. 나눠 두면 규칙은 `services/`와 `schemas/`에 한 번만 있고 두 화면이 함께 씁니다. 파일이 늘고 단순한 조회도 세 단계를 거치는 것은 이 구조의 대가입니다.

`test_layers_do_not_skip`이 라우터에 SQLAlchemy가, 서비스에 FastAPI가 섞이지 않았는지 검사합니다.

## 보너스

- **검색:** `GET /classes?q=`와 `LIKE`. 검색어의 `%`, `_`는 글자 그대로 찾습니다.
- **검증:** 빈칸, 숫자가 아닌 값, 범위를 벗어난 값, 긴 글은 저장하지 않고 입력칸 아래에 이유를 보여 줍니다.
- **수정·삭제 흐름:** 상세에서 수정으로 이어지고, 삭제는 한 번 더 눌러야 실행됩니다. 자바스크립트는 쓰지 않습니다.

실제 요청과 응답은 [docs/run.md](docs/run.md)에 있습니다.
