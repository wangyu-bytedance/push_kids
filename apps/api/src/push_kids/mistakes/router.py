"""HTTP surface for the family-scoped notebook."""

import json
from collections.abc import Callable
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from push_kids.children.service import ChildrenService
from push_kids.material_analysis.contracts import FieldRole, Id, Instant
from push_kids.material_analysis.queries import NeedsSplit
from push_kids.media.store import LocalMediaStore, WeChatCloudMediaStore
from push_kids.mistakes import intake, queries, service, sources
from push_kids.mistakes.education_contracts import (
    AttemptAction,
    Decide,
    MistakeStart,
    Outcome,
    Recognize,
    ReviewState,
)
from push_kids.mistakes.learning_link import learn
from push_kids.mistakes.ownership import question
from push_kids.mistakes.schemas import Decision, Draft, Edit, Learn, ParentEntry, Selection
from push_kids.platform.context import RequestContext, request_context
from push_kids.platform.dependencies import get_db
from push_kids.platform.errors import AppError, GoneError

router = APIRouter(tags=["mistakes"])
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[RequestContext, Depends(request_context)]
Key = Annotated[
    str,
    Header(alias="Idempotency-Key", min_length=8, max_length=100, pattern=r"^[A-Za-z0-9._:-]+$"),
]
Size = Annotated[int, Query(ge=1, le=50)]
Cursor = Annotated[str | None, Query(max_length=1500)]
Filter = Annotated[str | None, Query(max_length=36)]


@router.get("/children/{child_id}/mistakes")
def page(
    child_id: str,
    c: Actor,
    db: DB,
    subject: Filter = None,
    concept: Filter = None,
    state: Literal["unclassified", "pending", "organized"] | None = None,
    limit: Size = 20,
    cursor: Cursor = None,
    review_state: Literal["recorded", "pending_review"] | None = None,
):
    return queries.list_questions(
        db, c.family_id, child_id, subject, concept, state, limit, cursor, review_state
    )


@router.post("/children/{child_id}/mistakes", status_code=201)
def add(child_id: str, c: Actor, db: DB, key: Key, body: ParentEntry):
    return service.manual(db, c, child_id, key, body)


@router.get("/mistakes/{qid}")
def detail(qid: str, c: Actor, db: DB, attempt: Filter = None):
    return queries.detail(db, c.family_id, qid, attempt, c=c)


@router.patch("/mistakes/{qid}")
def edit(qid: str, c: Actor, db: DB, key: Key, body: Edit):
    return service.amend(db, c, qid, key, body)


@router.delete("/mistakes/{qid}", status_code=204)
def delete_mistake(qid: str, c: Actor, db: DB, request: Request, confirmed: bool = False):
    sid = service.remove(db, c, qid, confirmed)
    if sid:
        sources.clear_local(db, request.app.state.media_store, c.family_id, sid)
    return Response(status_code=204)


@router.get("/mistakes/{qid}/attempts")
def attempts(qid: str, c: Actor, db: DB, limit: Size = 20, cursor: Cursor = None):
    return queries.attempts(db, c.family_id, qid, limit, cursor)


@router.post("/mistakes/{qid}/attempts", status_code=201)
def append(qid: str, c: Actor, db: DB, key: Key, body: ParentEntry):
    owner = question(db, c.family_id, qid)
    return service.manual(db, c, str(owner.child_id), key, body, qid)


@router.post("/mistakes/{qid}/learning-command")
def confirm_learning(qid: str, c: Actor, db: DB, key: Key, body: Learn):
    return learn(db, c, qid, key, body)


@router.post("/children/{child_id}/mistake-inputs", status_code=201)
def create_input(child_id: str, c: Actor, db: DB, key: Key, body: Draft):
    return intake.start(db, c, child_id, key, body)


@router.get("/children/{child_id}/mistake-capabilities")
def capabilities(child_id: str, c: Actor, db: DB, request: Request):
    child = ChildrenService.get_child(db, c.family_id, child_id)
    return {
        "assisted_supported": bool(
            request.app.state.settings.mistake_assisted_enabled
            and child.active
            and c.role in ("manager", "editor")
        )
    }


@router.get("/mistake-inputs/{sid}")
def status(sid: str, c: Actor, db: DB):
    return intake.status(db, c, sid)


@router.post("/mistake-inputs/{sid}/recognize")
def recognize(sid: str, c: Actor, db: DB, key: Key, body: Selection, request: Request):
    result = intake.recognize(
        db, c, sid, key, body, assisted_enabled=request.app.state.settings.mistake_assisted_enabled
    )
    if result["id"] != sid:
        sources.clear_local(db, request.app.state.media_store, c.family_id, sid)
    return result


@router.post("/mistake-inputs/{sid}/decisions")
def decide(sid: str, c: Actor, db: DB, key: Key, body: Decision):
    return intake.decide(db, c, sid, key, body)


@router.post("/mistake-inputs/{sid}/cancel")
def cancel(sid: str, c: Actor, db: DB, request: Request):
    result = intake.cancel(db, c, sid)
    sources.clear_local(db, request.app.state.media_store, c.family_id, sid)
    return result


@router.get("/mistake-sources/{source_id}/preview")
def preview(source_id: str, child_id: str, c: Actor, db: DB, request: Request, response: Response):
    item = sources.media(db, c.family_id, child_id, source_id)
    request.app.state.media_preview_limiter.check(c.member_id or c.family_id)
    store = request.app.state.media_store
    response.headers["Cache-Control"] = "no-store"
    if isinstance(store, WeChatCloudMediaStore):
        return {"url": store.preview_url(item.path), "expires_in": 60}
    with store.materialize(item.path) as path:
        if not path.is_file():
            raise GoneError("题图已失效")
    return {"download_path": f"/mistake-sources/{source_id}/content?child_id={child_id}"}


@router.get("/mistake-sources/{source_id}/content")
def content(source_id: str, child_id: str, c: Actor, db: DB, request: Request):
    item = sources.media(db, c.family_id, child_id, source_id)
    store = request.app.state.media_store
    if not isinstance(store, LocalMediaStore):
        raise GoneError("请重新获取题图预览")
    with store.materialize(item.path) as path:
        if not path.is_file() or path.stat().st_size > store.max_bytes:
            raise GoneError("题图已失效")
        return Response(
            path.read_bytes(),
            media_type=item.content_type,
            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
        )


@router.get("/children/{child_id}/mistake-concepts")
def concepts(child_id: str, c: Actor, db: DB, after: Filter = None):
    return queries.concepts(db, c.family_id, child_id, after)


Revision = Annotated[int, Query(ge=1, le=2147483647)]


class InvalidRequest(AppError):
    code = "invalid_input"
    status_code = 422


def _unique(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InvalidRequest("请求字段重复")
    return result


def _envelope(value: BaseModel) -> dict:
    body = {"schema_version": "edu.2", "data": value.model_dump(mode="json")}
    if len(json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()) > 65536:
        raise NeedsSplit("请缩小查询范围")
    return body


def build_router(
    *,
    enabled: Callable[[Request], bool],
    registry: service.Registry,
    snapshots: intake.Snapshots | None = None,
    assisted_enabled: bool = False,
) -> APIRouter:
    """Mount only under the coordinator's negotiated prefix and database readiness gate."""
    result = "/batches/{batch_id}/mistake-results"
    attempts_path = "/mistakes/{mistake_id}/attempts"
    exact = attempts_path + "/{attempt_id}"
    page_args = {"limit", "cursor"}
    permitted = {
        "mistakeReceipt": page_args | {"revision", "decision_revision", "outcome", "subject_id"},
        "readObservation": {"revision"},
        "listMistakes": page_args
        | {"subject_id", "concept_id", "unmatched", "review_state", "from", "to", "group_by"},
        "listAttempts": page_args,
        "readAttemptLinks": page_args,
        "readAttemptSources": page_args,
    }

    async def guard(request: Request, db: DB):
        if not enabled(request):
            raise service.Unavailable("新版错题服务尚未启用")
        service.require_schema(db)
        op = request.scope["route"].operation_id
        params = request.query_params
        if (
            set(params) - permitted.get(op, set())
            or len(params.multi_items()) != len(params)
            or any(not v.strip() for v in params.values())
        ):
            raise InvalidRequest("查询参数无效")
        if request.method == "POST":
            if len(request.headers.getlist("Idempotency-Key")) != 1:
                raise InvalidRequest("请提供唯一的操作标识")
            body = await request.body()
            if len(body) > 65536:
                raise NeedsSplit("请求已超出上限")
            try:
                json.loads(body.decode("utf-8"), object_pairs_hook=_unique)
            except (ValueError, RecursionError):
                raise InvalidRequest("请求正文无效") from None

    api = APIRouter(prefix="/children/{child_id}/education", dependencies=[Depends(guard)])

    @api.post("/mistake-batches", operation_id="startMistake", status_code=201)
    def start(child_id: Id, c: Actor, db: DB, key: Key, body: MistakeStart):
        if snapshots is None:
            raise service.Unavailable("当前无法核验题图")
        return _envelope(intake.start_education(db, c, child_id, key, body, registry))

    @api.post("/batches/{batch_id}/recognize", operation_id="recognizeMistakes", status_code=202)
    def recognize_batch(child_id: Id, batch_id: Id, c: Actor, db: DB, key: Key, body: Recognize):
        return _envelope(
            intake.recognize_education(
                db,
                c,
                child_id,
                batch_id,
                key,
                body,
                registry,
                snapshots=snapshots,
                assisted_enabled=assisted_enabled,
            )
        )

    @api.get(result, operation_id="mistakeReceipt")
    def receipt(
        child_id: Id,
        batch_id: Id,
        c: Actor,
        db: DB,
        revision: Revision,
        decision_revision: Revision,
        limit: Size = 20,
        cursor: Cursor = None,
        subject_id: Id | None = None,
        outcome: Outcome | None = None,
    ):
        return _envelope(
            queries.result_page(
                db,
                c,
                child_id,
                batch_id,
                revision,
                decision_revision,
                limit=limit,
                cursor=cursor,
                subject_id=subject_id,
                outcome=outcome,
            )
        )

    @api.get(result + "/{item_id}", operation_id="readObservation")
    def observation(child_id: Id, batch_id: Id, item_id: Id, c: Actor, db: DB, revision: Revision):
        return _envelope(queries.result_observation(db, c, child_id, batch_id, revision, item_id))

    @api.post(result + "/{item_id}/decisions", operation_id="decideMistake")
    def decide_item(
        child_id: Id, batch_id: Id, item_id: Id, c: Actor, db: DB, key: Key, body: Decide
    ):
        return _envelope(
            intake.decide_education(db, c, child_id, batch_id, item_id, key, body, registry)
        )

    @api.get("/mistakes", operation_id="listMistakes")
    def list_cards(
        child_id: Id,
        c: Actor,
        db: DB,
        limit: Size = 20,
        cursor: Cursor = None,
        subject_id: Id | None = None,
        concept_id: Id | None = None,
        unmatched: Literal["true", "false"] | None = None,
        review_state: ReviewState | None = None,
        start: Annotated[Instant | None, Query(alias="from")] = None,
        end: Annotated[Instant | None, Query(alias="to")] = None,
        group_by: Literal["time", "knowledge"] = "time",
    ):
        if (unmatched == "true" and concept_id) or (start and end and start >= end):
            raise InvalidRequest("筛选条件无效")
        return _envelope(
            queries.cards(
                db,
                c,
                child_id,
                limit=limit,
                cursor=cursor,
                subject_id=subject_id,
                concept_id=concept_id,
                unmatched=unmatched == "true",
                review_state=review_state,
                start=start,
                end=end,
                group_by=group_by,
            )
        )

    @api.get(attempts_path, operation_id="listAttempts")
    def attempt_list(
        child_id: Id, mistake_id: Id, c: Actor, db: DB, limit: Size = 20, cursor: Cursor = None
    ):
        return _envelope(queries.attempt_page(db, c, child_id, mistake_id, limit, cursor))

    @api.get(exact, operation_id="readAttempt")
    def read_attempt(child_id: Id, mistake_id: Id, attempt_id: Id, c: Actor, db: DB):
        return _envelope(queries.attempt_observation(db, c, child_id, mistake_id, attempt_id))

    @api.get(exact + "/fields/{role}", operation_id="readAttemptField")
    def field(child_id: Id, mistake_id: Id, attempt_id: Id, role: FieldRole, c: Actor, db: DB):
        return _envelope(queries.attempt_field(db, c, child_id, mistake_id, attempt_id, role))

    @api.get(exact + "/sources", operation_id="readAttemptSources")
    def refs(
        child_id: Id,
        mistake_id: Id,
        attempt_id: Id,
        c: Actor,
        db: DB,
        limit: Size = 20,
        cursor: Cursor = None,
    ):
        return _envelope(
            queries.attempt_sources(db, c, child_id, mistake_id, attempt_id, limit, cursor)
        )

    @api.get(exact + "/links", operation_id="readAttemptLinks")
    def links(
        child_id: Id,
        mistake_id: Id,
        attempt_id: Id,
        c: Actor,
        db: DB,
        limit: Size = 20,
        cursor: Cursor = None,
    ):
        return _envelope(
            queries.attempt_links(db, c, child_id, mistake_id, attempt_id, limit, cursor)
        )

    @api.get(exact + "/eligibility", operation_id="readEligibility")
    def eligibility(child_id: Id, mistake_id: Id, attempt_id: Id, c: Actor, db: DB):
        return _envelope(queries.eligibility(db, c, child_id, mistake_id, attempt_id))

    @api.post(exact + "/actions", operation_id="actOnAttempt")
    def action(
        child_id: Id,
        mistake_id: Id,
        attempt_id: Id,
        c: Actor,
        db: DB,
        key: Key,
        body: AttemptAction,
    ):
        return _envelope(
            service.act_on_attempt(db, c, child_id, mistake_id, attempt_id, key, body, registry)
        )

    return api
