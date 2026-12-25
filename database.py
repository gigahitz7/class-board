"""SQLite 연결과 세션."""

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DB_PATH = Path(__file__).parent / "database.db"

# 요청은 여러 스레드에서 처리될 수 있어 SQLite의 "같은 스레드만" 검사를 끈다.
# 세션은 요청마다 새로 만들므로 두 요청이 하나의 세션을 함께 쓰는 일은 없다.
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """모든 ORM 모델의 부모."""


def get_db():
    """요청 하나에 세션 하나를 빌려주고, 끝나면 반드시 닫는다(Depends용)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
