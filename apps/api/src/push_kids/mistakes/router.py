"""HTTP surface for the family-scoped notebook."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from sqlalchemy.orm import Session

from push_kids.children.service import ChildrenService
from push_kids.media.store import LocalMediaStore, WeChatCloudMediaStore
from push_kids.mistakes import intake, queries, service, sources
from push_kids.mistakes.learning_link import learn
from push_kids.mistakes.ownership import question
from push_kids.mistakes.schemas import Decision, Draft, Edit, Learn, ParentEntry, Selection
from push_kids.platform.context import RequestContext, request_context
from push_kids.platform.dependencies import get_db
from push_kids.platform.errors import GoneError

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
