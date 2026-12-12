"""Transaction participants for explicitly designated mistake material and learning."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.agent_processing.contracts import EvidenceReference, KnowledgeProposal
from push_kids.children.service import ChildrenService
from push_kids.knowledge.catalog_contracts import ResolvedTarget
from push_kids.knowledge.catalog_repository import verify_resolution
from push_kids.knowledge.identity import confirmed_scope
from push_kids.learning.commit import create_learning_record
from push_kids.learning.resolutions import legacy_candidates, scope_for, subject_for
from push_kids.persistence.models import LearningSubmission, MediaObject, SubmissionMedia
from push_kids.platform.errors import ConflictError, NotFoundError
from push_kids.platform.time import utcnow


def create_input(db: Session, family: str, child: str, when: datetime, actor: str) -> str:
    row = LearningSubmission(
        family_id=family,
        child_id=child,
        occurred_at=when,
        intake_actor=actor,
        intake_kind="mistake",
        source="photo",
        state="queued",
    )
    db.add(row)
    db.flush()
    return str(row.id)


def read_input(db: Session, family: str, sid: str, *, lock: bool = False) -> LearningSubmission:
    stmt = select(LearningSubmission).where(
        LearningSubmission.family_id == family,
        LearningSubmission.id == sid,
        LearningSubmission.intake_kind == "mistake",
    )
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    row = db.scalar(stmt)
    if not row:
        raise NotFoundError("错题输入不存在")
    return row


def input_media(db: Session, sub: LearningSubmission) -> list[SubmissionMedia]:
    if sub.intake_kind != "mistake":
        raise NotFoundError("错题输入不存在")
    return list(
        db.scalars(
            select(SubmissionMedia)
            .where(SubmissionMedia.submission_id == sub.id)
            .order_by(SubmissionMedia.sort_order, SubmissionMedia.created_at, SubmissionMedia.id)
            .limit(9)
        )
    )


def set_input_state(
    db: Session, sub: LearningSubmission, state: str, selection: str | None = None
) -> None:
    if sub.intake_kind != "mistake":
        raise ConflictError("输入类型不符")
    sub.input_text = selection
    sub.state = state
    sub.error_code = None
    sub.error_message = None
    db.flush()


def confirm_learning(
    db: Session,
    family: str,
    child: str,
    subject_id: str,
    when: datetime,
    targets: list[ResolvedTarget],
) -> str:
    # Image page numbers and full question text belong only to the notebook.
    summary = "、".join(t.definition.name for t in targets)
    if not targets or len(summary) > 300:
        raise ValueError("请分次确认学习内容")
    sub = LearningSubmission(
        family_id=family,
        child_id=child,
        occurred_at=when,
        source="manual",
        state="confirmed",
        confirmed_at=utcnow(),
    )
    db.add(sub)
    db.flush()
    subject = subject_for(db, sub, subject_id)
    scope = scope_for(sub, subject)
    for original in targets:
        verify_resolution(db, scope, original)
    targets = [confirmed_scope(t, i) for i, t in enumerate(targets)]
    sub.input_text = "\n".join(t.evidence[0].detail for t in targets)
    if any(legacy_candidates(db, scope, t) for t in targets):
        raise ConflictError("请先核对历史知识进度")
    points = [
        KnowledgeProposal(
            name=t.definition.name,
            subject_name=str(subject.name),
            direct_evidence=[EvidenceReference(source="parent_text", detail=t.evidence[0].detail)],
            category={"hanzi": "汉字", "word": "单词", "sentence": "句式", "math": "数学题型"}.get(
                t.definition.kind, "知识点"
            ),
        )
        for t in targets
    ]
    record, _, _ = create_learning_record(
        db,
        family,
        sub,
        subject=subject,
        summary=summary,
        points=points,
        source="manual",
        targets=targets,
        commit_id=str(sub.id),
    )
    db.flush()
    ChildrenService.invalidate_review_inventory(db, family, child)
    return str(record.id)


def media_keys(db: Session, sub: LearningSubmission, media: list[SubmissionMedia]) -> list[str]:
    """Local keys are content-addressed. Cloud keys are digests from verified claims."""
    import re
    from pathlib import Path

    ids = [m.media_object_id for m in media if m.media_object_id]
    hashes = (
        {
            key: value
            for key, value in db.execute(
                select(MediaObject.id, MediaObject.sha256).where(
                    MediaObject.family_id == sub.family_id,
                    MediaObject.submission_id == sub.id,
                    MediaObject.id.in_(ids),
                    MediaObject.state == "claimed",
                )
            ).all()
        }
        if ids
        else {}
    )
    keys = [
        str(hashes.get(m.media_object_id)) if m.media_object_id else Path(str(m.path)).stem
        for m in media
    ]
    if any(not re.fullmatch("[a-f0-9]{64}", k) for k in keys):
        raise ConflictError("题图来源无法核实")
    return keys


def retire_media(db: Session, sub: LearningSubmission, keep: set[str], *, local: bool) -> None:
    """Only called on closed input after physical local cleanup or durable cloud revocation."""
    discarded = [
        m
        for m in input_media(db, sub)
        if str(m.id) not in keep and bool(m.media_object_id) != local
    ]
    if discarded and not local:
        for obj in db.scalars(
            select(MediaObject)
            .where(
                MediaObject.family_id == sub.family_id,
                MediaObject.submission_id == sub.id,
                MediaObject.id.in_([m.media_object_id for m in discarded]),
                MediaObject.state == "claimed",
            )
            .with_for_update()
        ):
            obj.state = "retiring"
            obj.expires_at = utcnow()
    for row in discarded:
        db.delete(row)
