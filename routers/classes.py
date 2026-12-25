"""클래스 화면: 목록, 상세, 등록, 수정, 삭제.

라우터는 요청에서 값을 꺼내 서비스에 넘기고, 어떤 화면으로 갈지만 정한다.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, Path, Request
from fastapi.responses import RedirectResponse

from routers.dependencies import get_class_service, templates
from services.class_service import ClassService, InvalidClass

router = APIRouter(prefix="/classes")

Service = Annotated[ClassService, Depends(get_class_service)]
ClassId = Annotated[int, Path(ge=1, le=2**63 - 1)]  # SQLite 정수의 최댓값

EMPTY_FORM = {"title": "", "teacher": "", "price": "", "capacity": "", "description": ""}
NOTICES = {"created": "클래스를 등록했습니다.", "updated": "수정한 내용을 저장했습니다.", "deleted": "클래스를 삭제했습니다."}


def read_form(
    title: Annotated[str, Form()] = "",
    teacher: Annotated[str, Form()] = "",
    price: Annotated[str, Form()] = "",
    capacity: Annotated[str, Form()] = "",
    description: Annotated[str, Form()] = "",
) -> dict[str, str]:
    """등록·수정 폼의 값을 받는다.

    모두 문자열로 받는 이유: 숫자 칸에 글자를 넣어도 FastAPI의 422 JSON 대신,
    입력한 값을 그대로 보여 주며 안내하기 위해서다.
    """
    return {"title": title, "teacher": teacher, "price": price, "capacity": capacity, "description": description}


ClassForm = Annotated[dict[str, str], Depends(read_form)]


def go(url: str) -> RedirectResponse:
    """POST 처리 후 다른 화면으로 보낸다(PRG).

    303은 "GET으로 다시 요청하라"는 뜻이라, 새로고침해도 POST가 반복되지 않는다.
    """
    return RedirectResponse(url, status_code=303)


def show_form(request: Request, form: dict, class_id: int | None = None, errors: dict | None = None):
    context = {"form": form, "class_id": class_id, "errors": errors or {}}
    return templates.TemplateResponse(request, "classes/form.html", context, status_code=422 if errors else 200)


@router.get("")
def list_classes(request: Request, service: Service, q: str = "", done: str = ""):
    context = {"classes": service.search(q), "keyword": q.strip(), "notice": NOTICES.get(done)}
    return templates.TemplateResponse(request, "classes/list.html", context)


@router.get("/new")
def new_class(request: Request):
    return show_form(request, EMPTY_FORM)


@router.post("/new")
def create_class(request: Request, service: Service, form: ClassForm):
    try:
        class_id = service.create(form)
    except InvalidClass as error:
        return show_form(request, form, errors=error.errors)
    return go(f"/classes/{class_id}?done=created")


@router.get("/{class_id}")
def show_class(request: Request, service: Service, class_id: ClassId, done: str = ""):
    context = {"item": service.get(class_id), "notice": NOTICES.get(done)}
    return templates.TemplateResponse(request, "classes/detail.html", context)


@router.get("/{class_id}/edit")
def edit_class(request: Request, service: Service, class_id: ClassId):
    return show_form(request, service.get(class_id).model_dump(), class_id)


@router.post("/{class_id}/edit")
def update_class(request: Request, service: Service, class_id: ClassId, form: ClassForm):
    try:
        service.update(class_id, form)
    except InvalidClass as error:
        return show_form(request, form, class_id, error.errors)
    return go(f"/classes/{class_id}?done=updated")


@router.post("/{class_id}/delete")
def delete_class(service: Service, class_id: ClassId):
    service.delete(class_id)
    return go("/classes?done=deleted")
