"""Parent commands. Persist questions, independent attempts and receipts atomically."""

from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from push_kids.mistakes import queries, sources
from push_kids.mistakes.classification import classify
from push_kids.mistakes.domain import digest, material_key, stem_key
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
from push_kids.platform.errors import ConflictError, NotFoundError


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
