"""Transport only. The application injects capabilities, the ledger and trusted workers."""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from push_kids.learning import education_intake as intake
from push_kids.learning import education_service as learning
from push_kids.learning.education_contracts import (
    ContinueSave,
    DraftChange,
    LearningConfirm,
    LearningStart,
)
from push_kids.material_analysis.contracts import (
    ActorScope,
    Cursor,
    Id,
    Operation,
    Retry,
    Version,
    decode_request,
    encode_success,
)
from push_kids.platform.context import RequestContext, request_context
from push_kids.platform.dependencies import get_db
from push_kids.platform.errors import AppError

_REVISION = Annotated[int, Query(ge=1, le=2147483647)]
_LIMIT = Annotated[int, Query(ge=1, le=50)]
_KEY = Annotated[Operation, Header(alias="Idempotency-Key")]
_DB = Annotated[Session, Depends(get_db)]
_CONTEXT = Annotated[RequestContext, Depends(request_context)]
_PAGE = {"revision", "limit", "cursor"}
_READS = {
    "listBatchReceipts": _PAGE,
    "readOccurrenceSources": {"limit", "cursor"},
    "previewLearning": _PAGE | {"subject_id"},
    "readMembers": _PAGE,
    "readResolutions": _PAGE,
    "readPoints": _PAGE,
    "readAggregate": {"revision"},
    "readDraft": {"revision"},
}
_WRITES: dict[str, type[BaseModel]] = {
    "startLearning": LearningStart,
    "finalizeLearning": Version,
    "retryPending": Retry,
    "editAggregate": DraftChange,
    "confirmLearning": LearningConfirm,
    "continueSaving": ContinueSave,
}


class InvalidInput(AppError):
    status_code = 422
    code = "invalid_input"


class NeedsSplit(AppError):
    status_code = 413
    code = "needs_split"


def _response(value: BaseModel, status: int = 200) -> Response:
    try:
        raw = encode_success(value)
    except ValueError:
        raise NeedsSplit("请缩小范围") from None
    return Response(
        raw,
        status_code=status,
        media_type="application/json",
        headers={"Cache-Control": "no-store"},
    )


def _actor(child_id: Id, context: _CONTEXT) -> ActorScope:
    return ActorScope(
        family_id=context.family_id, child_id=child_id, actor_id=context.member_id or "local"
    )


_ACTOR = Annotated[ActorScope, Depends(_actor)]


def build_router(
    *,
    enabled: Callable[[Request], bool],
    registry: learning.Operations,
    enabled03: Callable[[Request], bool] | None = None,
    snapshots: intake.Snapshots | None = None,
    enqueue: intake.Enqueue | None = None,
    retry_mistake: intake.RetryMistake | None = None,
    auto_enabled: Callable[[Request], bool] | None = None,
) -> APIRouter:
    async def guard(request: Request):
        name = request.scope["route"].operation_id
        caps = {s.strip() for s in request.headers.get("X-Client-Capabilities", "").split(",")}
        if "education-2" not in caps or not enabled(request):
            raise intake.Unavailable("学习服务暂未开放")
        v3 = bool("education-2.1" in caps and enabled03 and enabled03(request))
        if name == "listBatchReceipts" and not v3:
            raise intake.Unavailable("批次收据暂未开放")
        params = request.query_params
        if set(params) - _READS.get(name, set()) or len(params.multi_items()) != len(params):
            raise InvalidInput("查询参数无效")
        if name in _WRITES:
            if len(request.headers.getlist("Idempotency-Key")) != 1:
                raise InvalidInput("请提供唯一操作键")
            raw = bytearray()
            async for part in request.stream():
                if len(raw) + len(part) > 65536:
                    raise NeedsSplit("请分批提交")
                raw.extend(part)
            try:
                request.state.learning_command = decode_request(_WRITES[name], bytes(raw))
            except (ValueError, RecursionError):
                raise InvalidInput("请核对学习请求") from None
            request.state.can_auto = bool(v3 and auto_enabled and auto_enabled(request))

    router = APIRouter(prefix="/children/{child_id}/education", dependencies=[Depends(guard)])
    batches = "/batches/{batch_id}"
    detail = batches + "/aggregates/{aggregate_id}"

    def ingest(
        request: Request,
        db: Session,
        context: RequestContext,
        actor: ActorScope,
        key: str,
        batch_id: str | None = None,
    ):
        result = intake.submit(
            db,
            context,
            actor,
            registry,
            key,
            request.state.learning_command,
            batch_id=batch_id,
            enqueue=enqueue,
            snapshots=snapshots,
            retry_mistake=retry_mistake,
            allow_auto=request.state.can_auto,
        )
        return _response(result, 202)

    @router.post("/learning-batches", operation_id="startLearning", status_code=202)
    def start(request: Request, db: _DB, actor: _ACTOR, context: _CONTEXT, key: _KEY):
        return ingest(request, db, context, actor, key)

    @router.post(batches + "/finalize", operation_id="finalizeLearning", status_code=202)
    @router.post(batches + "/retry", operation_id="retryPending", status_code=202)
    def finalize(
        request: Request, db: _DB, actor: _ACTOR, context: _CONTEXT, batch_id: Id, key: _KEY
    ):
        return ingest(request, db, context, actor, key, batch_id)

    @router.get("/occurrences/{occurrence_id}/sources", operation_id="readOccurrenceSources")
    def occurrence(
        db: _DB, actor: _ACTOR, occurrence_id: Id, limit: _LIMIT = 20, cursor: Cursor | None = None
    ):
        return _response(
            learning.occurrence_sources(db, actor, occurrence_id, limit=limit, cursor=cursor)
        )

    @router.get("/receipts/{operation_id}", operation_id="readReceipt")
    def receipt(db: _DB, actor: _ACTOR, operation_id: Operation):
        return _response(learning.read_receipt(db, registry, actor, operation_id))

    @router.get(batches + "/receipts", operation_id="listBatchReceipts")
    def roots(
        db: _DB,
        actor: _ACTOR,
        batch_id: Id,
        revision: _REVISION,
        limit: _LIMIT = 20,
        cursor: Cursor | None = None,
    ):
        return _response(
            learning.receipt_page(
                db, registry, actor, batch_id, revision, limit=limit, cursor=cursor
            )
        )

    @router.get(batches + "/aggregates", operation_id="previewLearning")
    def preview(
        db: _DB,
        actor: _ACTOR,
        batch_id: Id,
        revision: _REVISION,
        subject_id: Id | None = None,
        limit: _LIMIT = 20,
        cursor: Cursor | None = None,
    ):
        return _response(
            learning.preview(
                db, actor, batch_id, revision, subject_id=subject_id, limit=limit, cursor=cursor
            )
        )

    @router.get(detail, operation_id="readAggregate")
    @router.get(detail + "/draft", operation_id="readDraft")
    def aggregate(
        request: Request,
        db: _DB,
        actor: _ACTOR,
        batch_id: Id,
        aggregate_id: Id,
        revision: _REVISION,
    ):
        section = "draft" if request.scope["route"].operation_id == "readDraft" else "detail"
        return _response(
            learning.aggregate_view(db, actor, batch_id, revision, aggregate_id, section=section)
        )

    @router.get(detail + "/members", operation_id="readMembers")
    @router.get(detail + "/points", operation_id="readPoints")
    @router.get(detail + "/resolutions", operation_id="readResolutions")
    def members(
        request: Request,
        db: _DB,
        actor: _ACTOR,
        batch_id: Id,
        aggregate_id: Id,
        revision: _REVISION,
        limit: _LIMIT = 20,
        cursor: Cursor | None = None,
    ):
        section = {
            "readMembers": "members",
            "readPoints": "points",
            "readResolutions": "resolutions",
        }[request.scope["route"].operation_id]
        return _response(
            learning.aggregate_view(
                db,
                actor,
                batch_id,
                revision,
                aggregate_id,
                section=section,
                limit=limit,
                cursor=cursor,
            )
        )

    @router.put(detail + "/draft", operation_id="editAggregate")
    def edit(request: Request, db: _DB, actor: _ACTOR, batch_id: Id, aggregate_id: Id, key: _KEY):
        return _response(
            learning.save_draft(
                db, registry, actor, batch_id, aggregate_id, key, request.state.learning_command
            )
        )

    @router.post(batches + "/confirm", operation_id="confirmLearning")
    def confirm(request: Request, db: _DB, actor: _ACTOR, batch_id: Id, key: _KEY):
        return _response(
            learning.confirm_learning(
                db, registry, actor, batch_id, key, request.state.learning_command
            )
        )

    @router.post("/receipts/{operation_id}/actions", operation_id="continueSaving")
    def resume(request: Request, db: _DB, actor: _ACTOR, operation_id: Operation, key: _KEY):
        return _response(
            learning.continue_saving(
                db, registry, actor, operation_id, key, request.state.learning_command
            )
        )

    return router
