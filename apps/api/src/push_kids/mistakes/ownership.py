"""Write guards and request receipts in the caller's transaction."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.children.service import ChildrenService
from push_kids.learning.intake import require_author
from push_kids.mistakes.domain import canonical, digest
from push_kids.mistakes.models import MistakeInventory, MistakeQuestion, MistakeSaveReceipt
from push_kids.persistence.models import Family
from push_kids.platform.context import RequestContext
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import ConflictError, ForbiddenError, NotFoundError


def lock_scope(db: Session, c: RequestContext, child: str) -> None:
    begin_sqlite_write(db)
    if c.role not in ("manager", "editor"):
        raise ForbiddenError("只读成员不能修改错题")
    state = db.scalar(select(Family.status).where(Family.id == c.family_id).with_for_update())
    if state and state != "active":
        raise ConflictError("家庭正在清理")
    locked = ChildrenService.lock_existing_data_scope(db, c.family_id, child)
    if not locked.active:
        raise ConflictError("学习档案已归档")
    require_author(db, c.family_id, c.member_id or "local")


def bump(db: Session, family: str, child: str) -> None:
    inv = db.scalar(
        select(MistakeInventory)
        .where(MistakeInventory.family_id == family, MistakeInventory.child_id == child)
        .with_for_update()
    )
    if inv is None:
        db.add(MistakeInventory(family_id=family, child_id=child))
    else:
        assert inv.version is not None
        inv.version += 1
    db.flush()


def question(db: Session, family: str, qid: str, *, lock: bool = False) -> MistakeQuestion:
    query = select(MistakeQuestion).where(
        MistakeQuestion.family_id == family, MistakeQuestion.id == qid
    )
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    row = db.scalar(query)
    if row is None:
        raise NotFoundError("错题不存在")
    return row


def write_question(db: Session, c: RequestContext, qid: str) -> MistakeQuestion:
    begin_sqlite_write(db)
    original = question(db, c.family_id, qid)
    lock_scope(db, c, str(original.child_id))
    return question(db, c.family_id, qid, lock=True)


def request_key(c: RequestContext, action: str, key: str) -> str:
    return digest(["request", c.member_id or "local", action, key])


def replay(
    db: Session, family: str, child: str, token: str, payload: str
) -> MistakeSaveReceipt | None:
    r = db.scalar(
        select(MistakeSaveReceipt)
        .where(
            MistakeSaveReceipt.family_id == family,
            MistakeSaveReceipt.child_id == child,
            MistakeSaveReceipt.commit_key == token,
        )
        .with_for_update()
    )
    if r and r.payload_digest != payload:
        raise ConflictError("同一请求不能更改输入")
    return r


def remember(
    db: Session,
    c: RequestContext,
    child: str,
    token: str,
    payload: str,
    op: str,
    input_id: str,
    result: dict,
    *,
    qid: str | None = None,
    revision: int = 1,
) -> None:
    db.add(
        MistakeSaveReceipt(
            family_id=c.family_id,
            child_id=child,
            input_id=input_id,
            input_revision=revision,
            actor_id=c.member_id or "local",
            commit_key=token,
            payload_digest=payload,
            save_mode=op,
            question_id=qid,
            result_json=canonical(result),
        )
    )
