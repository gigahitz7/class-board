"""원데이 클래스 한 건."""

from datetime import datetime

from sqlalchemy import CheckConstraint, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class StudioClass(Base):
    """classes 표와 짝을 이루는 ORM 모델."""

    __tablename__ = "classes"
    __table_args__ = (CheckConstraint("price >= 0"), CheckConstraint("capacity > 0"))

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(60))
    teacher: Mapped[str] = mapped_column(String(30))
    price: Mapped[int]
    capacity: Mapped[int]
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)
