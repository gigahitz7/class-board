"""클래스에 관한 규칙. 웹(요청, 화면)도 SQL도 모른다."""

from pydantic import ValidationError

from models import StudioClass
from repositories.class_repository import ClassRepository
from schemas.studio_class import ClassInput, ClassView


class ClassNotFound(Exception):
    """찾는 클래스가 없음."""


class InvalidClass(Exception):
    """입력값이 규칙에 맞지 않음. errors는 {입력칸 이름: 안내 문구}."""

    def __init__(self, errors: dict[str, str]):
        super().__init__(errors)
        self.errors = errors


class ClassService:
    def __init__(self, repository: ClassRepository):
        self._repository = repository

    def search(self, keyword: str) -> list[ClassView]:
        return [ClassView.model_validate(item) for item in self._repository.find_all(keyword.strip())]

    def get(self, class_id: int) -> ClassView:
        return ClassView.model_validate(self._load(class_id))

    def create(self, form: dict[str, str]) -> int:
        """새 클래스를 저장하고 번호를 돌려준다."""
        return self._repository.add(StudioClass(**self._validate(form))).id

    def update(self, class_id: int, form: dict[str, str]) -> None:
        item = self._load(class_id)
        for name, value in self._validate(form).items():
            setattr(item, name, value)
        self._repository.save()

    def delete(self, class_id: int) -> None:
        self._repository.delete(self._load(class_id))

    def _load(self, class_id: int) -> StudioClass:
        item = self._repository.find(class_id)
        if item is None:
            raise ClassNotFound(class_id)
        return item

    @staticmethod
    def _validate(form: dict[str, str]) -> dict:
        try:
            return ClassInput(**form).model_dump()
        except ValidationError as error:
            raise InvalidClass({str(e["loc"][0]): str(e["ctx"]["error"]) for e in error.errors()}) from error
