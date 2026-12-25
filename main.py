"""손끝 공방 클래스 게시판. 실행: uvicorn main:app --reload"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

import models  # noqa: F401  표를 만들기 전에 모델을 등록한다
from database import Base, engine
from routers import classes, home
from routers.dependencies import templates
from services.class_service import ClassNotFound


@asynccontextmanager
async def lifespan(app: FastAPI):
    """서버가 켜질 때 없는 표만 만든다. 이미 있는 데이터는 그대로다."""
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="손끝 공방", lifespan=lifespan, docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(home.router)
app.include_router(classes.router)


@app.exception_handler(ClassNotFound)
@app.exception_handler(RequestValidationError)  # /classes/abc 처럼 번호가 아닌 주소
def show_missing_class(request: Request, error: Exception):
    return templates.TemplateResponse(
        request, "message.html", {"title": "해당 클래스를 찾을 수 없습니다", "body": "삭제되었거나 주소가 잘못되었습니다."}, status_code=404
    )


@app.exception_handler(HTTPException)
def show_http_error(request: Request, error: HTTPException):
    title = "없는 페이지입니다" if error.status_code == 404 else "처리할 수 없는 요청입니다"
    return templates.TemplateResponse(
        request, "message.html", {"title": title, "body": "주소를 다시 확인해 주세요."}, status_code=error.status_code
    )
