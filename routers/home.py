"""홈 화면."""

from fastapi import APIRouter, Request

from routers.dependencies import templates

router = APIRouter()


@router.get("/")
def home(request: Request):
    return templates.TemplateResponse(request, "home.html")
