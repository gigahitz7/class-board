# 실행 기록

새 가상환경에 `requirements.txt`만 설치하고 얻은 출력 원문입니다. 브라우저가 보내는 것과 같은 요청을 `curl`로 보냈습니다.

## 1. 서버 기동

```text
$ (.venv/bin/uvicorn main:app > server.log 2>&1 &) ; sleep 3; cat server.log
INFO:     Started server process [15250]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
$ curl -s http://localhost:8000/ | grep -E "<h1>|<p>|class=\"button"
  <h1>오늘은 어떤 걸<br>만들어 볼까요?</h1>
  <p>동네 공방의 원데이 클래스를 모아 두는 게시판입니다. 클래스를 등록하고, 찾아보고, 고치고, 지울 수 있습니다.</p>
    <a class="button" href="/classes">클래스 목록 보기</a>
    <a class="button plain" href="/classes/new">새 클래스 등록</a>
```

## 2. 등록: POST → 303 → GET

```text
$ curl -s -i --data-urlencode "title=물레로 만드는 머그컵" --data-urlencode "teacher=한도예" -d "price=55000&capacity=3" --data-urlencode "description=흙 반죽부터 시작합니다." http://localhost:8000/classes/new | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /classes/1?done=created
$ curl -s "http://localhost:8000/classes/1?done=created" | grep -E "notice|<h1>|<dd>|description"
    <p class="notice" role="status">클래스를 등록했습니다.</p>
  <h1>물레로 만드는 머그컵</h1>
    <div><dt>강사</dt><dd>한도예</dd></div>
    <div><dt>가격</dt><dd>55,000원</dd></div>
    <div><dt>정원</dt><dd>3명</dd></div>
    <div><dt>등록</dt><dd>2026-12-25 15:26</dd></div>
    <div><dt>번호</dt><dd>1</dd></div>
  <p class="description">흙 반죽부터 시작합니다.</p>
```

등록 응답에는 화면이 없고 이동할 주소만 있습니다. 브라우저는 그 주소를 GET으로 엽니다. 이때 새로고침하면 마지막 요청인 GET만 반복됩니다. 세 번 새로고침한 뒤 DB를 직접 열어 봤습니다.

```text
$ for i in 1 2 3; do curl -s -o /dev/null -w "새로고침 $i: %{http_code}\n" "http://localhost:8000/classes/1?done=created"; done
새로고침 1: 200
새로고침 2: 200
새로고침 3: 200
$ python3 -c "import sqlite3; print(sqlite3.connect('database.db').execute('SELECT id, title, teacher, price, capacity FROM classes').fetchall())"
[(1, '물레로 만드는 머그컵', '한도예', 55000, 3)]
```

한 건뿐입니다.

## 3. 목록과 검색

```text
$ curl -s -o /dev/null --data-urlencode "title=소이 캔들 만들기" --data-urlencode "teacher=서향초" -d "price=35000&capacity=6" http://localhost:8000/classes/new
$ curl -s http://localhost:8000/classes | grep -E "<strong>|ticket-price"
        <strong>소이 캔들 만들기</strong>
      <span class="ticket-price">35,000원</span>
        <strong>물레로 만드는 머그컵</strong>
      <span class="ticket-price">55,000원</span>
$ curl -s -G --data-urlencode "q=캔들" http://localhost:8000/classes | grep -E "result|<strong>"
<p class="result">‘캔들’ 검색 결과 1개 · <a href="/classes">전체 보기</a></p>
        <strong>소이 캔들 만들기</strong>
```

## 4. 수정과 삭제

```text
$ curl -s -i --data-urlencode "title=물레로 만드는 머그컵" --data-urlencode "teacher=한도예" -d "price=60000&capacity=4" http://localhost:8000/classes/1/edit | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /classes/1?done=updated
$ python3 -c "import sqlite3; print(sqlite3.connect('database.db').execute('SELECT id, price, capacity FROM classes').fetchall())"
[(1, 60000, 4), (2, 35000, 6)]
$ curl -s -i -X POST http://localhost:8000/classes/1/delete | grep -iE "^HTTP|^location"
HTTP/1.1 303 See Other
location: /classes?done=deleted
$ python3 -c "import sqlite3; print(sqlite3.connect('database.db').execute('SELECT id, title FROM classes').fetchall())"
[(2, '소이 캔들 만들기')]
```

## 5. 없는 데이터와 잘못된 입력

```text
$ curl -s -w "상태 코드 %{http_code}\n" http://localhost:8000/classes/1 | grep -E "<h1>|상태"
<h1>해당 클래스를 찾을 수 없습니다</h1>
</html>상태 코드 404
$ curl -s -w "상태 코드 %{http_code}\n" -d "title=&price=abc&capacity=0" http://localhost:8000/classes/new | grep -E "class=\"error|role=\"alert|상태"
<p class="notice bad" role="alert">저장하지 않았습니다. 표시된 4곳을 고쳐 주세요.</p>
  <p class="error" id="title-error">제목을 입력해 주세요.</p>
  <p class="error" id="teacher-error">강사 이름을 입력해 주세요.</p>
  <p class="error" id="price-error">가격은 0부터 10,000,000 사이의 숫자로 입력해 주세요.</p>
  <p class="error" id="capacity-error">정원은 1부터 100 사이의 숫자로 입력해 주세요.</p>
</html>상태 코드 422
$ python3 -c "import sqlite3; print(sqlite3.connect('database.db').execute('SELECT COUNT(*) FROM classes').fetchall())"
[(1,)]
```

네 칸이 틀렸다고 안내하고, 저장된 건수는 그대로입니다.

## 6. 서버 로그

```text
$ grep -E "POST|303" server.log
INFO:     127.0.0.1:42336 - "POST /classes/new HTTP/1.1" 303 See Other
INFO:     127.0.0.1:42376 - "POST /classes/new HTTP/1.1" 303 See Other
INFO:     127.0.0.1:42412 - "POST /classes/1/edit HTTP/1.1" 303 See Other
INFO:     127.0.0.1:42418 - "POST /classes/1/delete HTTP/1.1" 303 See Other
INFO:     127.0.0.1:42428 - "POST /classes/new HTTP/1.1" 422 Unprocessable Content
```

## 7. 자동 테스트

```text
$ .venv/bin/python -m unittest -v 2>&1 | grep -E "ok$|FAIL|ERROR|^OK" | sed -E 's/ \(tests[^)]*\)//'
test_crud_flow_is_stored_in_sqlite ... ok
test_failed_edit_keeps_old_value ... ok
test_home_has_links ... ok
test_html_is_escaped ... ok
test_invalid_input_is_not_saved_and_is_kept_on_screen ... ok
test_missing_class ... ok
test_refresh_after_create_does_not_repeat ... ok
test_search ... ok
라우터에 SQLAlchemy 문장이, 서비스에 웹 코드가 섞이지 않았는지 본다. ... ok
OK
```
