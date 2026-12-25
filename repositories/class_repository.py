"""DB에 접근하는 유일한 곳. SQLAlchemy 문장은 여기에만 있다."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import StudioClass


class ClassRepository:
    def __init__(self, db: Session):
        self._db = db

    def find_all(self, keyword: str = "") -> list[StudioClass]:
        """최근에 등록한 것부터. keyword가 있으면 제목에 포함된 것만."""
        query = select(StudioClass).order_by(StudioClass.id.desc())
        if keyword:
            # autoescape: 검색어의 %와 _를 "아무 글자"가 아니라 글자 그대로 찾는다
            query = query.where(StudioClass.title.contains(keyword, autoescape=True))
        return list(self._db.scalars(query))

    def find(self, class_id: int) -> StudioClass | None:
        return self._db.get(StudioClass, class_id)

    def add(self, item: StudioClass) -> StudioClass:
        self._db.add(item)
        self._db.commit()
        return item

    def save(self) -> None:
        """불러온 객체에서 바뀐 값을 DB에 반영한다(변경 감지)."""
        self._db.commit()

    def delete(self, item: StudioClass) -> None:
        self._db.delete(item)
        self._db.commit()
