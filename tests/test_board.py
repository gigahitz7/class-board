"""자동 테스트. 실행: python -m unittest

진짜 database.db를 건드리지 않도록 임시 폴더의 DB로 바꿔 놓고 앱을 띄운다.
"""

import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine

import database

FOLDER = tempfile.TemporaryDirectory()
DB_FILE = Path(FOLDER.name) / "test.db"
database.engine = create_engine(f"sqlite:///{DB_FILE}", connect_args={"check_same_thread": False})
database.SessionLocal.configure(bind=database.engine)

from main import app  # noqa: E402  DB를 바꾼 뒤에 불러와야 한다
from tests.client import Browser, Server  # noqa: E402

MUG = {"title": "물레로 만드는 머그컵", "teacher": "한도예", "price": "55,000", "capacity": "3", "description": "흙을 만집니다."}


def rows(query):
    connection = sqlite3.connect(DB_FILE)
    try:
        return connection.execute(query).fetchall()
    finally:
        connection.close()


class BoardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = Server(app).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()
        database.engine.dispose()
        FOLDER.cleanup()

    def setUp(self):
        self.web = Browser(self.server.base)
        connection = sqlite3.connect(DB_FILE)
        connection.execute("DELETE FROM classes")
        connection.commit()
        connection.close()

    def create(self, **changes):
        response = self.web.post("/classes/new", **{**MUG, **changes})
        self.assertEqual(response.status, 303, response.text)
        return int(re.search(r"/classes/(\d+)", response.location)[1])

    def test_home_has_links(self):
        home = self.web.get("/")
        self.assertEqual(home.status, 200)
        self.assertIn('href="/classes"', home.text)
        self.assertIn('href="/classes/new"', home.text)

    def test_crud_flow_is_stored_in_sqlite(self):
        self.assertIn("아직 등록된 클래스가 없습니다", self.web.get("/classes").text)
        number = self.create()
        self.assertEqual(rows("SELECT title, price, capacity FROM classes"), [("물레로 만드는 머그컵", 55000, 3)])
        self.assertIn("물레로 만드는 머그컵", self.web.get("/classes").text)
        detail = self.web.get(f"/classes/{number}").text
        for text in ("물레로 만드는 머그컵", "한도예", "55,000원", "3명", "흙을 만집니다.", f"/classes/{number}/edit", f"/classes/{number}/delete", 'href="/classes"'):
            self.assertIn(text, detail)
        self.assertIn('value="55000"', self.web.get(f"/classes/{number}/edit").text)
        changed = self.web.post(f"/classes/{number}/edit", **{**MUG, "price": "60000"})
        self.assertEqual((changed.status, changed.location), (303, f"/classes/{number}?done=updated"))
        self.assertEqual(rows("SELECT id, price FROM classes"), [(number, 60000)])
        gone = self.web.post(f"/classes/{number}/delete")
        self.assertEqual((gone.status, gone.location), (303, "/classes?done=deleted"))
        self.assertEqual(rows("SELECT * FROM classes"), [])

    def test_refresh_after_create_does_not_repeat(self):
        response = self.web.post("/classes/new", **MUG)
        for _ in range(3):  # 이동한 화면에서 새로고침 세 번
            self.assertIn("클래스를 등록했습니다", self.web.get(response.location).text)
        self.assertEqual(rows("SELECT COUNT(*) FROM classes"), [(1,)])

    def test_missing_class(self):
        for path in ("/classes/999", "/classes/999/edit", "/classes/abc", "/classes/0", "/classes/99999999999999999999"):
            response = self.web.get(path)
            self.assertEqual(response.status, 404, path)
            self.assertIn("해당 클래스를 찾을 수 없습니다", response.text)
        self.assertEqual(self.web.post("/classes/999/delete").status, 404)
        self.assertEqual(self.web.post("/classes/999/edit", **MUG).status, 404)
        self.assertIn("없는 페이지입니다", self.web.get("/nothing").text)

    def test_invalid_input_is_not_saved_and_is_kept_on_screen(self):
        response = self.web.post("/classes/new", title="  ", teacher="한도예", price="비쌈", capacity="0")
        self.assertEqual(response.status, 422)
        for text in ("제목을 입력해 주세요", "가격은 0부터", "정원은 1부터", 'value="비쌈"', 'value="한도예"', "3곳"):
            self.assertIn(text, response.text)
        self.assertEqual(self.web.post("/classes/new").status, 422)
        for changes in ({"price": "-1"}, {"price": "1" * 30}, {"price": "１２"}, {"title": "가" * 61}, {"description": "가" * 2001}):
            self.assertEqual(self.web.post("/classes/new", **{**MUG, **changes}).status, 422, changes)
        self.assertEqual(rows("SELECT COUNT(*) FROM classes"), [(0,)])

    def test_failed_edit_keeps_old_value(self):
        number = self.create()
        self.assertEqual(self.web.post(f"/classes/{number}/edit", **{**MUG, "title": ""}).status, 422)
        self.assertEqual(rows("SELECT title FROM classes"), [("물레로 만드는 머그컵",)])

    def test_search(self):
        self.create()
        self.create(title="100% 양모 펠트")
        found = self.web.get("/classes?q=머그").text
        self.assertIn("검색 결과 1개", found)
        self.assertNotIn("펠트", found)
        self.assertIn("검색 결과 1개", self.web.get("/classes?q=%25").text)  # % 글자 자체를 찾는다
        self.assertIn("클래스가 없습니다", self.web.get("/classes?q=없는말").text)

    def test_html_is_escaped(self):
        number = self.create(title="<script>alert(1)</script>")
        for path in ("/classes", f"/classes/{number}", f"/classes/{number}/edit"):
            self.assertNotIn("<script>", self.web.get(path).text)


class LayerTest(unittest.TestCase):
    def test_layers_do_not_skip(self):
        """라우터에 SQLAlchemy 문장이, 서비스에 웹 코드가 섞이지 않았는지 본다."""
        root = Path(__file__).parent.parent
        self.assertNotRegex((root / "routers/classes.py").read_text(encoding="utf-8"), r"sqlalchemy|repositories|models")
        self.assertNotRegex((root / "services/class_service.py").read_text(encoding="utf-8"), r"fastapi|sqlalchemy")


if __name__ == "__main__":
    unittest.main()
