"""화면과 서비스가 주고받는 데이터 모양(Pydantic).

ORM 모델을 화면에 그대로 넘기지 않고 ClassView로 바꿔 넘긴다.
화면이 실수로 DB를 바꾸거나, 세션이 닫힌 뒤 DB를 다시 읽는 일을 막는다.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator


def to_number(value, name, minimum, maximum):
    """폼에서 온 글자를 정수로 바꾼다. 55,000처럼 쉼표가 있어도 받는다."""
    text = str(value).strip().replace(",", "")
    if not text:
        raise ValueError(f"{name}을 입력해 주세요.")
    if not (text.isascii() and text.isdigit()) or not minimum <= int(text[:12]) <= maximum:
        raise ValueError(f"{name}은 {minimum:,}부터 {maximum:,} 사이의 숫자로 입력해 주세요.")
    return int(text)


def to_text(value, name, maximum):
    text = value.strip()
    if not text:
        raise ValueError(f"{name}을 입력해 주세요.")
    if len(text) > maximum:
        raise ValueError(f"{name}은 {maximum}자까지 쓸 수 있습니다. 지금 {len(text)}자입니다.")
    return text


class ClassInput(BaseModel):
    """등록·수정 폼에서 받은 값. 통과한 값만 저장한다."""

    title: str
    teacher: str
    price: int
    capacity: int
    description: str = ""

    @field_validator("title", mode="before")
    @classmethod
    def check_title(cls, value):
        return to_text(value, "제목", 60)

    @field_validator("teacher", mode="before")
    @classmethod
    def check_teacher(cls, value):
        return to_text(value, "강사 이름", 30)

    @field_validator("price", mode="before")
    @classmethod
    def check_price(cls, value):
        return to_number(value, "가격", 0, 10_000_000)

    @field_validator("capacity", mode="before")
    @classmethod
    def check_capacity(cls, value):
        return to_number(value, "정원", 1, 100)

    @field_validator("description", mode="before")
    @classmethod
    def check_description(cls, value):
        text = value.strip()
        if len(text) > 2000:
            raise ValueError(f"소개는 2,000자까지 쓸 수 있습니다. 지금 {len(text):,}자입니다.")
        return text


class ClassView(BaseModel):
    """화면에 보여 줄 값."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    teacher: str
    price: int
    capacity: int
    description: str
    created_at: datetime
