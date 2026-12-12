"""Project managed submissions for the pre-receipt confirmation endpoint."""

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.agent_processing.contracts import AnalysisProposal
from push_kids.learning import intake
from push_kids.learning.intake_models import LearningCommitReceipt, LearningIntent, ResolutionSlot
from push_kids.learning.resolutions import choose
from push_kids.learning.save_results import save_segment
from push_kids.learning.schemas import (
    ConfirmationResult,
    ConfirmedRecord,
    ConfirmSubmission,
    ResolveSelection,
)
from push_kids.persistence.models import (
    AgentJob,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    Subject,
    new_id,
)
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import utcnow


def _stored_result(db: Session, sub: LearningSubmission) -> ConfirmationResult:
    # The plan cap bounds all submissions, including 400 separate manual choices.
    state = intake.read_state(db, sub)
    receipts = db.scalars(
        select(LearningCommitReceipt.result_json)
        .where(
            LearningCommitReceipt.family_id == sub.family_id,
            LearningCommitReceipt.child_id == sub.child_id,
            LearningCommitReceipt.submission_id == sub.id,
        )
        .order_by(LearningCommitReceipt.created_at, LearningCommitReceipt.id)
        .limit(400)
    )
    review_ids: dict[str, str] = {}
    record_ids: list[str] = []
    for raw in receipts:
        saved = json.loads(str(raw))
        record_ids.extend(saved["record_ids"])
        review_ids.update(zip(saved["knowledge_item_ids"], saved["review_item_ids"], strict=True))
    if not record_ids:
        raise ConflictError("仍需核对知识归属，请在新版继续处理")
    # Use the original receipt's review ids even if a review changed since saving.
    rows = db.execute(
        select(LearningRecord.id, Subject.id, Subject.name, KnowledgeOccurrence.knowledge_item_id)
        .select_from(LearningRecord)
        .join(Subject, Subject.id == LearningRecord.subject_id)
        .join(KnowledgeOccurrence, KnowledgeOccurrence.learning_record_id == LearningRecord.id)
        .where(
            LearningRecord.family_id == sub.family_id,
            LearningRecord.child_id == sub.child_id,
            LearningRecord.submission_id == sub.id,
            LearningRecord.id.in_(record_ids),
            Subject.family_id == sub.family_id,
            Subject.child_id == sub.child_id,
            KnowledgeOccurrence.family_id == sub.family_id,
        )
        .order_by(LearningRecord.created_at, LearningRecord.id, KnowledgeOccurrence.id)
        .limit(401)
    )
    records: dict[str, ConfirmedRecord] = {}
    for rid, subject_id, subject_name, kid in rows:
        if rid not in records:
            records[rid] = ConfirmedRecord(
                record_id=rid,
                subject_id=subject_id,
                subject_name=subject_name,
                knowledge_item_ids=[],
                review_item_ids=[],
            )
        if kid not in review_ids:
            raise ConflictError("原保存结果需要核对")
        records[rid].knowledge_item_ids.append(kid)
        records[rid].review_item_ids.append(review_ids[kid])
    if (
        set(records) != set(record_ids)
        or sum(len(r.knowledge_item_ids) for r in records.values()) != state["saved_count"]
    ):
        raise ConflictError("保存收据与学习记录不一致")
    ordered = [records[key] for key in record_ids]
    return ConfirmationResult(
        record_id=ordered[0].record_id,
        subject_id=ordered[0].subject_id,
        records=ordered,
        knowledge_item_ids=[k for r in ordered for k in r.knowledge_item_ids],
        review_item_ids=[k for r in ordered for k in r.review_item_ids],
        **{
            key: state[key]
            for key in (
                "saved_count",
                "save_state",
                "remaining_count",
                "unresolved_count",
                "receipt_count",
                "commit_receipts",
            )
        },
    )


def _eligible(
    db: Session, sub: LearningSubmission, intent: LearningIntent, data: ConfirmSubmission
) -> set[str]:
    """A legacy index is usable only for the same object, subject and frozen plan."""
    original = AnalysisProposal.model_validate_json(str(sub.proposal_json))
    points = data.proposal.knowledge_points
    subjects: dict[int, str | None] = {}
    if data.groups is None:
        subjects = {i: data.subject_id for i in range(len(points))}
    else:
        for group in data.groups:
            for index in group.knowledge_indexes:
                if index in subjects or not 0 <= index < len(points):
                    raise ConflictError("请核对科目分组")
                subjects[index] = group.subject_id
    eligible: set[str] = set()
    slots = db.scalars(
        select(ResolutionSlot)
        .where(
            ResolutionSlot.family_id == sub.family_id,
            ResolutionSlot.submission_id == sub.id,
            ResolutionSlot.input_revision == intent.input_revision,
            ResolutionSlot.state.in_(("ready", "unresolved")),
        )
        .order_by(ResolutionSlot.ordinal)
        .limit(400)
        .with_for_update()
    ).all()
    for row in slots:
        idx = int(row.source_index or 0)
        if (
            idx not in subjects
            or idx >= len(original.knowledge_points)
            or not row.subject_id
            or subjects[idx] != row.subject_id
        ):
            continue
        point, prior = points[idx], original.knowledge_points[idx]
        if (point.name, point.category) != (prior.name, prior.category):
            continue
        if row.state == "unresolved":
            decision = json.loads(str(row.decision_json))
            if decision["reason"] != "legacy_progress" or not point.existing_knowledge_id:
                continue
            choose(
                db,
                sub,
                intent,
                ResolveSelection(
                    expected_input_revision=int(intent.input_revision or 0),
                    resolution_id=str(intent.resolution_id),
                    slot_id=str(row.id),
                    candidate_id=point.existing_knowledge_id,
                ),
            )
        elif (
            point.existing_knowledge_id
            and point.existing_knowledge_id != prior.existing_knowledge_id
        ):
            raise ConflictError("请在新版核对知识归属")
        eligible.add(str(row.id))
        if len(eligible) == 20:
            break
    return eligible


def confirm_remaining(
    db: Session,
    sub: LearningSubmission,
    job: AgentJob | None,
    intent: LearningIntent,
    data: ConfirmSubmission,
    actor: str,
) -> ConfirmationResult:
    family, sid = str(sub.family_id), str(sub.id)
    if sub.child_id != intent.child_id:
        raise ConflictError("当前孩子与保存计划不一致")
    if sub.state == "confirmed":
        return _stored_result(db, sub)
    if (
        sub.state != "pending_confirmation"
        or intent.phase not in {"needs_input", "save_failed"}
        or not intent.expires_at
        or intent.expires_at <= utcnow()
        or (
            job
            and job.state != "succeeded"
            and not (job.state == "cancelled" and intent.save_mode == "manual_confirm")
        )
    ):
        raise ConflictError("请刷新后核对当前保存状态")
    # The old protocol has no revision fields. An identical retry cannot advance
    # a second segment, modify a saved object or imply review feedback.
    key = intake.digest([actor, sid, intent.input_revision, data.model_dump(mode="json")])
    if not intake.replay(db, family, "legacy-confirm", key, key):
        allowed = _eligible(db, sub, intent, data)
        if allowed:
            save_segment(db, sub, intent, actor=actor, automatic=False, allowed_ids=allowed)
            intake.remember(db, family, sid, "legacy-confirm", key, key)
            intent.resolution_id = new_id()
            db.flush()
    return _stored_result(db, sub)
