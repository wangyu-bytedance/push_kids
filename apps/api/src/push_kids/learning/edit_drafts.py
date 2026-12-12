"""One parent-edit overlay per live submission. Commands hold the normal confirmation locks."""

from __future__ import annotations

import json

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from push_kids.learning import intake
from push_kids.learning.curriculum import stored_curriculum
from push_kids.learning.draft_contracts import (
    DraftView,
    LegacyEdits,
    PendingEdits,
    SaveDraft,
)
from push_kids.learning.intake_models import (
    EditedDraft,
    LearningIntakeRequest,
    LearningIntent,
    ResolutionSlot,
)
from push_kids.persistence.models import LearningSubmission, Subject
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import utcnow

COMMAND = "keep-edits"
CHANGED = "草稿已更新，请核对最新内容后再操作"


def source(sub: LearningSubmission, revision: int | None, resolution_id: str | None) -> str:
    return intake.digest(
        [sub.family_id, sub.child_id, sub.id, sub.proposal_json, revision, resolution_id]
    )


def _version(sub: LearningSubmission, intent: LearningIntent | None) -> str:
    return source(
        sub,
        int(intent.input_revision or 0) if intent else None,
        str(intent.resolution_id) if intent else None,
    )


def _get(db: Session, sub: LearningSubmission, *, lock: bool) -> EditedDraft | None:
    query = select(EditedDraft).where(
        EditedDraft.family_id == sub.family_id,
        EditedDraft.child_id == sub.child_id,
        EditedDraft.submission_id == sub.id,
    )
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return db.scalar(query)


def _validate_legacy(sub: LearningSubmission, content: LegacyEdits) -> None:
    original = json.loads(str(sub.proposal_json))
    indexes = [p.original_index for p in content.points if p.original_index is not None]
    for values, key in [(indexes, "knowledge_points"), (content.todo_indexes, "todo_matches")]:
        if len(set(values)) != len(values) or any(v >= len(original.get(key, [])) for v in values):
            raise ConflictError("原始条目已变化，请重新核对")
    notes = {n.id for n in stored_curriculum(original)}
    changes = {n.id for n in content.curriculum_changes}
    if not changes.issubset(notes) or len(changes) != len(content.curriculum_changes):
        raise ConflictError("课程说明已变化，请重新核对")


def _validate_pending(
    db: Session, sub: LearningSubmission, intent: LearningIntent, content: PendingEdits
) -> None:
    keys = {e.slot_id for e in content.edits}
    if len(keys) != len(content.edits) or (
        content.active_slot_id and content.active_slot_id not in keys
    ):
        raise ConflictError("请核对本批待处理项")
    slots = {
        str(s.id): s
        for s in db.scalars(
            select(ResolutionSlot)
            .where(
                ResolutionSlot.family_id == sub.family_id,
                ResolutionSlot.submission_id == sub.id,
                ResolutionSlot.input_revision == intent.input_revision,
                ResolutionSlot.state == "unresolved",
                ResolutionSlot.id.in_(keys),
            )
            .limit(20)
            .with_for_update()
        )
    }
    subjects = {e.subject_id for e in content.edits if e.subject_id}
    if content.manual_subject_id:
        subjects.add(content.manual_subject_id)
    if subjects:
        unique = set(
            db.scalars(
                select(Subject.id)
                .where(
                    Subject.family_id == sub.family_id,
                    Subject.child_id == sub.child_id,
                    Subject.kind == "learning",
                    Subject.active.is_(True),
                    Subject.id.in_(subjects),
                )
                .limit(21)
            )
        )
        if unique != subjects:
            raise ConflictError("科目已变更，请重新选择")
    for edit in content.edits:
        slot = slots.get(edit.slot_id)
        if slot is None:
            raise ConflictError(CHANGED)
        data = json.loads(str(slot.decision_json))
        if edit.subject_id and slot.subject_id and edit.subject_id != slot.subject_id:
            raise ConflictError("该科目与原待处理项不一致")
        if edit.candidate_id and edit.candidate_id not in data.get("candidate_ids", []):
            raise ConflictError("候选不属于本次匹配")
        suggestion = data.get("textbook", {}).get("suggestion")
        if edit.form and suggestion and edit.form.kind != suggestion["kind"]:
            raise ConflictError("知识类型与本次建议不一致")


def view_or_save(
    db: Session,
    sub: LearningSubmission,
    intent: LearningIntent | None,
    actor: str,
    command: SaveDraft | None = None,
    key: str | None = None,
) -> DraftView:
    if sub.state != "pending_confirmation" or not sub.proposal_json:
        raise ConflictError("当前提交不可编辑")
    if intent and (
        intent.child_id != sub.child_id
        or intent.phase not in {"needs_input", "save_failed"}
        or not intent.expires_at
        or intent.expires_at <= utcnow()
    ):
        raise ConflictError("待处理内容已变更或过期")
    current = _version(sub, intent)
    row = _get(db, sub, lock=command is not None)
    if row and row.source_version != current:
        raise ConflictError(CHANGED)
    revision = int(row.revision or 0) if row else 0

    def view() -> DraftView:
        return DraftView(
            source_version=current,
            draft_revision=revision,
            content=json.loads(str(row.content_json)) if row else None,
        )

    if command is None:
        return view()
    if not key or command.source_version != current:
        raise ConflictError(CHANGED)
    family, sid = str(sub.family_id), str(sub.id)
    request_key = intake.digest([actor, sid, key])
    fingerprint = intake.digest(command.model_dump(mode="json"))
    if intake.replay(db, family, COMMAND, request_key, fingerprint):
        if command.expected_draft_revision + 1 != revision:
            raise ConflictError(CHANGED)
        return view()
    if command.expected_draft_revision != revision:
        raise ConflictError(CHANGED)
    content = command.content
    if isinstance(content, LegacyEdits) and not intent:
        _validate_legacy(sub, content)
    elif isinstance(content, PendingEdits) and intent:
        _validate_pending(db, sub, intent, content)
    else:
        raise ConflictError("请在对应的页面编辑草稿")
    if row is None:
        row = EditedDraft(family_id=family, child_id=sub.child_id, submission_id=sid)
        db.add(row)
    revision += 1
    row.revision = revision
    row.source_version = current
    row.actor_id = actor
    row.content_json = content.model_dump_json()
    intake.remember(db, family, sid, COMMAND, request_key, fingerprint)
    db.flush()
    return view()


def check_revision(
    db: Session, sub: LearningSubmission, intent: LearningIntent | None, revision: int | None
) -> EditedDraft | None:
    """All terminal and partial commands share this compare-and-swap guard."""
    row = _get(db, sub, lock=True)
    if row:
        if revision != row.revision or row.source_version != _version(sub, intent):
            raise ConflictError(CHANGED)
    elif revision:
        raise ConflictError(CHANGED)
    return row


def discard(db: Session, row: EditedDraft | None) -> None:
    if row is not None:
        db.execute(
            delete(LearningIntakeRequest).where(
                LearningIntakeRequest.family_id == row.family_id,
                LearningIntakeRequest.submission_id == row.submission_id,
                LearningIntakeRequest.command == COMMAND,
            )
        )
        db.delete(row)


def after_segment(
    db: Session,
    sub: LearningSubmission,
    intent: LearningIntent,
    row: EditedDraft | None,
    consumed: str | None = None,
    *,
    replaced: bool = False,
) -> None:
    if not row:
        return
    if sub.state != "pending_confirmation":
        discard(db, row)
        return
    # Keep a monotonically increasing version even if the last edited slot was
    # consumed. Otherwise a delayed cancel for revision 1 could erase a different
    # parent's next save after the remaining batch restarted at revision 0.
    row.revision = int(row.revision or 0) + 1
    row.source_version = _version(sub, intent)
    if replaced or row.content_json == "null":
        row.content_json = "null"
        return
    content = PendingEdits.model_validate_json(str(row.content_json))
    ids = {e.slot_id for e in content.edits if e.slot_id != consumed}
    remaining = set(
        db.scalars(
            select(ResolutionSlot.id)
            .where(
                ResolutionSlot.family_id == sub.family_id,
                ResolutionSlot.submission_id == sub.id,
                ResolutionSlot.input_revision == intent.input_revision,
                ResolutionSlot.state == "unresolved",
                ResolutionSlot.id.in_(ids),
            )
            .limit(20)
            .with_for_update()
        )
    )
    content.edits = [e for e in content.edits if e.slot_id in remaining]
    if content.active_slot_id not in remaining:
        content.active_slot_id = None
    keep = (
        content.edits
        or content.manual_text is not None
        or content.manual_subject_id
        or content.manual_hanzi
    )
    row.content_json = content.model_dump_json() if keep else "null"
