"""Parent commands. Persist questions, independent attempts and receipts atomically."""

from datetime import datetime
from typing import Any, Protocol

from sqlalchemy import CursorResult, delete, select
from sqlalchemy.orm import Session

from push_kids.material_analysis import service as material
from push_kids.material_analysis.contracts import ActorScope
from push_kids.material_analysis.queries import StaleRevision
from push_kids.mistakes import queries, sources
from push_kids.mistakes.classification import classify
from push_kids.mistakes.domain import digest, material_key, stem_key
from push_kids.mistakes.education_contracts import ActionReceipt, AttemptAction, Observation
from push_kids.mistakes.education_models import EducationAttemptDetail as Detail
from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
from push_kids.mistakes.models import MistakeAttempt, MistakeQuestion, MistakeSaveReceipt
from push_kids.mistakes.ownership import (
    bump,
    lock_scope,
    question,
    remember,
    replay,
    request_key,
    write_question,
)
from push_kids.mistakes.schemas import Edit, ParentEntry
from push_kids.persistence.models import Subject, new_id
from push_kids.platform.context import RequestContext
from push_kids.platform.errors import ClientUpgradeRequiredError, ConflictError, NotFoundError
from push_kids.platform.time import utcnow


class Registry(Protocol):
    def lookup(
        self, db: Session, *, family_id: str, child_id: str, actor_id: str, operation_id: str
    ) -> Any: ...
    def claim(
        self,
        db: Session,
        *,
        family_id: str,
        child_id: str,
        actor_id: str,
        operation_id: str,
        command: str,
        resource_id: str,
        method: str,
        path: str,
        payload: dict,
    ) -> Any: ...
    def advance(
        self, db: Session, receipt: Any, *, state: str, response: dict, status: int = 200
    ) -> Any: ...


class Unavailable(ConflictError):
    code = "capability_unavailable"


def require_schema(db: Session) -> None:
    if db.info.get("education_schema_ready") is not True:
        raise Unavailable("新版错题服务暂不可用")


def claim_operation(
    db: Session,
    c: RequestContext,
    child: str,
    key: str,
    registry: Registry,
    command: str,
    resource: str,
    suffix: str,
    payload: dict,
):
    return registry.claim(
        db,
        family_id=c.family_id,
        child_id=child,
        actor_id=c.member_id or "local",
        operation_id=key,
        command=command,
        resource_id=resource,
        method="POST",
        path=f"/api/v1/children/{child}/education/{suffix}",
        payload=payload,
    )


def subject(db: Session, family: str, child: str, sid: str) -> Subject:
    row = db.scalar(
        select(Subject).where(
            Subject.family_id == family,
            Subject.child_id == child,
            Subject.kind == "learning",
            Subject.id == sid,
            Subject.active.is_(True),
        )
    )
    if not row:
        raise NotFoundError("学习科目不存在")
    return row


def store_attempt(
    db: Session,
    owner: Subject,
    *,
    when: datetime,
    stem: str,
    answer: str | None,
    reference: str | None,
    basis: str,
    image_pages: tuple[int, ...] = (),
    input_id: str,
    item_key: str,
    revision: int = 1,
    existing: MistakeQuestion | None = None,
    mark: str | None = None,
    reason: str | None = None,
    diagram: str | None = None,
    note: str | None = None,
) -> tuple[MistakeQuestion, MistakeAttempt]:
    aid = new_id()
    if existing is None:
        q = MistakeQuestion(
            family_id=owner.family_id,
            child_id=owner.child_id,
            subject_id=owner.id,
            subject_name=owner.name,
            question=stem,
            stem_hash=stem_key(stem),
            diagram=diagram,
            note=note,
            occurred_at=when,
            latest_id=aid,
            attempt_count=1,
        )
        db.add(q)
        db.flush()
        classify(db, q, image_pages=image_pages)
    else:
        q = existing
        if (
            q.subject_id != owner.id
            or q.child_id != owner.child_id
            or q.family_id != owner.family_id
        ):
            raise ConflictError("错题和所选科目不一致")
        assert q.revision and q.attempt_count and q.occurred_at
        q.revision += 1
        q.attempt_count += 1
        if when >= q.occurred_at:
            q.occurred_at = when
            q.latest_id = aid
    attempt = MistakeAttempt(
        id=aid,
        question_id=q.id,
        child_id=q.child_id,
        family_id=q.family_id,
        occurred_at=when,
        input_id=input_id,
        input_revision=revision,
        source_item_key=item_key,
        answer=answer,
        reference_answer=reference,
        basis=basis,
        mark=mark,
        reason=reason,
    )
    db.add(attempt)
    db.flush()
    return q, attempt


def manual(
    db: Session, c: RequestContext, child: str, key: str, body: ParentEntry, qid: str | None = None
) -> dict:
    lock_scope(db, c, child)
    family = c.family_id
    owner = subject(db, family, child, body.subject_id)
    existing = question(db, family, qid, lock=True) if qid else None
    data = body.model_dump(mode="json")
    fingerprint = digest([qid, data])
    cmd = request_key(c, "manual", key)
    old = replay(db, family, child, cmd, fingerprint)
    if old:
        return _manual_receipt_detail(db, family, child, old)
    exact = material_key(
        body.subject_id,
        body.occurred_at,
        [qid, body.question, body.answer, body.reference_answer, body.note, body.reason],
        cmd if body.record_another_event else None,
    )
    prior = replay(db, family, child, exact, exact)
    if prior:
        ident = str(prior.question_id)
        sid = str(prior.input_id)
        result = _manual_receipt_detail(db, family, child, prior)
        aid = result["attempt_id"]
    else:
        if existing and body.question != existing.question:
            raise ConflictError("原题已变化，请重新核对")
        sid = new_id()
        row, attempt = store_attempt(
            db,
            owner,
            when=body.occurred_at,
            stem=body.question,
            answer=body.answer,
            reference=body.reference_answer,
            basis="parent",
            input_id=sid,
            item_key="manual",
            existing=existing,
            reason=body.reason,
            note=body.note,
        )
        ident = str(row.id)
        aid = str(attempt.id)
        remember(
            db,
            c,
            child,
            exact,
            exact,
            "manual-material",
            sid,
            {"id": ident, "attempt_id": aid},
            qid=ident,
        )
        bump(db, family, child)
    remember(
        db, c, child, cmd, fingerprint, "manual", sid, {"id": ident, "attempt_id": aid}, qid=ident
    )
    db.commit()
    return queries.detail(db, family, ident, aid)


def _manual_receipt_detail(
    db: Session, family: str, child: str, receipt: MistakeSaveReceipt
) -> dict:
    attempts = list(
        db.scalars(
            select(MistakeAttempt.id)
            .where(
                MistakeAttempt.family_id == family,
                MistakeAttempt.child_id == child,
                MistakeAttempt.question_id == receipt.question_id,
                MistakeAttempt.input_id == receipt.input_id,
                MistakeAttempt.source_item_key == "manual",
            )
            .limit(2)
        )
    )
    if len(attempts) != 1:
        raise ConflictError("原作答已失效，请重新核对，不能确认其他作答")
    return queries.detail(db, family, str(receipt.question_id), str(attempts[0]))


def amend(db: Session, c: RequestContext, qid: str, key: str, body: Edit) -> dict:
    q = write_question(db, c, qid)
    _legacy_only(db, q)
    cmd = request_key(c, "edit", key)
    fingerprint = digest([qid, body.model_dump(mode="json", exclude_unset=True)])
    if replay(db, c.family_id, str(q.child_id), cmd, fingerprint):
        return queries.detail(db, c.family_id, qid)
    if q.revision != body.expected_revision:
        raise ConflictError("其他家长已更新，已保留本地修改，请核对最新版本")
    if "note" in body.model_fields_set:
        q.note = body.note
    if body.question and body.question != q.question:
        q.question = body.question
        q.stem_hash = stem_key(body.question)
        classify(db, q, body.evidence)
    elif body.evidence is not None:
        classify(db, q, body.evidence)
    if body.state:
        if q.state == "unclassified":
            raise ConflictError("请先核对知识点")
        q.state = body.state
    changes = {"answer", "reference_answer", "reason"} & body.model_fields_set
    if changes:
        attempt = db.scalars(
            select(MistakeAttempt)
            .where(
                MistakeAttempt.family_id == q.family_id,
                MistakeAttempt.child_id == q.child_id,
                MistakeAttempt.question_id == qid,
                MistakeAttempt.id == q.latest_id,
            )
            .with_for_update()
        ).one()
        for field in changes:
            setattr(attempt, field, getattr(body, field))
    q.revision += 1
    remember(
        db, c, str(q.child_id), cmd, fingerprint, "edit", qid, {"revision": q.revision}, qid=qid
    )
    bump(db, c.family_id, str(q.child_id))
    db.commit()
    return queries.detail(db, c.family_id, qid)


def remove(db: Session, c: RequestContext, qid: str, confirmed: bool) -> str | None:
    if not confirmed:
        raise ValueError("请确认删除该错题")
    try:
        q = write_question(db, c, qid)
    except NotFoundError:
        if db.scalar(
            select(MistakeSaveReceipt.id)
            .where(
                MistakeSaveReceipt.family_id == c.family_id,
                MistakeSaveReceipt.question_id == qid,
                MistakeSaveReceipt.save_mode == "deleted",
            )
            .limit(1)
        ):
            return None
        raise
    child = str(q.child_id)
    _legacy_only(db, q)
    db.execute(
        delete(MistakeSaveReceipt).where(
            MistakeSaveReceipt.family_id == c.family_id,
            MistakeSaveReceipt.child_id == child,
            MistakeSaveReceipt.question_id == qid,
        )
    )
    sid = sources.detach(db, c.family_id, child, qid)
    db.delete(q)
    db.flush()
    if sid:
        sources.retire_cloud(db, c.family_id, child, sid)
    remember(db, c, child, digest(["deleted", qid]), digest(qid), "deleted", qid, {}, qid=qid)
    bump(db, c.family_id, child)
    db.commit()
    return sid


def _legacy_only(db: Session, q: MistakeQuestion) -> None:
    if db.info.get("education_schema_ready") is True and db.scalar(
        select(Detail.id)
        .join(MistakeAttempt, MistakeAttempt.id == Detail.attempt_id)
        .where(
            Detail.family_id == q.family_id,
            Detail.child_id == q.child_id,
            MistakeAttempt.family_id == q.family_id,
            MistakeAttempt.child_id == q.child_id,
            MistakeAttempt.question_id == q.id,
        )
        .limit(1)
    ):
        raise ClientUpgradeRequiredError("请在新版入口按作答处理")


def lock_survivor(
    db: Session, q: MistakeQuestion, attempt: MistakeAttempt
) -> tuple[str, datetime] | None:
    """Both rows are locked. Read current siblings before taking any operation lock."""
    scope = (q.family_id, q.child_id, q.id)
    if (attempt.family_id, attempt.child_id, attempt.question_id) != scope:
        raise ConflictError("作答归属已变化")
    # An earlier binding read may have opened a pre-append REPEATABLE READ snapshot.
    remaining = db.execute(
        select(
            MistakeAttempt.family_id,
            MistakeAttempt.child_id,
            MistakeAttempt.question_id,
            MistakeAttempt.id,
            MistakeAttempt.occurred_at,
        )
        .where(
            MistakeAttempt.family_id == q.family_id,
            MistakeAttempt.child_id == q.child_id,
            MistakeAttempt.question_id == q.id,
            MistakeAttempt.id != attempt.id,
        )
        .order_by(MistakeAttempt.occurred_at.desc(), MistakeAttempt.id.desc())
        .limit(1)
        .with_for_update()
    ).one_or_none()
    if (
        not q.attempt_count
        or q.attempt_count < 1
        or (q.attempt_count == 1) != (remaining is None)
        or (remaining is not None and tuple(remaining)[:3] != scope)
    ):
        raise ConflictError("作答记录不一致，请刷新后核对")
    return (remaining.id, remaining.occurred_at) if remaining else None


def withdraw_attempt(
    db: Session,
    q: MistakeQuestion,
    attempt: MistakeAttempt,
    *,
    survivor: tuple[str, datetime] | None,
) -> None:
    deleted = db.execute(
        delete(MistakeAttempt).where(
            MistakeAttempt.id == attempt.id,
            MistakeAttempt.family_id == q.family_id,
            MistakeAttempt.child_id == q.child_id,
            MistakeAttempt.question_id == q.id,
        )
    )
    if not isinstance(deleted, CursorResult) or deleted.rowcount != 1:
        raise ConflictError("作答已变化，请刷新后核对")
    if survivor is not None:
        assert q.attempt_count and q.revision
        q.attempt_count -= 1
        q.latest_id, q.occurred_at = survivor
        q.revision += 1
    else:
        db.delete(q)


class JobBusy(ConflictError):
    code = "job_busy"


def act_on_attempt(
    db: Session,
    c: RequestContext,
    child: str,
    qid: str,
    aid: str,
    key: str,
    body: AttemptAction,
    registry: Registry,
) -> ActionReceipt:
    require_schema(db)
    lock_scope(db, c, child)
    scope = ActorScope(family_id=c.family_id, child_id=child, actor_id=c.member_id or "local")

    def claim():
        return claim_operation(
            db,
            c,
            child,
            key,
            registry,
            "actOnAttempt",
            aid,
            f"mistakes/{qid}/attempts/{aid}/actions",
            body.model_dump(mode="json"),
        )

    target = db.execute(
        select(
            MistakeAttempt.input_id,
            MistakeAttempt.input_revision,
            MistakeAttempt.question_id,
            MistakeAttempt.id,
            MistakeAttempt.family_id,
            MistakeAttempt.child_id,
        ).where(
            MistakeAttempt.family_id == c.family_id,
            MistakeAttempt.child_id == child,
            MistakeAttempt.question_id == qid,
            MistakeAttempt.id == aid,
        )
    ).one_or_none()
    if not target:
        prior = registry.lookup(db, **scope.model_dump(), operation_id=key)
        if (
            prior
            and prior.command == "actOnAttempt"
            and prior.resource_id == aid
            and prior.response
        ):
            result = ActionReceipt.model_validate(claim().response)
            if result.withdrawn:
                db.commit()
                return result
        raise NotFoundError("原作答不存在")
    if tuple(target)[2:] != (qid, aid, c.family_id, child):
        raise NotFoundError("原作答不存在")
    sid, revision = target.input_id, target.input_revision
    sub, job = material.lock_batch(db, scope, sid, allow_cancelled_replay=True)
    current = material.active_input(db, scope, sid)
    if sub.intake_kind != "mistake":
        raise NotFoundError("原作答不存在")
    q = question(db, c.family_id, qid, lock=True)
    found = db.execute(
        select(Entry, Detail, MistakeAttempt)
        .join(Detail, Detail.entry_id == Entry.id)
        .join(MistakeAttempt, MistakeAttempt.id == Detail.attempt_id)
        .where(
            Entry.family_id == c.family_id,
            Entry.child_id == child,
            Entry.attempt_id == aid,
            Detail.family_id == c.family_id,
            Detail.child_id == child,
            Detail.attempt_id == aid,
            MistakeAttempt.family_id == c.family_id,
            MistakeAttempt.child_id == child,
            MistakeAttempt.question_id == qid,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one_or_none()
    if not found or (q.id, q.child_id, q.family_id) != (qid, child, c.family_id):
        raise NotFoundError("作答详情不存在")
    e, d, a = found
    withdrawn = body.action == "withdraw"
    survivor = lock_survivor(db, q, a) if withdrawn else None
    operation = claim()
    if operation.replayed:
        result = ActionReceipt.model_validate(operation.response)
        db.commit()
        return result
    if job and job.state in ("running", "queued"):
        raise JobBusy("题目正在核对")
    if (
        d.revision != body.expected_revision
        or e.outcome != "saved"
        or (a.id, a.question_id, d.attempt_id, e.attempt_id, d.subject_id, e.subject_id)
        != (aid, qid, aid, aid, q.subject_id, q.subject_id)
    ):
        raise StaleRevision("作答已变化")
    now = utcnow() if body.action == "mark_corrected" else None
    result = ActionReceipt(
        revision=d.revision + 1,
        operation_id=key,
        attempt_id=aid,
        withdrawn=withdrawn,
        corrected_at=now,
    )
    if withdrawn:
        if (current.id, current.revision) == (e.input_id, revision) and current.phase not in (
            "cancelled",
            "stale",
        ):
            e.decision_revision = material.advance_decision(
                db, scope, sid, revision, expected_decision_revision=current.decision_revision
            )
        else:
            obs = Observation.model_validate_json(e.observation)
            if not obs.question_id or (obs.batch_id, obs.revision) != (sid, revision):
                raise StaleRevision("请重新核对作答版本")
            material.historical_evidence(
                db,
                scope,
                sid,
                revision,
                input_id=e.input_id,
                question_id=obs.question_id,
                question_row_id=e.question_row_id,
            )
            e.decision_revision += 1
        e.attempt_id = None
        e.outcome = "excluded"
        e.observation = (
            Observation.model_validate_json(e.observation)
            .model_copy(
                update={
                    "outcome": "excluded",
                    "issue": "parent_decision",
                    "mistake_id": None,
                    "attempt_id": None,
                    "attempt_revision": None,
                    "corrected_at": None,
                    "review_state": None,
                    "scope_deferred": False,
                    "decision_revision": e.decision_revision,
                }
            )
            .model_dump_json()
        )
        db.flush()
        withdraw_attempt(db, q, a, survivor=survivor)
    else:
        d.revision = result.revision
        d.corrected_at = now
    bump(db, c.family_id, child)
    registry.advance(db, operation, state="committed", response=result.model_dump(mode="json"))
    db.commit()
    return result
