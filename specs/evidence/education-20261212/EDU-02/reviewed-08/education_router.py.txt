"""Read-only adapters for edu.2 content and ordered lists."""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from push_kids.knowledge import ordered_collections
from push_kids.knowledge.content_contracts import Cursor, Id
from push_kids.platform.context import RequestContext, request_context
from push_kids.platform.dependencies import get_db
from push_kids.platform.errors import AppError, ConflictError

_DB = Annotated[Session, Depends(get_db)]
_Context = Annotated[RequestContext, Depends(request_context)]
_Limit = Annotated[int, Query(ge=1, le=50)]
_QUERY = {
    "readContent": {"part"},
    "readOrderedLists": {"subject_id", "limit", "cursor"},
    "readOrderedEntries": {"limit", "cursor"},
}


class _Disabled(ConflictError):
    code = "capability_unavailable"


class _Invalid(AppError):
    status_code = 422
    code = "invalid_input"


class _InvalidCursor(_Invalid):
    code = "invalid_cursor"


class _TooLarge(AppError):
    status_code = 413
    code = "needs_split"


class _Stale(ConflictError):
    code = "stale_revision"


def _response(read: Callable[[], BaseModel]) -> Response:
    try:
        view = read()
    except ordered_collections.InvalidCursor:
        raise _InvalidCursor("分页已失效，请刷新") from None
    except (ConflictError, ValueError) as exc:
        if str(exc) == "needs_split":
            raise _TooLarge("请缩小读取范围") from None
        raise _Stale("内容已变化，请刷新") from None
    data = b'{"schema_version":"edu.2","data":' + view.model_dump_json().encode() + b"}"
    if len(data) > 65536:
        raise _TooLarge("请缩小读取范围")
    return Response(data, media_type="application/json", headers={"Cache-Control": "no-store"})


def build_router(*, enabled: Callable[[Request], bool]) -> APIRouter:
    def guard(request: Request):
        caps = request.headers.getlist("X-Client-Capabilities")
        if (
            len(caps) != 1
            or len(caps[0]) > 512
            or "education-2" not in {v.strip(" ") for v in caps[0].split(",")}
            or not enabled(request)
        ):
            raise _Disabled("当前未开放知识内容读取")
        params = request.query_params
        allowed = _QUERY[request.scope["route"].operation_id]
        if len(params) != len(params.multi_items()) or set(params) - allowed:
            raise _Invalid("请核对查询参数")
        for field in ("part", "limit"):
            if field in params and not (params[field].isascii() and params[field].isdecimal()):
                raise _Invalid("请使用整数查询")

    router = APIRouter(prefix="/children/{child_id}/education", dependencies=[Depends(guard)])

    @router.get("/content/{content_id}", operation_id="readContent")
    def content(
        db: _DB,
        actor: _Context,
        child_id: Id,
        content_id: Id,
        part: Annotated[int, Query(ge=1, le=80)] = 1,
    ):
        return _response(
            lambda: ordered_collections.read_content_part(
                db, actor.family_id, child_id, content_id, part=part
            )
        )

    @router.get("/lists", operation_id="readOrderedLists")
    def summaries(
        db: _DB,
        actor: _Context,
        child_id: Id,
        subject_id: Id | None = None,
        limit: _Limit = 20,
        cursor: Cursor | None = None,
    ):
        return _response(
            lambda: ordered_collections.list_summaries(
                db,
                actor.family_id,
                child_id,
                visibility=actor.role,
                subject_id=subject_id,
                limit=limit,
                cursor=cursor,
            )
        )

    @router.get("/lists/{list_id}/entries", operation_id="readOrderedEntries")
    def entries(
        db: _DB,
        actor: _Context,
        child_id: Id,
        list_id: Id,
        limit: _Limit = 20,
        cursor: Cursor | None = None,
    ):
        return _response(
            lambda: ordered_collections.list_entries(
                db,
                actor.family_id,
                child_id,
                list_id,
                visibility=actor.role,
                limit=limit,
                cursor=cursor,
            )
        )

    return router
