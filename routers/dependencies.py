"""라우터가 함께 쓰는 것: 템플릿과 의존성 주입."""

from pathlib import Path

from fastapi import Depends
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import get_db
from repositories.class_repository import ClassRepository
from services.class_service import ClassService

templates = Jinja2Templates(directory=Path(__file__).parent.parent / "templates")


def get_class_service(db: Session = Depends(get_db)) -> ClassService:
    """세션 → 저장소 → 서비스를 조립한다. 라우터는 완성된 서비스만 받는다."""
    return ClassService(ClassRepository(db))
