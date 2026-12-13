"""Transport for the closed edu.2 progress capability. No public directory discovery."""

from collections.abc import Callable, Mapping
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from push_kids.curriculum_progress.contracts import (
    BackfillConfirm,
    CurrentSelection,
    ProgressChange,
    Select,
    Select03,
    UndoBackfill,
)
from push_kids.curriculum_progress.service import (
    BackfillSelection,
    InvalidRequest,
    OperationRegistry,
    ProgressService,
)
from push_kids.knowledge.curriculum_directory_contracts import BookSnapshot
from push_kids.material_analysis.contracts import (
    MAX_BODY_BYTES,
    Cursor,
    Id,
    Operation,
    decode_request,
    encode_success,
)
from push_kids.platform.context import RequestContext, request_context
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.dependencies import get_db
from push_kids.platform.errors import AppError, ConflictError
from pydantic import BaseModel
from sqlalchemy.orm import Session


class Unavailable(ConflictError):
    code = "capability_unavailable"


class Capacity(AppError):
    status_code = 413
    code = "needs_split"


_LIMIT = Annotated[int, Query(ge=1, le=50)]
_REVISION = Annotated[int, Query(ge=1, le=2147483647)]
_KEY = Annotated[Operation, Header(alias="Idempotency-Key")]
_READS = {
    "previewProgress": {"subject_id", "limit", "cursor"},
    "readChapters": {"revision", "limit", "cursor"},
    "readBackfillCandidates": {"revision", "limit", "cursor", "chapter_id"},
}
_WRITES: dict[str, type[BaseModel]] = {
    "decideProgress": ProgressChange,
    "selectBackfill": Select,
    "cancelSelection": CurrentSelection,
    "confirmBackfill": BackfillConfirm,
    "correctBackfill": UndoBackfill,
}


def _response(value: BaseModel, status: int = 200) -> Response:
    try:
        data = encode_success(value)
    except ValueError:
        raise Capacity("请缩小范围") from None
    return Response(
        data,
        status_code=status,
        media_type="application/json",
        headers={"Cache-Control": "no-store"},
    )


def build_router(
    *,
    enabled: Callable[[Request], bool],
    registry: OperationRegistry,
    factory: Callable[[Session, RequestContext, str, OperationRegistry], ProgressService]
    | None = None,
    books: Callable[[ProgressService], Mapping[str, tuple[BookSnapshot, str, int]]] | None = None,
    enabled03: Callable[[Request], bool] | None = None,
) -> APIRouter:
    async def guard(request: Request):
        name = request.scope["route"].operation_id
        features = {s.strip() for s in request.headers.get("X-Client-Capabilities", "").split(",")}
        if (
            not factory
            or "education-2" not in features
            or not enabled(request)
            or name == "correctBackfill"
        ):
            raise Unavailable("当前未开放此教材操作")
        query = request.query_params
        if set(query) - _READS.get(name, set()) or len(query) != len(query.multi_items()):
            raise InvalidRequest("查询参数无效")
        if name in _WRITES:
            if len(request.headers.getlist("Idempotency-Key")) != 1:
                raise InvalidRequest("请提供唯一操作键")
            raw = bytearray()
            async for part in request.stream():
                if len(raw) + len(part) > MAX_BODY_BYTES:
                    raise Capacity("请缩小请求范围")
                raw.extend(part)
            try:
                schema = _WRITES[name]
                if (
                    name == "selectBackfill"
                    and "education-2.1" in features
                    and enabled03
                    and enabled03(request)
                ):
                    schema = Select03
                request.state.progress_command = decode_request(schema, bytes(raw))
            except (ValueError, RecursionError):
                raise InvalidRequest("教材操作内容无效") from None

    router = APIRouter(
        prefix="/children/{child_id}/education/progress", dependencies=[Depends(guard)]
    )

    def service(
        request: Request,
        child_id: Id,
        context: Annotated[RequestContext, Depends(request_context)],
        db: Annotated[Session, Depends(get_db)],
    ) -> ProgressService:
        if not factory:
            raise Unavailable("教材进度尚未开放")
        if request.method == "POST":
            begin_sqlite_write(db)
        return factory(db, context, child_id, registry)

    bound = Annotated[ProgressService, Depends(service)]

    @router.get("", operation_id="previewProgress")
    def progress(
        svc: bound, subject_id: Id | None = None, limit: _LIMIT = 20, cursor: Cursor | None = None
    ):
        if not books:
            raise Unavailable("教材进度尚未开放")
        return _response(
            svc.progress(books(svc), subject_id=subject_id, limit=limit, cursor=cursor)
        )

    @router.get("/{progress_id}/chapters", operation_id="readChapters")
    def chapters(
        svc: bound,
        progress_id: Id,
        revision: _REVISION,
        limit: _LIMIT = 20,
        cursor: Cursor | None = None,
    ):
        return _response(svc.chapters(progress_id, revision, limit=limit, cursor=cursor))

    @router.get("/{progress_id}/candidates", operation_id="readBackfillCandidates")
    def candidates(
        svc: bound,
        progress_id: Id,
        revision: _REVISION,
        chapter_id: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
        limit: _LIMIT = 20,
        cursor: Cursor | None = None,
    ):
        return _response(
            svc.candidates(progress_id, revision, chapter_id=chapter_id, limit=limit, cursor=cursor)
        )

    def mutate(request: Request, svc: bound, progress_id: Id, key: _KEY):
        body = request.state.progress_command
        try:
            if isinstance(body, BackfillConfirm):
                return _response(BackfillSelection(svc, progress_id, key, body).confirm())
            if isinstance(body, (Select, Select03)):
                response = _response(svc.select(progress_id, key, body), 201)
            elif isinstance(body, ProgressChange):
                response = _response(svc.decide(progress_id, key, body))
            elif isinstance(body, CurrentSelection):
                response = _response(svc.cancel(progress_id, key, body))
            else:
                raise Unavailable("此教材操作尚未开放")
            svc.db.commit()
            return response
        except Exception:
            svc.db.rollback()
            raise

    for suffix, action in (
        ("decisions", "decideProgress"),
        ("selections", "selectBackfill"),
        ("selections/cancel", "cancelSelection"),
        ("confirm", "confirmBackfill"),
        ("corrections", "correctBackfill"),
    ):
        router.add_api_route(
            "/{progress_id}/" + suffix,
            mutate,
            methods=["POST"],
            operation_id=action,
            status_code=201 if action == "selectBackfill" else 200,
        )
    return router
