"""One explicit authorization binds a trusted caller to a single, frozen material batch."""

from __future__ import annotations

import hashlib
import json
import unicodedata
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from push_kids.children.curriculum_preferences import CurriculumPreferences
from push_kids.children.grade_policy import canonical_grade, school_year
from push_kids.children.service import ChildrenService
from push_kids.learning.intake_models import (
    LearningCommitReceipt,
    LearningIntakeRequest,
    LearningIntent,
    ResolutionSlot,
)
from push_kids.learning.schemas import IntakeOptions
from push_kids.persistence.models import (
    Child,
    Family,
    FamilyMember,
    LearningSubmission,
    MediaObject,
    Subject,
    SubmissionMedia,
    SubmissionRequest,
    WeChatActorBinding,
    new_id,
)
from push_kids.platform.context import RequestContext
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import ConflictError, ForbiddenError, NotFoundError
from push_kids.platform.time import local_date, utcnow


class AutomaticIntakeDisabledError(ConflictError):
    """The automatic command was declined before creating a submission or intent."""

    code = "automatic_intake_disabled"


def has_pending(db: Session, family_id: str, excluding_child_id: str) -> bool:
    return (
        db.scalar(
            select(LearningIntent.submission_id)
            .where(
                LearningIntent.family_id == family_id,
                LearningIntent.child_id != excluding_child_id,
                LearningIntent.phase.not_in(("cancelled", "saved")),
            )
            .limit(1)
        )
        is not None
    )


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def require_author(db: Session, family: str, actor: str) -> None:
    if actor == "local":
        return
    permitted = db.scalar(
        select(FamilyMember.id)
        .join(WeChatActorBinding, WeChatActorBinding.id == FamilyMember.actor_binding_id)
        .where(
            FamilyMember.id == actor,
            FamilyMember.family_id == family,
            FamilyMember.status == "active",
            FamilyMember.role.in_(["manager", "editor"]),
            WeChatActorBinding.family_id == family,
            WeChatActorBinding.status == "active",
        )
        .with_for_update()
    )
    if not permitted:
        raise ForbiddenError("保存授权已失效")


def get_intent(db: Session, family: str, sid: str, *, lock: bool = False) -> LearningIntent | None:
    query = select(LearningIntent).where(
        LearningIntent.family_id == family, LearningIntent.submission_id == sid
    )
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return db.scalar(query)


def analysis_context(db: Session, sub: LearningSubmission) -> tuple[dict, bool]:
    """Worker port. Never rebuild a historical or in-flight batch from today's profile."""
    intent = get_intent(db, str(sub.family_id), str(sub.id))
    if (
        not intent
        or intent.child_id != sub.child_id
        or intent.phase != "analyzing"
        or intent.save_mode != "auto"
        or not intent.expires_at
        or intent.expires_at <= utcnow()
    ):
        return {}, False
    require_author(db, str(sub.family_id), str(intent.actor_id))
    snapshot = json.loads(str(intent.context_json))
    if "historical" not in snapshot:
        return {}, False
    return snapshot, True


def _freeze_curriculum(
    db: Session, profile: Child, sub: LearningSubmission, options: IntakeOptions
) -> dict:
    family, child = str(profile.family_id), str(profile.id)
    snapshot = CurriculumPreferences.snapshot(
        db, family, child, local_date(sub.occurred_at)
    ).model_dump(mode="json")
    # Stored preferences retain legacy text; only new batches consume date-derived context.
    snapshot["items"] = snapshot["effective_items"]
    year = school_year(local_date(sub.occurred_at))
    historical = year != school_year(local_date())
    snapshot.update(
        historical=historical,
        grade=canonical_grade(profile.grade)
        if not historical and profile.grade_confirmed_school_year == year
        else None,
        grade_revision=profile.grade_revision,
        school_year=year,
    )
    if historical:
        snapshot.update(items=[], effective_items=[], total_count=0, revision=0, grade_revision=0)
    override = options.curriculum_context
    ids = {item["subject_id"] for item in snapshot["items"]}
    if override and override.get("subject_id"):
        ids.add(override["subject_id"])
    if ids or (override and override.get("subject_name")):
        named = override.get("subject_name") if override else None
        targets = Subject.id.in_(ids) | (Subject.name == named)
        names = dict(
            db.execute(
                select(Subject.id, Subject.name)
                .where(
                    Subject.family_id == family,
                    Subject.child_id == child,
                    Subject.kind == "learning",
                    Subject.active.is_(True),
                    targets,
                )
                .limit(22)
            )
            .tuples()
            .all()
        )
        snapshot["items"] = [
            {**item, "subject_name": names[item["subject_id"]]}
            for item in snapshot["items"]
            if item["subject_id"] in names
        ]
        snapshot["total_count"] = len(snapshot["items"])
        if override:
            sid, name = override.get("subject_id"), override.get("subject_name")
            if (
                (sid and sid not in names)
                or (name and name not in names.values())
                or (sid and name and names[sid] != name)
            ):
                raise NotFoundError("请核对本次教材所属的科目")
            if sid:
                override = {**override, "subject_name": str(names[sid])}
    if override:
        snapshot["override"] = override
    return snapshot


def replay(db: Session, family: str, command: str, key: str, fingerprint: str) -> str | None:
    item = db.scalar(
        select(LearningIntakeRequest)
        .where(
            LearningIntakeRequest.family_id == family,
            LearningIntakeRequest.command == command,
            LearningIntakeRequest.request_key == key,
        )
        .with_for_update()
    )
    if not item:
        return None
    if item.fingerprint != fingerprint:
        raise ConflictError("同一请求标识的输入已改变")
    return str(item.submission_id)


def remember(db: Session, family: str, sid: str, command: str, key: str, fingerprint: str) -> None:
    db.add(
        LearningIntakeRequest(
            family_id=family,
            submission_id=sid,
            command=command,
            request_key=key,
            fingerprint=fingerprint,
        )
    )


def material_key(
    sub: LearningSubmission, context: dict, media: list[str], nonce: str | None
) -> str:
    text = unicodedata.normalize("NFC", str(sub.input_text or "")).strip()
    return digest(
        [
            "learning",
            str(sub.source),
            str(local_date(sub.occurred_at)),
            text,
            sorted(media),
            context["items"],
            context.get("override"),
            context.get("manual_subject"),
            nonce,
        ]
    )


def _match(db: Session, family: str, child: str, key: str) -> LearningSubmission | None:
    return db.scalar(
        select(LearningSubmission)
        .join(LearningIntent, LearningIntent.submission_id == LearningSubmission.id)
        .where(
            LearningSubmission.family_id == family,
            LearningSubmission.child_id == child,
            LearningIntent.family_id == family,
            LearningIntent.child_id == child,
            LearningIntent.material_key == key,
        )
        .with_for_update()
    )


def start(
    db: Session,
    context: RequestContext,
    sub: LearningSubmission,
    options: IntakeOptions,
    key: str | None,
    enabled: bool,
    *,
    media: list[str] | None = None,
    expected: int = 0,
    deferred: bool = False,
    subject_id: str | None = None,
    manual_kind: str | None = None,
) -> LearningSubmission:
    if not key:
        raise ValueError("请提供本次提交的幂等标识")
    family = context.family_id
    child = str(sub.child_id)
    actor = context.member_id or "local"
    begin_sqlite_write(db)
    status = db.scalar(select(Family.status).where(Family.id == family).with_for_update())
    if status and status != "active":
        raise ConflictError("家庭正在清理")
    locked = db.scalar(
        select(Child)
        .where(Child.family_id == family, Child.id == child)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if locked is None:
        raise NotFoundError("没有找到这个孩子")
    if locked.deleting:
        raise ConflictError("孩子资料正在清理")
    payload = digest(
        [
            actor,
            child,
            str(sub.occurred_at),
            sub.input_text,
            sub.source,
            options.model_dump(mode="json"),
            media,
            expected,
            deferred,
            subject_id,
            manual_kind,
        ]
    )
    sid = replay(db, family, "create", key, payload)
    if sid:
        return db.execute(
            select(LearningSubmission).where(
                LearningSubmission.id == sid,
                LearningSubmission.family_id == family,
                LearningSubmission.child_id == child,
            )
        ).scalar_one()
    if options.save_mode == "auto" and not enabled:
        raise AutomaticIntakeDisabledError("当前未启用识别并保存，请使用手动确认")
    if db.scalar(
        select(SubmissionRequest.id).where(
            SubmissionRequest.family_id == family, SubmissionRequest.idempotency_key == key
        )
    ):
        raise ConflictError("此提交标识已用于其他内容")
    ChildrenService.require_active_child(db, family, child)
    if sub.source == "photo" and not 1 <= expected <= 9:
        raise ValueError("请确认本次上传的照片数量")
    if not sub.occurred_at or sub.occurred_at.tzinfo is None:
        raise ValueError("学习时间必须带时区")
    snapshot = _freeze_curriculum(db, locked, sub, options)
    if subject_id:
        snapshot["manual_subject"] = [subject_id, manual_kind]
    nonce = new_id() if options.record_another_event else None
    material = material_key(sub, snapshot, media or [], nonce)
    if not deferred:
        current = _match(db, family, child, material)
        if current is not None:
            remember(db, family, str(current.id), "create", key, payload)
            db.commit()
            return current
    db.add(sub)
    db.flush()
    sid = str(sub.id)
    db.add(
        LearningIntent(
            family_id=family,
            child_id=child,
            submission_id=sid,
            actor_id=actor,
            save_mode=options.save_mode,
            input_revision=1,
            input_digest=payload,
            material_key=digest(["staging", sid]) if deferred else material,
            media_count=expected,
            context_json=canonical(snapshot),
            event_nonce=nonce,
            expires_at=utcnow() + timedelta(days=7),
            phase="uploading" if deferred else "analyzing",
        )
    )
    remember(db, family, sid, "create", key, payload)
    db.flush()
    return sub


def check_uploader(intent: LearningIntent | None, context: RequestContext | None) -> None:
    if intent and (context is None or (context.member_id or "local") != intent.actor_id):
        raise ForbiddenError("仅本次上传的发起人可以补传或提交照片")


def finalize_media(
    db: Session, sub: LearningSubmission, intent: LearningIntent, context: RequestContext | None
) -> LearningSubmission:
    check_uploader(intent, context)
    sid = str(sub.id)
    rows = db.execute(
        select(SubmissionMedia.path, SubmissionMedia.media_object_id, MediaObject.sha256)
        .outerjoin(
            MediaObject,
            (MediaObject.id == SubmissionMedia.media_object_id)
            & (MediaObject.family_id == sub.family_id)
            & (MediaObject.submission_id == sid),
        )
        .where(SubmissionMedia.submission_id == sid)
        .order_by(SubmissionMedia.sort_order, SubmissionMedia.id)
        .limit(10)
    ).all()
    if len(rows) != intent.media_count:
        raise ConflictError("照片尚未全部上传，请继续上传")
    # LocalMediaStore assigns the validated byte digest as the file stem.
    hashes = [
        r.sha256 if r.media_object_id else r.path.rsplit("/", 1)[-1].split(".")[0] for r in rows
    ]
    if any(not h or len(h) != 64 for h in hashes):
        raise ConflictError("原图信息不完整")
    key = material_key(sub, json.loads(str(intent.context_json)), hashes, intent.event_nonce)
    other = _match(db, str(sub.family_id), str(sub.child_id), key)
    if other and other.id != sid:
        sub.state = "cancelled"
        intent.phase = "cancelled"
        req = db.execute(
            select(LearningIntakeRequest).where(
                LearningIntakeRequest.family_id == sub.family_id,
                LearningIntakeRequest.submission_id == sid,
                LearningIntakeRequest.command == "create",
            )
        ).scalar_one()
        req.submission_id = other.id
        db.commit()
        return other
    intent.material_key = key
    intent.input_digest = digest([intent.input_digest, hashes])
    intent.phase = "analyzing"
    return sub


def close_open(db: Session, intent: LearningIntent) -> None:
    db.execute(
        update(ResolutionSlot)
        .where(
            ResolutionSlot.family_id == intent.family_id,
            ResolutionSlot.submission_id == intent.submission_id,
            ResolutionSlot.input_revision == intent.input_revision,
            ResolutionSlot.state.in_(("unresolved", "ready")),
        )
        .values(state="cancelled")
    )
    intent.resolution_id = new_id()


def read_state(db: Session, sub: LearningSubmission) -> dict:
    family, sid = str(sub.family_id), str(sub.id)
    intent = get_intent(db, family, sid)
    if not intent:
        return {}
    receipt_scope = (
        LearningCommitReceipt.family_id == family,
        LearningCommitReceipt.submission_id == sid,
    )
    receipts = db.scalars(
        select(LearningCommitReceipt)
        .where(*receipt_scope)
        .order_by(LearningCommitReceipt.created_at.desc(), LearningCommitReceipt.id.desc())
        .limit(20)
    ).all()
    total, new_count, reused_count = db.execute(
        select(
            func.count(),
            func.coalesce(func.sum(LearningCommitReceipt.new_count), 0),
            func.coalesce(func.sum(LearningCommitReceipt.reused_count), 0),
        ).where(*receipt_scope)
    ).one()
    saved = new_count + reused_count
    scope = (
        ResolutionSlot.family_id == family,
        ResolutionSlot.submission_id == sid,
        ResolutionSlot.input_revision == intent.input_revision,
    )
    counts = {
        state: n
        for state, n in db.execute(
            select(ResolutionSlot.state, func.count()).where(*scope).group_by(ResolutionSlot.state)
        )
    }
    notes = [
        json.loads(str(value))
        for value in db.scalars(
            select(ResolutionSlot.decision_json)
            .where(*scope, ResolutionSlot.state == "note")
            .order_by(ResolutionSlot.ordinal.desc())
            .limit(20)
        )
    ]
    for note in notes:
        note.pop("actor_id", None)
    proposal = json.loads(sub.proposal_json or "{}").get("knowledge_points", [])
    decisions = []
    for slot in db.scalars(
        select(ResolutionSlot)
        .where(*scope, ResolutionSlot.state == "unresolved")
        .order_by(ResolutionSlot.ordinal)
        .limit(20)
    ):
        details = json.loads(str(slot.decision_json))
        index = int(slot.source_index or 0)
        point = proposal[index] if index < len(proposal) else {}
        evidence = (
            details.get("evidence")
            or "；".join(e.get("detail", "") for e in point.get("direct_evidence", []))[:200]
        )
        decisions.append(
            {
                "slot_id": slot.id,
                "source_index": slot.source_index,
                "subject_id": slot.subject_id,
                "name": point.get("name", "待补充的学习内容"),
                "evidence": evidence,
                "candidates": details.get("candidates", []),
                "reason": details["reason"],
                "candidate_ids": details.get("candidate_ids", []),
                **({"textbook": details["textbook"]} if "textbook" in details else {}),
            }
        )
    phase = str(intent.phase)
    if sub.state in ("failed", "cancelled"):
        phase = str(sub.state)
    elif sub.state == "confirmed":
        phase = "saved"
    actions = {
        "uploading": ["upload"],
        "analyzing": ["cancel", "manual"],
        "failed": ["retry", "manual"],
        "save_failed": ["save-retry", "cancel"],
        "needs_input": ["resolve", "cancel"],
        "saved": ["view"],
        "cancelled": [],
    }.get(phase, [])
    if counts.get("ready") and phase == "needs_input":
        actions.append("continue")
    state = "processing" if phase in ("analyzing", "uploading", "resolving", "saving") else phase
    if saved and phase == "needs_input":
        state = "partial"
    return dict(
        save_mode=intent.save_mode,
        input_revision=intent.input_revision,
        resolution_id=intent.resolution_id,
        expected_media_count=intent.media_count,
        cancelled_count=counts.get("cancelled", 0),
        corrections=notes,
        correction_count=counts.get("note", 0),
        new_count=new_count,
        reused_count=reused_count,
        processing_phase=phase,
        save_state=state,
        saved_count=saved,
        unresolved_count=counts.get("unresolved", 0),
        remaining_count=counts.get("ready", 0),
        resolutions=decisions,
        available_actions=actions,
        receipt_count=total,
        commit_receipts=[
            dict(
                commit_id=r.id,
                new_count=r.new_count,
                reused_count=r.reused_count,
                save_mode=r.save_mode,
                **json.loads(str(r.result_json)),
            )
            for r in receipts
        ],
    )
