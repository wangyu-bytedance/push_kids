"""EDU-CONTRACTS-02 material routes. The application installs the capability gate."""

from collections.abc import Callable
from typing import Annotated, TypeVar

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from push_kids.material_analysis.cancellation import CancelDomain, StopJob, cancel_pending
from push_kids.material_analysis.contracts import (
    ActorScope,
    CancelPending,
    CloudPreview,
    Cursor,
    FieldRole,
    Id,
    LocalPreview,
    Operation,
    PreviewLink,
    QuestionEdit,
    decode_request,
    encode_success,
)
from push_kids.material_analysis.edits import (
    CancelLearning,
    Invalidate,
    Registry,
    Unavailable,
    edit_question,
)
from push_kids.material_analysis.queries import MaterialReader, NeedsSplit
from push_kids.media.store import LocalMediaStore, WeChatCloudMediaStore
from push_kids.platform.context import RequestContext, request_context, revalidate_write_context
from push_kids.platform.dependencies import get_db
from push_kids.platform.errors import AppError, ClientUpgradeRequiredError, GoneError

DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[RequestContext, Depends(request_context)]
Limit = Annotated[int, Query(ge=1, le=50)]
Revision = Annotated[int, Query(ge=1, le=2147483647)]


class InvalidRequest(AppError):
    code = "invalid_input"
    status_code = 422


Command = TypeVar("Command", QuestionEdit, CancelPending)


async def _body(request: Request, command: type[Command]) -> Command:
    data = bytearray()
    async for chunk in request.stream():
        if len(chunk) + len(data) > 65536:
            raise NeedsSplit("请求超出上限")
        data.extend(chunk)
    try:
        return decode_request(command, bytes(data))
    except ValueError:
        raise InvalidRequest("修改内容无效") from None


async def _edit(request: Request) -> QuestionEdit:
    return await _body(request, QuestionEdit)


def _result(value: BaseModel) -> Response:
    try:
        data = encode_success(value)
    except ValueError:
        raise NeedsSplit("内容超出上限") from None
    return Response(
        content=data, media_type="application/json", headers={"Cache-Control": "no-store"}
    )


def build_router(
    *,
    enabled: Callable[[Request], bool],
    registry: Registry | None = None,
    invalidate: Invalidate | None = None,
    cancel_learning: CancelLearning | None = None,
    cancel_mistake: CancelDomain | None = None,
    stop_job: StopJob | None = None,
    counts: Callable[[Session, ActorScope, str], tuple[int, int]] | None = None,
    enabled03: Callable[[Request], bool] | None = None,
) -> APIRouter:
    def guard(request: Request):
        capabilities = request.headers.get("X-Client-Capabilities", "").split(",")
        if "education-2" not in {c.strip() for c in capabilities} or not enabled(request):
            raise Unavailable("当前版本未开启材料读取")
        name = request.scope["route"].operation_id
        permitted = {
            "readQuestions": {"limit", "cursor", "revision", "subject_id"},
            "readSources": {"limit", "cursor", "revision"},
            "editQuestion": set(),
            "cancelPending": set(),
        }
        params = request.query_params
        if set(params) - permitted.get(name, {"revision"}) or len(params.multi_items()) != len(
            params
        ):
            raise InvalidRequest("材料查询参数无效")

    router = APIRouter(
        prefix="/children/{child_id}/education/batches/{batch_id}",
        dependencies=[Depends(guard)],
    )

    def reader(
        db: DB, actor: Actor, child_id: Id, batch_id: Id, revision: Revision
    ) -> MaterialReader:
        return MaterialReader(db, actor, child_id, batch_id, revision)

    @router.get("/questions", operation_id="readQuestions")
    def questions(
        read: Annotated[MaterialReader, Depends(reader)],
        limit: Limit = 20,
        cursor: Cursor | None = None,
        subject_id: Id | None = None,
    ):
        return _result(read.questions(limit=limit, cursor=cursor, subject_id=subject_id))

    @router.get("/questions/{question_id}", operation_id="readQuestion")
    def detail(read: Annotated[MaterialReader, Depends(reader)], question_id: Id):
        return _result(read.question(question_id))

    @router.get("/questions/{question_id}/fields/{role}", operation_id="readField")
    def field(read: Annotated[MaterialReader, Depends(reader)], question_id: Id, role: FieldRole):
        return _result(read.field(question_id, role))

    @router.get("/questions/{question_id}/sources", operation_id="readSources")
    def sources(
        read: Annotated[MaterialReader, Depends(reader)],
        question_id: Id,
        limit: Limit = 20,
        cursor: Cursor | None = None,
    ):
        return _result(read.sources(question_id, limit=limit, cursor=cursor))

    @router.get(
        "/questions/{question_id}/sources/{source_id}/preview", operation_id="previewSource"
    )
    def preview(
        read: Annotated[MaterialReader, Depends(reader)],
        question_id: Id,
        source_id: Id,
        actor: Actor,
        request: Request,
    ):
        media = read.preview_media(question_id, source_id)
        request.app.state.media_preview_limiter.check(actor.member_id or actor.family_id)
        store = request.app.state.media_store
        location: CloudPreview | LocalPreview
        if isinstance(store, WeChatCloudMediaStore):
            location = CloudPreview(url=store.preview_url(str(media.path)))
        elif isinstance(store, LocalMediaStore) and read.kind == "learning":
            with store.materialize(str(media.path)) as path:
                if not path.is_file():
                    raise GoneError("原图已不可用")
            location = LocalPreview(
                download_path=(
                    f"/submissions/{read.batch}/media/{media.id}/content?child_id={read.child}"
                )
            )
        else:
            raise Unavailable("当前环境无法预览这张图片")
        return _result(PreviewLink(location=location, expires_in=60))

    @router.patch("/questions/{question_id}", operation_id="editQuestion")
    def patch(
        db: DB,
        actor: Actor,
        child_id: Id,
        batch_id: Id,
        question_id: Id,
        key: Annotated[Operation, Header(alias="Idempotency-Key")],
        body: Annotated[QuestionEdit, Depends(_edit)],
    ):
        if registry is None or invalidate is None:
            raise Unavailable("当前版本无法修改题目")
        return _result(
            edit_question(
                db,
                actor,
                child_id,
                batch_id,
                question_id,
                key,
                body,
                registry=registry,
                invalidate=invalidate,
                cancel_learning=cancel_learning,
            )
        )

    async def cancel_body(request: Request) -> CancelPending:
        capabilities = {
            c.strip() for c in request.headers.get("X-Client-Capabilities", "").split(",")
        }
        if "education-2.1" not in capabilities:
            raise ClientUpgradeRequiredError("请更新后重新核对取消范围")
        if not enabled03 or not enabled03(request):
            raise Unavailable("暂不能取消未决项")
        return await _body(request, CancelPending)

    @router.post("/cancel", operation_id="cancelPending")
    def cancel(
        db: DB,
        actor: Actor,
        child_id: Id,
        batch_id: Id,
        key: Annotated[Operation, Header(alias="Idempotency-Key")],
        body: Annotated[CancelPending, Depends(cancel_body)],
    ):
        if registry is None or stop_job is None:
            raise Unavailable("暂不能取消未决项")
        revalidate_write_context(db, actor)
        scope = ActorScope(
            family_id=actor.family_id, child_id=child_id, actor_id=actor.member_id or "local"
        )
        return _result(
            cancel_pending(
                db,
                scope,
                batch_id,
                body,
                key,
                registry=registry,
                cancel_learning=cancel_learning,
                cancel_mistake=cancel_mistake,
                stop_job=stop_job,
                counts=(lambda db, i: counts(db, scope, i)) if counts else None,
            )
        )

    return router
