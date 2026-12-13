from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from push_kids.agent_processing.checkpoints import purge_decision_stages, purge_stages
from push_kids.agent_processing.completion_contracts import complete_attempt
from push_kids.agent_processing.contracts import (
    MATERIAL_FINGERPRINT_KEY,
    PHOTO_BINDINGS_KEY,
    AnalysisOutputExhaustedError,
    AnalysisProposal,
    EvidenceReference,
    KnowledgeProposal,
    TodoCandidate,
    review_candidate_key,
    unique_knowledge_points,
)
from push_kids.agent_processing.curriculum_contracts import curriculum_snapshot_json
from push_kids.agent_processing.presentation import project_display_groups
from push_kids.agent_processing.review_material_input import (
    bind_review_materials,
    combine_decomposition_materials,
)
from push_kids.agent_processing.subject_routing import (
    is_merged_subject_label,
    match_subject,
    route_subjects,
)
from push_kids.children.service import ChildrenService, is_custom_subject
from push_kids.knowledge.math_concepts import (
    DECOMPOSITION_NAME,
    is_number_decomposition,
)
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.knowledge.review_materials import enabled as review_materials_enabled
from push_kids.learning import edit_drafts, intake
from push_kids.learning.commit import create_learning_record
from push_kids.learning.compatibility import confirm_remaining
from push_kids.learning.coverage import apply_confirmed_coverage
from push_kids.learning.curriculum import (
    apply_curriculum_changes,
    bind_confirmed_curriculum,
    stored_curriculum,
)
from push_kids.learning.draft_contracts import DiscardDraft, DraftView, SaveDraft
from push_kids.learning.intake_models import LearningCommitReceipt, LearningIntent, ResolutionSlot
from push_kids.learning.resolutions import choose, make_plan, subject_for
from push_kids.learning.save_results import save_segment
from push_kids.learning.schemas import (
    ConfirmationResult,
    ConfirmedRecord,
    ConfirmGroup,
    ConfirmSubmission,
    Correction,
    IntakeOptions,
    ManualLearning,
    ManualReplacement,
    MediaClaimRequest,
    MediaUploadTicket,
    MediaUploadTicketRequest,
    PhotoDraftCreate,
    ResolutionCommand,
    ResolveSelection,
    SubjectGroupView,
    SubmissionCreate,
    SubmissionDetailView,
    SubmissionView,
    UpdatedReview,
)
from push_kids.material_analysis.service import has_education_input
from push_kids.media.store import (
    ALLOWED_IMAGE_TYPES,
    LocalMediaStore,
    MediaStore,
    WeChatCloudMediaStore,
)
from push_kids.persistence.models import (
    AgentJob,
    Child,
    Family,
    JobState,
    KnowledgeItem,
    LearningRecord,
    LearningSubmission,
    MediaObject,
    MediaState,
    ReviewItem,
    Subject,
    SubmissionMedia,
    SubmissionRequest,
    SubmissionState,
)
from push_kids.planning.policies import initial_review_state
from push_kids.planning.service import PlanningService
from push_kids.platform.context import RequestContext
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import (
    ClientUpgradeRequiredError,
    ConflictError,
    ConsentRequiredError,
    ForbiddenError,
    NotFoundError,
)
from push_kids.platform.pagination import decode_cursor, encode_cursor
from push_kids.platform.time import local_date, utcnow


class CorrectionPlanRequired(ConflictError):
    code = "requires_correction_plan"


class LearningService:
    @staticmethod
    def intake_capabilities(db: Session, family: str, child: str, enabled: bool) -> dict:
        ChildrenService.get_child(db, family, child)
        latest = db.scalar(
            select(LearningIntent.submission_id)
            .where(
                LearningIntent.family_id == family,
                LearningIntent.child_id == child,
                LearningIntent.phase != "cancelled",
            )
            .order_by(LearningIntent.created_at.desc(), LearningIntent.submission_id.desc())
            .limit(1)
        )
        return {
            "automatic_intake_enabled": enabled,
            "manual_learning": True,
            "latest_submission_id": latest,
        }

    @classmethod
    def manual_learning(
        cls,
        db: Session,
        context: RequestContext,
        key: str,
        body: ManualLearning | ManualReplacement,
        sid: str | None = None,
    ) -> SubmissionDetailView:
        family = context.family_id
        actor = context.member_id or "local"
        begin_sqlite_write(db)
        payload = intake.digest([actor, sid, body.model_dump(mode="json")])
        draft = None
        if isinstance(body, ManualLearning):
            candidate = LearningSubmission(
                family_id=family,
                child_id=body.child_id,
                occurred_at=body.occurred_at,
                input_text=body.input_text,
                source="manual",
            )
            sub = intake.start(
                db,
                context,
                candidate,
                IntakeOptions(input_revision=1, record_another_event=body.record_another_event),
                key,
                False,
                subject_id=body.subject_id,
                manual_kind=body.kind,
            )
            sid = str(sub.id)
            if sub is not candidate:
                return cls.get_view(db, family, sid)
            intent = intake.get_intent(db, family, sid, lock=True)
            if not intent:
                raise ConflictError("请重新提交本次记录")
        else:
            if not sid:
                raise ValueError("请选择要接管的学习记录")
            initial = cls._submission(db, family, sid)
            _, _, job, sub = cls._lock_confirmation(db, family, sid, initial)
            intent = intake.get_intent(db, family, sid, lock=True)
            if intake.replay(db, family, "manual", key, payload):
                return cls.get_view(db, family, sid)
            draft = edit_drafts.check_revision(db, sub, intent, body.draft_revision)
            if (
                intent is None
                or intent.resolution_id != body.resolution_id
                or intent.input_revision != body.expected_input_revision
                or sub.state not in {"queued", "analyzing", "failed", "pending_confirmation"}
                or intent.phase == "uploading"
                or intake.read_state(db, sub)["saved_count"]
            ):
                raise ConflictError("本批状态已变化，请刷新后核对")
            intake.remember(db, family, sid, "manual", key, payload)
            intake.close_open(db, intent)
            intent.input_revision = body.expected_input_revision + 1
            intent.input_digest = intake.digest([intent.input_digest, payload])
            intent.save_mode = "manual_confirm"
            intent.actor_id = actor
            intent.expires_at = utcnow() + timedelta(days=7)
            if job:
                job.state = "cancelled"
                purge_stages(db, family, submission_id=sid)
        subject = subject_for(db, sub, body.subject_id)
        evidence = EvidenceReference(source="parent_text", detail=body.input_text)
        point = KnowledgeProposal(
            name=body.input_text,
            subject_name=str(subject.name),
            category="汉字" if subject.name == "语文" and body.kind == "hanzi" else "知识点",
            direct_evidence=[evidence],
        )
        proposal = AnalysisProposal(
            summary=body.input_text, subject_name=str(subject.name), knowledge_points=[point]
        )
        sub.state = "pending_confirmation"
        sub.error_code = None
        sub.error_message = None
        sub.proposal_json = proposal.model_dump_json()
        make_plan(db, sub, intent, proposal, parent_evidence=body.input_text)
        save_segment(db, sub, intent, actor=actor, automatic=False)
        edit_drafts.after_segment(db, sub, intent, draft, replaced=True)
        db.commit()
        return cls.get_view(db, family, sid)

    @classmethod
    def correct(
        cls, db: Session, context: RequestContext, sid: str, body: Correction, key: str
    ) -> SubmissionDetailView:
        family = context.family_id
        begin_sqlite_write(db)
        initial = cls._submission(db, family, sid)
        _, _, _, sub = cls._lock_confirmation(db, family, sid, initial)
        intent = intake.get_intent(db, family, sid, lock=True)
        if not intent or not db.scalar(
            select(LearningCommitReceipt.id).where(
                LearningCommitReceipt.family_id == family,
                LearningCommitReceipt.child_id == sub.child_id,
                LearningCommitReceipt.submission_id == sid,
                LearningCommitReceipt.id == body.commit_id,
            )
        ):
            raise NotFoundError("没有找到这条保存收据")
        if body.model_fields_set - {"commit_id", "note"}:
            raise CorrectionPlanRequired("更改日期、科目或知识归属需要单独的更正计划")
        if not body.note:
            raise ValueError("请填写更正说明")
        actor = context.member_id or "local"
        payload = intake.digest([actor, sid, body.model_dump(mode="json")])
        if not intake.replay(db, family, "correction", key, payload):
            intake.require_author(db, family, actor)
            intake.remember(db, family, sid, "correction", key, payload)
            note = {
                "note": body.note,
                "commit_id": body.commit_id,
                "created_at": utcnow().isoformat(),
            }
            db.add(
                ResolutionSlot(
                    family_id=family,
                    submission_id=sid,
                    input_revision=intent.input_revision,
                    slot_key=intake.digest(["note", key, actor]),
                    ordinal=intake.read_state(db, sub)["correction_count"],
                    source_index=0,
                    state="note",
                    commit_id=body.commit_id,
                    decision_json=intake.canonical({**note, "actor_id": actor}),
                )
            )
            db.commit()
        return cls.get_view(db, family, sid)

    @staticmethod
    def deletion_submission_ids(db: Session, family_id: str, child_id: str | None) -> list[str]:
        query = select(LearningSubmission.id).where(LearningSubmission.family_id == family_id)
        if child_id is not None:
            query = query.where(LearningSubmission.child_id == child_id)
        return list(db.scalars(query))

    @classmethod
    def purge_data(cls, db: Session, family_id: str, child_id: str | None) -> None:
        purge_stages(db, family_id, child_id)
        submission_ids = cls.deletion_submission_ids(db, family_id, child_id)
        record_query = select(LearningRecord.id).where(LearningRecord.family_id == family_id)
        if child_id is not None:
            record_query = record_query.where(LearningRecord.child_id == child_id)
        record_ids = list(db.scalars(record_query))
        db.execute(delete(LearningRecord).where(LearningRecord.id.in_(record_ids)))
        db.execute(delete(AgentJob).where(AgentJob.submission_id.in_(submission_ids)))
        db.execute(
            delete(SubmissionRequest).where(SubmissionRequest.submission_id.in_(submission_ids))
        )
        db.execute(delete(LearningSubmission).where(LearningSubmission.id.in_(submission_ids)))

    @staticmethod
    def _request_fingerprint(
        *,
        child_id: str,
        occurred_at: datetime,
        input_text: str | None,
        source: str,
        media_digests: list[str] | None = None,
    ) -> str:
        canonical = json.dumps(
            {
                "child_id": child_id,
                "occurred_at": occurred_at.astimezone(UTC).isoformat(),
                "input_text": input_text or None,
                "source": source,
                "media_digests": media_digests or [],
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        return sha256(canonical.encode()).hexdigest()

    @classmethod
    def _idempotent_submission(
        cls,
        db: Session,
        family_id: str,
        idempotency_key: str | None,
        fingerprint: str,
    ) -> LearningSubmission | None:
        if not idempotency_key:
            return None
        if intake.replay(db, family_id, "create", idempotency_key, fingerprint):
            raise ConflictError("此提交标识已用于其他内容")
        request = db.scalar(
            select(SubmissionRequest).where(
                SubmissionRequest.family_id == family_id,
                SubmissionRequest.idempotency_key == idempotency_key,
            )
        )
        if request is None:
            return None
        if request.request_fingerprint != fingerprint:
            raise ConflictError("此提交标识已用于不同内容，请重新提交")
        if request.submission_id is None:
            raise RuntimeError("idempotency record has no submission id")
        return cls._submission(db, family_id, request.submission_id)

    @staticmethod
    def _add_idempotency_record(
        db: Session,
        family_id: str,
        idempotency_key: str | None,
        fingerprint: str,
        submission_id: str,
    ) -> None:
        if idempotency_key:
            db.add(
                SubmissionRequest(
                    family_id=family_id,
                    idempotency_key=idempotency_key,
                    request_fingerprint=fingerprint,
                    submission_id=submission_id,
                )
            )

    @staticmethod
    def _submission(
        db: Session,
        family_id: str,
        submission_id: str,
        *,
        for_update: bool = False,
        media_context: RequestContext | None = None,
        history_read: bool = False,
    ) -> LearningSubmission:
        query = select(LearningSubmission).where(
            LearningSubmission.id == submission_id, LearningSubmission.family_id == family_id
        )
        if for_update:
            query = query.with_for_update().execution_options(populate_existing=True)
        item = db.scalar(query)
        if item is not None and item.intake_kind != "learning":
            if media_context is None or item.intake_actor != (media_context.member_id or "local"):
                raise NotFoundError("没有找到这条学习记录")
            ChildrenService.require_active_child(db, family_id, str(item.child_id))
        if item is None or (item.family_id, item.id) != (family_id, submission_id):
            raise NotFoundError("没有找到这条学习记录")
        if (
            not history_read
            and media_context is None
            and db.info.get("education_schema_ready") is not False
            and db.scalar(select(has_education_input(submission_id, family_id, str(item.child_id))))
        ):
            raise ClientUpgradeRequiredError("请使用新版学习批次入口")
        return item

    @staticmethod
    def _next_media_sort_order(db: Session, submission_id: str) -> int:
        """Next stable photo position for one submission; callers hold the submission row lock."""
        current = db.scalar(
            select(func.max(SubmissionMedia.sort_order)).where(
                SubmissionMedia.submission_id == submission_id
            )
        )
        return 0 if current is None else int(current) + 1

    @classmethod
    def create_manual(
        cls,
        db: Session,
        family_id: str,
        data: SubmissionCreate,
        idempotency_key: str | None = None,
        *,
        context: RequestContext | None = None,
        enabled: bool = False,
    ) -> LearningSubmission:
        if data.input_revision is not None:
            if data.source != "manual" or not data.input_text.strip():
                raise ValueError("请填写本次学习的文字")
            sub = LearningSubmission(
                family_id=family_id,
                child_id=data.child_id,
                occurred_at=data.occurred_at,
                input_text=data.input_text,
                source=data.source,
            )
            item = intake.start(
                db,
                context or RequestContext(family_id, None, None, None),
                sub,
                data,
                idempotency_key,
                enabled,
            )
            if item is sub:
                db.add(AgentJob(family_id=family_id, submission_id=item.id))
                db.commit()
            return item
        ChildrenService.require_active_child(db, family_id, data.child_id)
        fingerprint = cls._request_fingerprint(
            child_id=data.child_id,
            occurred_at=data.occurred_at,
            input_text=data.input_text,
            source=data.source,
        )
        existing = cls._idempotent_submission(db, family_id, idempotency_key, fingerprint)
        if existing is not None:
            return existing
        submission = LearningSubmission(
            family_id=family_id,
            **data.model_dump(include={"child_id", "occurred_at", "input_text", "source"}),
        )
        db.add(submission)
        db.flush()
        if submission.id is None:
            raise RuntimeError("submission id was not generated")
        db.add(AgentJob(family_id=family_id, submission_id=submission.id))
        cls._add_idempotency_record(db, family_id, idempotency_key, fingerprint, submission.id)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            existing = cls._idempotent_submission(db, family_id, idempotency_key, fingerprint)
            if existing is None:
                raise
            return existing
        return submission

    @classmethod
    def create_photo_draft(
        cls,
        db: Session,
        family_id: str,
        data: PhotoDraftCreate,
        idempotency_key: str | None,
        *,
        context: RequestContext | None = None,
        enabled: bool = False,
    ) -> LearningSubmission:
        if data.input_revision is not None:
            sub = LearningSubmission(
                family_id=family_id,
                child_id=data.child_id,
                occurred_at=data.occurred_at,
                input_text=data.input_text,
                source="photo",
            )
            item = intake.start(
                db,
                context or RequestContext(family_id, None, None, None),
                sub,
                data,
                idempotency_key,
                enabled,
                expected=data.expected_media_count or 0,
                deferred=True,
            )
            if item is sub:
                db.commit()
            return item
        ChildrenService.require_active_child(db, family_id, data.child_id)
        fingerprint = cls._request_fingerprint(
            child_id=data.child_id,
            occurred_at=data.occurred_at,
            input_text=data.input_text,
            source="photo",
        )
        existing = cls._idempotent_submission(db, family_id, idempotency_key, fingerprint)
        if existing is not None:
            return existing
        submission = LearningSubmission(
            family_id=family_id,
            child_id=data.child_id,
            occurred_at=data.occurred_at,
            input_text=data.input_text or None,
            source="photo",
        )
        db.add(submission)
        db.flush()
        if submission.id is None:
            raise RuntimeError("submission id was not generated")
        cls._add_idempotency_record(db, family_id, idempotency_key, fingerprint, submission.id)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            existing = cls._idempotent_submission(db, family_id, idempotency_key, fingerprint)
            if existing is None:
                raise
            return existing
        return submission

    @classmethod
    def issue_media_ticket(
        cls,
        db: Session,
        context: RequestContext,
        data: MediaUploadTicketRequest,
        idempotency_key: str,
        max_bytes: int,
        ttl_seconds: int,
    ) -> MediaUploadTicket:
        if not context.subject_hmac or not context.openid:
            raise ConflictError("云存储上传只能在微信云环境使用")
        submission = cls._submission(
            db, context.family_id, data.submission_id, for_update=True, media_context=context
        )
        intent = intake.get_intent(db, context.family_id, data.submission_id, lock=True)
        intake.check_uploader(intent, context)
        if submission.source != "photo" or submission.state != SubmissionState.queued.value:
            raise ConflictError("当前记录不能继续添加照片")
        if db.scalar(select(AgentJob.id).where(AgentJob.submission_id == submission.id)):
            raise ConflictError("当前记录已经进入分析队列")
        if data.byte_size > max_bytes:
            raise ValueError(f"单张图片需小于 {max_bytes // 1024 // 1024}MB")
        existing = db.scalar(
            select(MediaObject).where(
                MediaObject.family_id == context.family_id,
                MediaObject.idempotency_key == idempotency_key,
            )
        )
        if existing is not None:
            if existing.submission_id != submission.id:
                raise ConflictError("此上传标识已用于其他记录")
            if existing.uploader_subject_hmac != context.subject_hmac:
                raise NotFoundError("没有找到上传凭据")
            if not existing.id or not existing.storage_path or not existing.expires_at:
                raise RuntimeError("上传凭据数据不完整")
            existing_expiry = existing.expires_at
            if existing_expiry.tzinfo is None:
                existing_expiry = existing_expiry.replace(tzinfo=UTC)
            if existing.state != MediaState.claimed.value and existing_expiry <= utcnow():
                existing.state = MediaState.ticketed.value
                existing.storage_ref = None
                existing.content_type = None
                existing.byte_size = None
                existing.sha256 = None
                existing.expires_at = utcnow() + timedelta(seconds=ttl_seconds)
                db.commit()
            return MediaUploadTicket(
                ticket_id=existing.id,
                cloud_path=existing.storage_path,
                expires_at=existing.expires_at,
            )
        claimed_count = (
            db.scalar(
                select(func.count(SubmissionMedia.id)).where(
                    SubmissionMedia.submission_id == submission.id
                )
            )
            or 0
        )
        pending_count = (
            db.scalar(
                select(func.count(MediaObject.id)).where(
                    MediaObject.submission_id == submission.id,
                    MediaObject.state == MediaState.ticketed.value,
                    MediaObject.expires_at > utcnow(),
                )
            )
            or 0
        )
        if claimed_count + pending_count >= ((intent.media_count or 0) if intent else 9):
            raise ValueError("一条学习记录最多 9 张图片")
        ticket_id = str(uuid.uuid4())
        family_hash = hashlib.sha256(context.family_id.encode()).hexdigest()[:16]
        suffix = ALLOWED_IMAGE_TYPES[data.content_type]
        cloud_path = f"staging/{family_hash}/{submission.id}/{ticket_id}{suffix}"
        expires_at = utcnow() + timedelta(seconds=ttl_seconds)
        ticket = MediaObject(
            id=ticket_id,
            family_id=context.family_id,
            submission_id=submission.id,
            storage_path=cloud_path,
            uploader_subject_hmac=context.subject_hmac,
            idempotency_key=idempotency_key,
            expires_at=expires_at,
        )
        db.add(ticket)
        db.commit()
        return MediaUploadTicket(ticket_id=ticket_id, cloud_path=cloud_path, expires_at=expires_at)

    @classmethod
    def claim_media(
        cls,
        db: Session,
        store: WeChatCloudMediaStore,
        context: RequestContext,
        data: MediaClaimRequest,
    ) -> LearningSubmission:
        if not context.subject_hmac or not context.openid:
            raise ConflictError("云存储上传只能在微信云环境使用")
        ticket = db.scalar(
            select(MediaObject).where(
                MediaObject.id == data.ticket_id,
                MediaObject.family_id == context.family_id,
            )
        )
        if ticket is None:
            raise NotFoundError("没有找到上传凭据")
        if not ticket.submission_id or not ticket.storage_path or not ticket.expires_at:
            raise RuntimeError("上传凭据数据不完整")
        if ticket.uploader_subject_hmac != context.subject_hmac:
            raise NotFoundError("没有找到上传凭据")
        if ticket.state == MediaState.claimed.value:
            if ticket.storage_ref != data.file_id:
                raise ConflictError("上传凭据已经用于其他文件")
            return cls._submission(
                db, context.family_id, ticket.submission_id, media_context=context
            )
        initial_expiry = ticket.expires_at
        if initial_expiry.tzinfo is None:
            initial_expiry = initial_expiry.replace(tzinfo=UTC)
        if ticket.state != MediaState.ticketed.value or initial_expiry <= utcnow():
            raise ConflictError("上传凭据已失效，请重新上传")
        claimed = store.claim(data.file_id, ticket.storage_path, context.openid)

        submission = cls._submission(
            db, context.family_id, ticket.submission_id, for_update=True, media_context=context
        )
        intent = intake.get_intent(db, context.family_id, str(submission.id), lock=True)
        intake.check_uploader(intent, context)
        ticket = db.scalar(
            select(MediaObject)
            .where(
                MediaObject.id == data.ticket_id,
                MediaObject.family_id == context.family_id,
            )
            .with_for_update()
        )
        if ticket is None:
            raise NotFoundError("没有找到上传凭据")
        if not ticket.expires_at:
            raise RuntimeError("上传凭据数据不完整")
        if ticket.uploader_subject_hmac != context.subject_hmac:
            raise NotFoundError("没有找到上传凭据")
        if ticket.state == MediaState.claimed.value:
            if ticket.storage_ref != data.file_id:
                raise ConflictError("上传凭据已经用于其他文件")
            return submission
        expires_at = ticket.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if ticket.state != MediaState.ticketed.value or expires_at <= utcnow():
            raise ConflictError("上传凭据已失效，请重新上传")
        if submission.state != SubmissionState.queued.value:
            raise ConflictError("当前记录不能继续添加照片")
        if db.scalar(select(AgentJob.id).where(AgentJob.submission_id == submission.id)):
            raise ConflictError("当前记录已经进入分析队列")
        count = (
            db.scalar(
                select(func.count(SubmissionMedia.id)).where(
                    SubmissionMedia.submission_id == submission.id
                )
            )
            or 0
        )
        if count >= ((intent.media_count or 0) if intent else 9):
            raise ValueError("一条学习记录最多 9 张图片")
        ticket.storage_ref = claimed.storage_ref
        ticket.content_type = claimed.content_type
        ticket.byte_size = claimed.byte_size
        ticket.sha256 = claimed.sha256
        ticket.state = MediaState.claimed.value
        ticket.claimed_at = utcnow()
        if submission.id is None:
            raise RuntimeError("submission id was not generated")
        db.add(
            SubmissionMedia(
                submission_id=submission.id,
                media_object_id=ticket.id,
                path=claimed.storage_ref,
                content_type=claimed.content_type,
                byte_size=claimed.byte_size,
                sort_order=cls._next_media_sort_order(db, submission.id),
            )
        )
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError("该文件已经被使用") from exc
        return submission

    @classmethod
    async def create_upload(
        cls,
        db: Session,
        media_store: LocalMediaStore,
        family_id: str,
        child_id: str,
        occurred_at: datetime,
        input_text: str | None,
        files: list[UploadFile],
        idempotency_key: str | None = None,
        enqueue: bool = True,
        *,
        options: IntakeOptions | None = None,
        context: RequestContext | None = None,
        enabled: bool = False,
        expected: int | None = None,
    ) -> LearningSubmission:
        if options and options.input_revision:
            begin_sqlite_write(db)
        ChildrenService.require_active_child(db, family_id, child_id)
        if not files:
            raise ValueError("请至少上传一张图片")
        if len(files) > 9:
            raise ValueError("一次最多上传 9 张图片")
        media_digests: list[str] = []
        for upload in files:
            content = await upload.read(media_store.max_bytes + 1)
            await upload.seek(0)
            media_digests.append(
                f"{upload.content_type or ''}:{upload.filename or ''}:{sha256(content).hexdigest()}"
            )
        fingerprint = cls._request_fingerprint(
            child_id=child_id,
            occurred_at=occurred_at,
            input_text=input_text,
            source="photo",
            media_digests=media_digests,
        )
        managed = bool(options and options.input_revision)
        if not managed:
            existing = cls._idempotent_submission(db, family_id, idempotency_key, fingerprint)
            if existing is not None:
                return existing
        submission = LearningSubmission(
            family_id=family_id,
            child_id=child_id,
            occurred_at=occurred_at,
            input_text=input_text or None,
            source="photo",
        )
        if managed and options:
            if expected and (expected < len(files) or (enqueue and expected != len(files))):
                raise ConflictError("请完成本批照片上传")
            item = intake.start(
                db,
                context or RequestContext(family_id, None, None, None),
                submission,
                options,
                idempotency_key,
                enabled,
                media=[v.rsplit(":", 1)[-1] for v in media_digests],
                expected=expected or len(files),
                deferred=not enqueue,
            )
            if item is not submission:
                return item
        else:
            db.add(submission)
            db.flush()
        if submission.id is None:
            raise RuntimeError("submission id was not generated")
        stored_paths: list[Path] = []
        try:
            for position, upload in enumerate(files):
                stored = await media_store.save(family_id, submission.id, upload)
                stored_paths.append(Path(stored.path))
                db.add(
                    SubmissionMedia(
                        submission_id=submission.id,
                        path=stored.path,
                        content_type=stored.content_type,
                        byte_size=stored.byte_size,
                        sort_order=position,
                    )
                )
            if enqueue:
                db.add(AgentJob(family_id=family_id, submission_id=submission.id))
            if not managed:
                cls._add_idempotency_record(
                    db, family_id, idempotency_key, fingerprint, submission.id
                )
            db.commit()
        except IntegrityError:
            db.rollback()
            for path in stored_paths:
                path.unlink(missing_ok=True)
            existing = cls._idempotent_submission(db, family_id, idempotency_key, fingerprint)
            if existing is None:
                raise
            return existing
        except Exception:
            db.rollback()
            for path in stored_paths:
                path.unlink(missing_ok=True)
            raise
        return submission

    @classmethod
    async def append_media(
        cls,
        db: Session,
        media_store: LocalMediaStore,
        family_id: str,
        submission_id: str,
        upload: UploadFile,
        *,
        context: RequestContext | None = None,
    ) -> LearningSubmission:
        # Locking the submission row serializes concurrent appends so positions stay unique.
        intent = intake.get_intent(db, family_id, submission_id)
        intake.check_uploader(intent, context)
        submission = cls._submission(
            db, family_id, submission_id, for_update=True, media_context=context
        )
        if submission.state != SubmissionState.queued.value:
            raise ConflictError("当前记录已经开始分析，不能继续添加照片")
        job = db.scalar(select(AgentJob).where(AgentJob.submission_id == submission.id))
        if job is not None:
            raise ConflictError("当前记录已经进入分析队列")
        count = (
            db.scalar(
                select(func.count(SubmissionMedia.id)).where(
                    SubmissionMedia.submission_id == submission.id
                )
            )
            or 0
        )
        if count >= 9:
            raise ValueError("一条学习记录最多 9 张图片")
        if submission.id is None:
            raise RuntimeError("submission id was not generated")
        if intent and count >= (intent.media_count or 0):
            raise ConflictError("本次选择的照片已全部收到")
        stored = await media_store.save(family_id, submission.id, upload)
        try:
            db.add(
                SubmissionMedia(
                    submission_id=submission.id,
                    path=stored.path,
                    content_type=stored.content_type,
                    byte_size=stored.byte_size,
                    sort_order=cls._next_media_sort_order(db, submission.id),
                )
            )
            db.commit()
        except Exception:
            db.rollback()
            Path(stored.path).unlink(missing_ok=True)
            raise
        return submission

    @classmethod
    def finalize_upload(
        cls,
        db: Session,
        family_id: str,
        submission_id: str,
        *,
        context: RequestContext | None = None,
    ) -> LearningSubmission:
        # Finishing an upload that already has media is in-flight work, not new intake, so an
        # archived profile still gets its analysis (`BHV-025`); otherwise the photos the parent
        # already sent would become dead rows.
        begin_sqlite_write(db)
        scope = cls._submission(db, family_id, submission_id)
        _, _, prior, submission = cls._lock_confirmation(db, family_id, submission_id, scope)
        managed = intake.get_intent(db, family_id, submission_id, lock=True)
        intake.check_uploader(managed, context)
        if managed and prior and managed.phase != "cancelled":
            return submission
        if submission.state != SubmissionState.queued.value:
            raise ConflictError("当前记录不能再次提交分析")
        media_count = (
            db.scalar(
                select(func.count(SubmissionMedia.id)).where(
                    SubmissionMedia.submission_id == submission.id
                )
            )
            or 0
        )
        if not media_count:
            raise ValueError("请至少上传一张图片")
        job = db.scalar(select(AgentJob).where(AgentJob.submission_id == submission.id))
        if job is None:
            intent = intake.get_intent(db, family_id, submission_id, lock=True)
            if intent:
                item = intake.finalize_media(db, submission, intent, context)
                if item is not submission:
                    return item
            db.add(AgentJob(family_id=family_id, submission_id=submission.id))
            db.commit()
        return submission

    @classmethod
    def _learning_subjects(cls, db: Session, submission: LearningSubmission) -> list[Subject]:
        return list(
            db.scalars(
                select(Subject)
                .where(
                    Subject.family_id == submission.family_id,
                    Subject.child_id == submission.child_id,
                    Subject.kind == "learning",
                )
                .order_by(Subject.created_at, Subject.id)
            )
        )

    @classmethod
    def _subject_groups(
        cls,
        db: Session,
        submission: LearningSubmission,
        proposal: AnalysisProposal | None,
        subjects: list[Subject] | None = None,
    ) -> tuple[list[SubjectGroupView], bool]:
        """Split the draft across the child's configured subjects without writing anything.

        The parent sees one group per subject and can move any point before confirming, so a batch
        that mixes subjects never turns into a merged subject such as "数学、语文".
        """
        if proposal is None or proposal.subject_kind != "learning":
            return [], False
        subjects = subjects if subjects is not None else cls._learning_subjects(db, submission)
        by_name = {str(subject.name): subject for subject in subjects}
        routing = route_subjects([str(item.name) for item in subjects if item.active], proposal)
        # Write the routed subject back onto each point so the client edits exactly one field.
        for index, name in enumerate(routing.point_subjects):
            if name and index < len(proposal.knowledge_points):
                proposal.knowledge_points[index].subject_name = name
        views = [
            SubjectGroupView(
                subject_id=by_name[group.subject_name].id
                if group.subject_name in by_name
                else None,
                subject_name=group.subject_name,
                listed=group.listed and group.subject_name in by_name,
                knowledge_indexes=group.knowledge_indexes,
                knowledge_names=group.knowledge_names,
            )
            for group in routing.groups
        ]
        return views[:6], routing.needs_review

    @classmethod
    def edit_draft(
        cls,
        db: Session,
        context: RequestContext,
        sid: str,
        command: SaveDraft | None = None,
        key: str | None = None,
    ) -> DraftView:
        if context.role not in {"manager", "editor"}:
            raise ForbiddenError("只读成员不能读取或编辑家长草稿")
        writing = command is not None
        if writing:
            begin_sqlite_write(db)
        family, actor = context.family_id, context.member_id or "local"
        sub = cls._submission(db, family, sid)
        if writing:
            _, _, job, sub = cls._lock_confirmation(db, family, sid, sub)
            intake.require_author(db, family, actor)
            if job and job.state in {"queued", "running"}:
                raise ConflictError("仍在分析材料，请稍后再试")
        elif ChildrenService.get_child(db, family, str(sub.child_id)).deleting:
            raise ConflictError("孩子资料正在清理")
        intent = intake.get_intent(db, family, sid, lock=writing)
        result = edit_drafts.view_or_save(db, sub, intent, actor, command, key)
        if writing:
            db.commit()
        return result

    @classmethod
    def get_view(cls, db: Session, family_id: str, submission_id: str) -> SubmissionDetailView:
        submission = cls._submission(db, family_id, submission_id, history_read=True)
        media_count = (
            db.scalar(
                select(func.count(SubmissionMedia.id)).where(
                    SubmissionMedia.submission_id == submission.id
                )
            )
            or 0
        )
        stored = json.loads(submission.proposal_json) if submission.proposal_json else None
        proposal = AnalysisProposal.model_validate(stored) if stored is not None else None
        subject_groups, subject_review_needed = cls._subject_groups(db, submission, proposal)
        job_count = (
            db.scalar(
                select(func.count(AgentJob.id)).where(AgentJob.submission_id == submission.id)
            )
            or 0
        )
        awaiting_upload = bool(
            submission.source == "photo"
            and submission.state == SubmissionState.queued.value
            and not job_count
        )
        upload_batch_key = (
            db.scalar(
                select(SubmissionRequest.idempotency_key).where(
                    SubmissionRequest.family_id == family_id,
                    SubmissionRequest.submission_id == submission.id,
                )
            )
            if awaiting_upload
            else None
        )
        state = intake.read_state(db, submission)
        return SubmissionDetailView(
            **state,
            edit_draft_source=edit_drafts.source(
                submission, state.get("input_revision"), state.get("resolution_id")
            )
            if submission.state == "pending_confirmation" and submission.proposal_json
            else None,
            id=submission.id,
            child_id=submission.child_id,
            occurred_at=submission.occurred_at,
            input_text=submission.input_text,
            source=submission.source,
            state=submission.state,
            proposal=proposal,
            review_materials_enabled=review_materials_enabled(db),
            curriculum_notes=(
                stored_curriculum(stored)
                if stored is not None
                and submission.state == SubmissionState.pending_confirmation.value
                else []
            ),
            display_groups=(project_display_groups(proposal.knowledge_points) if proposal else []),
            subject_groups=subject_groups,
            subject_review_needed=subject_review_needed,
            error_code=submission.error_code,
            error_message=submission.error_message,
            media_count=media_count,
            awaiting_upload=awaiting_upload,
            upload_batch_key=upload_batch_key,
            can_finalize_upload=bool(
                submission.source == "photo"
                and submission.state == SubmissionState.queued.value
                and media_count
                and media_count == state.get("expected_media_count", media_count)
                and not job_count
            ),
            created_at=submission.created_at,
            updated_at=submission.updated_at,
        )

    @classmethod
    def list_page(
        cls,
        db: Session,
        family_id: str,
        child_id: str,
        *,
        state: str | None = None,
        pending_only: bool = False,
        offset: int = 0,
        limit: int = 100,
        cursor: str | None = None,
    ) -> dict:
        ChildrenService.get_child(db, family_id, child_id)
        if cursor and offset:
            raise ValueError("cursor 和 offset 不能同时使用")
        scope = ("submissions-v1", family_id, child_id, state, pending_only)
        anchor = None
        as_of = utcnow()
        if cursor:
            payload = decode_cursor(cursor, scope)
            try:
                as_of = datetime.fromisoformat(str(payload["as_of"]))
                anchor_at = datetime.fromisoformat(str(payload["created_at"]))
                anchor_id = str(payload["id"])
                if not as_of.tzinfo or not anchor_at.tzinfo or not anchor_id:
                    raise ValueError
                anchor = (anchor_at, anchor_id)
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("分页已失效，请刷新列表") from exc
        query = select(LearningSubmission).where(
            LearningSubmission.family_id == family_id,
            LearningSubmission.child_id == child_id,
            LearningSubmission.intake_kind == "learning",
        )
        if state:
            query = query.where(LearningSubmission.state == state)
        if pending_only:
            query = query.where(
                LearningSubmission.state.in_(
                    [
                        SubmissionState.queued.value,
                        SubmissionState.analyzing.value,
                        SubmissionState.pending_confirmation.value,
                        SubmissionState.failed.value,
                    ]
                )
            )
        query = query.where(LearningSubmission.created_at <= as_of)
        if anchor:
            query = query.where(
                (LearningSubmission.created_at < anchor[0])
                | (
                    (LearningSubmission.created_at == anchor[0])
                    & (LearningSubmission.id < anchor[1])
                )
            )
        submissions = list(
            db.scalars(
                query.order_by(LearningSubmission.created_at.desc(), LearningSubmission.id.desc())
                .offset(offset if not cursor else 0)
                .limit(limit + 1)
            )
        )
        more = len(submissions) > limit
        submissions = submissions[:limit]
        ids = [str(item.id) for item in submissions]
        if not ids:
            return {"items": [], "next_cursor": None}

        media_counts: dict[str, int] = {
            str(submission_id): int(count)
            for submission_id, count in db.execute(
                select(SubmissionMedia.submission_id, func.count(SubmissionMedia.id))
                .where(SubmissionMedia.submission_id.in_(ids))
                .group_by(SubmissionMedia.submission_id)
            ).tuples()
            if submission_id is not None
        }
        job_counts: dict[str, int] = {
            str(submission_id): int(count)
            for submission_id, count in db.execute(
                select(AgentJob.submission_id, func.count(AgentJob.id))
                .where(AgentJob.submission_id.in_(ids))
                .group_by(AgentJob.submission_id)
            ).tuples()
            if submission_id is not None
        }
        request_keys: dict[str, str] = {
            str(submission_id): str(idempotency_key)
            for submission_id, idempotency_key in db.execute(
                select(SubmissionRequest.submission_id, SubmissionRequest.idempotency_key).where(
                    SubmissionRequest.family_id == family_id,
                    SubmissionRequest.submission_id.in_(ids),
                )
            ).tuples()
            if submission_id is not None and idempotency_key is not None
        }
        subjects = list(
            db.scalars(
                select(Subject)
                .where(
                    Subject.family_id == family_id,
                    Subject.child_id == child_id,
                    Subject.kind == "learning",
                )
                .order_by(Subject.created_at, Subject.id)
            )
        )
        views = []
        for submission in submissions:
            if submission.id is None:
                raise RuntimeError("学习记录缺少 ID")
            submission_id = str(submission.id)
            proposal = (
                AnalysisProposal.model_validate(json.loads(submission.proposal_json))
                if submission.proposal_json
                else None
            )
            subject_groups, subject_review_needed = cls._subject_groups(
                db, submission, proposal, subjects
            )
            media_count = int(media_counts.get(submission_id, 0))
            job_count = int(job_counts.get(submission_id, 0))
            awaiting_upload = bool(
                submission.source == "photo"
                and submission.state == SubmissionState.queued.value
                and not job_count
            )
            views.append(
                SubmissionView(
                    id=submission.id,
                    child_id=submission.child_id,
                    occurred_at=submission.occurred_at,
                    input_text=submission.input_text,
                    source=submission.source,
                    state=submission.state,
                    proposal=proposal,
                    display_groups=(
                        project_display_groups(proposal.knowledge_points) if proposal else []
                    ),
                    subject_groups=subject_groups,
                    subject_review_needed=subject_review_needed,
                    error_code=submission.error_code,
                    error_message=submission.error_message,
                    media_count=media_count,
                    awaiting_upload=awaiting_upload,
                    upload_batch_key=request_keys.get(submission_id) if awaiting_upload else None,
                    can_finalize_upload=bool(
                        submission.source == "photo"
                        and submission.state == SubmissionState.queued.value
                        and media_count
                        and not job_count
                    ),
                    created_at=submission.created_at,
                    updated_at=submission.updated_at,
                )
            )
        next_cursor = None
        if more:
            last = submissions[-1]
            if last.created_at is None:
                raise RuntimeError("学习记录缺少创建时间")
            next_cursor = encode_cursor(
                scope,
                {
                    "as_of": as_of.isoformat(),
                    "created_at": last.created_at.isoformat(),
                    "id": last.id,
                },
            )
        return {"items": views, "next_cursor": next_cursor}

    @classmethod
    def cancel(
        cls,
        db: Session,
        media_store: MediaStore,
        family_id: str,
        submission_id: str,
        command: DiscardDraft | None = None,
    ) -> SubmissionView:
        begin_sqlite_write(db)
        scope = cls._submission(db, family_id, submission_id)
        _, _, job, submission = cls._lock_confirmation(db, family_id, submission_id, scope)
        intent = intake.get_intent(db, family_id, submission_id, lock=True)
        if (
            command
            and intent
            and (
                command.expected_input_revision not in {None, intent.input_revision}
                or command.resolution_id not in {None, intent.resolution_id}
            )
        ):
            raise ConflictError("当前计划已变化，请刷新")
        draft = edit_drafts.check_revision(
            db, submission, intent, command.draft_revision if command else None
        )
        edit_drafts.discard(db, draft)
        if intent:
            if submission.state in {"confirmed", "cancelled"}:
                return cls.get_view(db, family_id, submission_id)
            intake.close_open(db, intent)
            if intake.read_state(db, submission)["saved_count"]:
                intent.phase = "saved"
                submission.state = "confirmed"
                submission.confirmed_at = utcnow()
                db.commit()
                return cls.get_view(db, family_id, submission_id)
            intent.phase = "cancelled"
            intent.material_key = intake.digest(["cancelled", submission_id])
        if submission.state == SubmissionState.confirmed.value:
            raise ConflictError("当前状态不能取消")
        submission.state = SubmissionState.cancelled.value
        submission.proposal_json = None
        submission.error_code = None
        submission.error_message = None
        if job:
            job.state = JobState.cancelled.value
        purge_stages(db, family_id, submission_id=submission.id)
        db.commit()
        media_objects = list(
            db.scalars(
                select(MediaObject).where(
                    MediaObject.submission_id == submission.id,
                    MediaObject.family_id == family_id,
                    MediaObject.state.in_([MediaState.ticketed.value, MediaState.claimed.value]),
                )
            )
        )
        for media_object in media_objects:
            storage_ref = media_object.storage_ref or media_object.storage_path
            if not storage_ref:
                continue
            try:
                media_store.delete(storage_ref)
            except Exception:
                continue
            media_object.state = MediaState.deleted.value
        db.commit()
        return cls.get_view(db, family_id, submission_id)

    @classmethod
    def retry(cls, db: Session, family_id: str, submission_id: str) -> SubmissionView:
        # Retry re-runs an existing failed submission; archiving does not freeze it (`BHV-025`).
        scope = cls._submission(db, family_id, submission_id)
        family = db.scalar(
            select(Family)
            .where(Family.id == family_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        child = db.scalar(
            select(Child)
            .where(Child.id == scope.child_id, Child.family_id == family_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if (family is not None and family.status != "active") or child is None or child.deleting:
            raise ConflictError("家庭或孩子正在删除，不能重试分析")
        job = db.scalar(
            select(AgentJob)
            .where(
                AgentJob.submission_id == submission_id,
                AgentJob.family_id == family_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        submission = cls._submission(db, family_id, submission_id, for_update=True)
        if submission.state != SubmissionState.failed.value:
            raise ConflictError("只有失败的分析可以重试")
        purge_decision_stages(db, family_id, str(child.id), submission_id)
        if job is None:
            job = AgentJob(family_id=family_id, submission_id=submission.id)
            db.add(job)
        else:
            job.state = JobState.queued.value
            job.attempts = 0
            job.available_at = utcnow()
            job.error_message = None
            job.lease_until = None
        submission.state = SubmissionState.queued.value
        submission.error_code = None
        submission.error_message = None
        db.commit()
        return cls.get_view(db, family_id, submission_id)

    @staticmethod
    def repair_empty_pending_analysis(
        db: Session,
        *,
        family_id: str | None = None,
        submission_ids: list[str] | None = None,
        apply: bool = False,
    ) -> list[str]:
        """Find or fail legacy empty proposals without discarding their diagnostic payload.

        Dry-run is the default. Applying requires explicit submission IDs so an operator cannot
        accidentally mutate every tenant while investigating a production incident.
        """
        requested = list(dict.fromkeys(submission_ids or []))
        if apply and (not family_id or not requested):
            raise ValueError("apply requires family id and explicit submission ids")
        if len(requested) > 100:
            raise ValueError("at most 100 submission ids may be repaired at once")

        # Match the worker/confirm lock hierarchy: AgentJob -> LearningSubmission.
        # Lock every explicitly requested family-scoped job before inspecting the
        # corresponding submission so repair cannot deadlock with normal writeback.
        jobs: dict[str, AgentJob] = {}
        if apply:
            jobs = {
                str(job.submission_id): job
                for job in db.scalars(
                    select(AgentJob)
                    .where(
                        AgentJob.family_id == family_id,
                        AgentJob.submission_id.in_(requested),
                    )
                    .order_by(AgentJob.id)
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
            }

        query = select(LearningSubmission).where(
            LearningSubmission.intake_kind == "learning",
            LearningSubmission.state == SubmissionState.pending_confirmation.value,
        )
        if db.info.get("education_schema_ready") is not False:
            submission_columns = LearningSubmission.__table__.c
            query = query.where(
                ~has_education_input(
                    submission_columns.id,
                    submission_columns.family_id,
                    submission_columns.child_id,
                )
            )
        if family_id is not None:
            query = query.where(LearningSubmission.family_id == family_id)
        if requested:
            query = query.where(LearningSubmission.id.in_(requested))
        if apply:
            query = query.with_for_update().execution_options(populate_existing=True)
        rows = list(db.scalars(query.order_by(LearningSubmission.id).limit(501)))
        if len(rows) > 500:
            raise RuntimeError("empty proposal scan exceeded the 500-row safety limit")

        matches: list[LearningSubmission] = []
        for submission in rows:
            try:
                proposal = json.loads(submission.proposal_json or "null")
            except (TypeError, json.JSONDecodeError):
                continue
            if not isinstance(proposal, dict):
                continue
            knowledge_points = proposal.get("knowledge_points")
            todo_matches = proposal.get("todo_matches")
            if knowledge_points in (None, []) and todo_matches in (None, []):
                matches.append(submission)

        if not apply:
            return [str(submission.id) for submission in matches]

        matched_ids = [str(submission.id) for submission in matches]
        for submission in matches:
            submission.state = SubmissionState.failed.value
            submission.error_code = AnalysisOutputExhaustedError.code
            submission.error_message = AnalysisOutputExhaustedError.public_message
            job = jobs.get(str(submission.id))
            if job is not None:
                job.state = JobState.failed.value
                job.lease_until = None
                job.error_message = (
                    "code=analysis_output_invalid;reason=empty_pending_repair;"
                    "validation=proposal.actionable_items"
                )
        db.commit()
        return matched_ids

    @staticmethod
    def has_pending_intakes(db: Session, family_id: str, *, excluding_child_id: str) -> bool:
        return intake.has_pending(db, family_id, excluding_child_id)

    @classmethod
    def complete_analysis(
        cls,
        db: Session,
        job: AgentJob,
        submission: LearningSubmission,
        proposal: AnalysisProposal | None,
        attempt: int,
        lease: datetime,
        *,
        automatic_enabled: bool,
    ) -> bool:
        """The worker already holds family, child, job and submission in that order."""
        intent = intake.get_intent(db, str(submission.family_id), str(submission.id), lock=True)
        if not intent:
            return False
        if intent.phase != "analyzing" or intent.child_id != submission.child_id:
            raise ConflictError("输入已变更，请重新确认")
        try:
            intake.require_author(db, str(submission.family_id), str(intent.actor_id))
        except ForbiddenError:
            job.state = "cancelled"
            submission.state = "cancelled"
            submission.proposal_json = None
            intent.phase = "cancelled"
            purge_stages(db, str(submission.family_id), submission_id=str(submission.id))
            db.commit()
            return True
        if proposal is None:
            # Permission was restored between preflight and the locked recheck.
            # Nothing was sent to the provider. Requeue instead of inventing a result.
            return False
        submission.state = "pending_confirmation"
        submission.error_code = None
        submission.error_message = None
        make_plan(db, submission, intent, proposal)
        intent.phase = "needs_input"
        if intent.save_mode == "auto" and automatic_enabled and not proposal._incomplete_sources:
            # Persist validated decisions even when a retryable save fails. A failed
            # transaction or ambiguous commit is still recovered by the worker lease.
            try:
                with db.begin_nested():
                    save_segment(db, submission, intent, actor=str(intent.actor_id), automatic=True)
            except (ConflictError, OperationalError):
                intent.phase = "save_failed"
                submission.error_code = "save_failed"
                submission.error_message = "尚未保存，可重试保存"
        complete_attempt(db, job, submission, attempt, lease)
        db.commit()
        return True

    @classmethod
    def resolve(
        cls, db: Session, context: RequestContext, sid: str, body: ResolutionCommand, key: str
    ) -> SubmissionDetailView:
        family = context.family_id
        begin_sqlite_write(db)
        initial = cls._submission(db, family, sid)
        _, child, job, sub = cls._lock_confirmation(db, family, sid, initial)
        intent = intake.get_intent(db, family, sid, lock=True)
        if intent is None:
            raise ConflictError("请使用原草稿确认入口")
        command = "resolve" if isinstance(body, ResolveSelection) else "save"
        actor = context.member_id or "local"
        payload = intake.digest([actor, sid, body.model_dump()])
        if intake.replay(db, family, command, key, payload):
            return cls.get_view(db, family, sid)
        draft = edit_drafts.check_revision(db, sub, intent, body.draft_revision)
        if (
            intent.input_revision != body.expected_input_revision
            or intent.resolution_id != body.resolution_id
            or not intent.expires_at
            or intent.expires_at <= utcnow()
            or sub.state != "pending_confirmation"
            or intent.child_id != child.id
        ):
            raise ConflictError("匹配计划已变化，请刷新后核对")
        if (
            job
            and job.state != "succeeded"
            and not (job.state == "cancelled" and intent.save_mode == "manual_confirm")
        ):
            raise ConflictError("分析尚未结束")
        if intent.phase not in {"needs_input", "save_failed"}:
            raise ConflictError("当前没有可处理的内容")
        selected = choose(db, sub, intent, body) if isinstance(body, ResolveSelection) else None
        if selected is None or selected.state == "ready":
            save_segment(db, sub, intent, actor=actor, automatic=False, selected=selected)
        intake.remember(db, family, sid, command, key, payload)
        intent.resolution_id = str(uuid.uuid4())
        edit_drafts.after_segment(db, sub, intent, draft, str(selected.id) if selected else None)
        db.commit()
        return cls.get_view(db, family, sid)

    @classmethod
    def _lock_confirmation(
        cls, db: Session, family_id: str, submission_id: str, scope: LearningSubmission
    ):
        family = db.scalar(
            select(Family)
            .where(Family.id == family_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        child = db.scalar(
            select(Child)
            .where(Child.id == scope.child_id, Child.family_id == family_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if (family is not None and family.status != "active") or child is None or child.deleting:
            raise ConflictError("家庭或孩子正在删除，不能确认记录")
        job = db.scalar(
            select(AgentJob)
            .where(
                AgentJob.submission_id == submission_id,
                AgentJob.family_id == family_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        submission = cls._submission(db, family_id, submission_id, for_update=True)
        return family, child, job, submission

    @classmethod
    def confirm(
        cls,
        db: Session,
        family_id: str,
        submission_id: str,
        data: ConfirmSubmission,
        *,
        coverage_enabled: bool = True,
        actor: str = "local",
        canonical_required: bool = False,
    ) -> ConfirmationResult:
        begin_sqlite_write(db)
        # Match checkpoint/deletion lock order, including conversion of a running job
        # to manual input. Read scope first, then re-read the submission under its lock.
        scope = cls._submission(db, family_id, submission_id)
        family, child, job, submission = cls._lock_confirmation(db, family_id, submission_id, scope)
        intent = intake.get_intent(db, family_id, submission_id, lock=True)
        intake.require_author(db, family_id, actor)
        draft = edit_drafts.check_revision(db, submission, intent, data.draft_revision)
        if intent:
            result = confirm_remaining(db, submission, job, intent, data, actor)
            edit_drafts.after_segment(db, submission, intent, draft)
            db.commit()
            return result
        # A flag rollback may stop automatic writes, but cannot revert a migrated
        # child's other clients to free-text identities.
        canonical_required = (
            canonical_required
            or db.scalar(
                select(LearningIntent.submission_id)
                .where(
                    LearningIntent.family_id == family_id,
                    LearningIntent.child_id == submission.child_id,
                )
                .limit(1)
            )
            is not None
        )
        allowed = {SubmissionState.pending_confirmation.value}
        if data.manual_entry:
            allowed.update(
                {
                    SubmissionState.queued.value,
                    SubmissionState.analyzing.value,
                    SubmissionState.failed.value,
                }
            )
            if data.proposal.todo_matches:
                raise ValueError("人工录入不能自动标记Todo，请通过Todo反馈入口操作")
            if data.curriculum_changes:
                raise ValueError("人工录入不能提交原草稿的知识点说明")
        if submission.state not in allowed:
            raise ConflictError("只有待确认的草稿可以确认")
        # Serialize knowledge creation by child as well as confirmation by submission.
        # The lock intentionally reads the profile without an `active` check: a draft that already
        # exists may be finished even if the profile was archived meanwhile (`BHV-025`). New intake
        # is blocked earlier, in `create_manual` / `create_photo_draft` / `create_with_photos`.
        stored_proposal = json.loads(submission.proposal_json or "{}")
        notes = apply_curriculum_changes(
            stored_curriculum(stored_proposal) if not data.manual_entry else [],
            data.curriculum_changes,
        )
        original_matches = {
            review_candidate_key(TodoCandidate.model_validate(item)): item
            for item in stored_proposal.get("todo_matches", [])
        }
        # Deduplication happens per subject inside `_confirmation_plans`; doing it here as well
        # would shift the positions the client sent in `groups.knowledge_indexes`.
        catalogue = cls._learning_subjects(db, submission)
        plans = cls._confirmation_plans(db, family_id, submission, catalogue, data)
        review_transitions: list[
            tuple[tuple[str | None, str | None], TodoCandidate, ReviewItem, bool]
        ] = []
        unique_matches = {review_candidate_key(item): item for item in data.proposal.todo_matches}
        reviewed_on = local_date(submission.occurred_at)
        for match in unique_matches.values():
            snapshot = original_matches.get(review_candidate_key(match))
            if snapshot is None:
                raise ValueError("不能添加 AI 草稿中没有识别出的复习项")
            if normalize_knowledge_name(match.knowledge_name) != normalize_knowledge_name(
                snapshot.get("knowledge_name", "")
            ):
                raise ValueError("复习事项与原始草稿不一致，请核对后重试")
            match_scope = (
                ReviewItem.id == match.review_id
                if match.review_id
                else KnowledgeItem.id == match.knowledge_id
            )
            row = db.execute(
                select(KnowledgeItem, Subject, ReviewItem)
                .join(Subject, KnowledgeItem.subject_id == Subject.id)
                .outerjoin(ReviewItem, ReviewItem.knowledge_item_id == KnowledgeItem.id)
                .where(
                    match_scope,
                    KnowledgeItem.family_id == family_id,
                    KnowledgeItem.child_id == submission.child_id,
                    Subject.kind == "learning",
                )
                .with_for_update()
                .execution_options(populate_existing=True)
            ).one_or_none()
            if row is None:
                # The match came from the server-owned proposal, but the current Review fact no
                # longer exists in this family/child/learning scope. Treat it as already changed:
                # confirmation may still persist the remaining learning without replaying feedback.
                continue
            matched_knowledge, matched_subject, matched_review = row
            match.knowledge_id = matched_knowledge.id
            if match.review_id and (matched_review is None or matched_review.id != match.review_id):
                continue
            match_kind = snapshot.get("match_kind", "today_review")
            if matched_review is None:
                if match_kind != "history_item":
                    continue
                initial = initial_review_state(reviewed_on, local_date())
                matched_review = ReviewItem(
                    family_id=family_id,
                    child_id=submission.child_id,
                    knowledge_item_id=matched_knowledge.id,
                    source_submission_id=submission.id,
                    due_date=initial.due_date,
                    interval_days=initial.interval_days,
                    policy_revision="curve_heat_v1",
                )
                db.add(matched_review)
                db.flush()
            stale = (
                matched_review.due_date is None
                or (
                    snapshot.get("step") is not None and snapshot.get("step") != matched_review.step
                )
                or (
                    snapshot.get("due_date") is not None
                    and snapshot.get("due_date") != matched_review.due_date.isoformat()
                )
                or (
                    snapshot.get("state_version") is not None
                    and snapshot.get("state_version") != matched_review.state_version
                )
                or normalize_knowledge_name(snapshot.get("knowledge_name", ""))
                != normalize_knowledge_name(matched_knowledge.name)
                or snapshot.get("subject_name") not in (None, matched_subject.name)
            )
            if stale:
                # Proposal snapshots are historical evidence; Review rows are the current fact.
                # A Review completed or rescheduled since analysis must not block the parent's
                # confirmation and must never be advanced twice.
                continue
            if not matched_review.active and match_kind != "history_item":
                continue
            original_identity = (snapshot.get("review_id"), snapshot.get("knowledge_id"))
            review_transitions.append(
                (original_identity, match, matched_review, bool(not matched_review.active))
            )

        records: list[ConfirmedRecord] = []
        kept_points: list[KnowledgeProposal] = []
        coverage_confirmed: list[tuple] = []
        occurrences: list[tuple[KnowledgeProposal, str, str]] = []
        for subject, summary, points in plans:
            record, knowledge_ids, review_ids = create_learning_record(
                db,
                family_id,
                submission,
                subject=subject,
                summary=summary,
                points=points,
                source="人工录入" if data.manual_entry else data.proposal.source,
                require_canonical=canonical_required,
                photo_bindings=None
                if data.manual_entry
                else stored_proposal.get(PHOTO_BINDINGS_KEY),
            )
            records.append(
                ConfirmedRecord(
                    record_id=record.id,
                    subject_id=subject.id,
                    subject_name=subject.name,
                    knowledge_item_ids=knowledge_ids,
                    review_item_ids=review_ids,
                )
            )
            kept_points.extend(points)
            coverage_confirmed.extend(zip(points, knowledge_ids, strict=True))
            if notes:
                assert record.id is not None
                record_id = record.id
                occurrences.extend(
                    (point, record_id, knowledge_id)
                    for point, knowledge_id in zip(points, knowledge_ids, strict=True)
                )
        # The stored draft keeps exactly what was written, with every point carrying its subject.
        data.proposal.knowledge_points = kept_points
        if records:
            data.proposal.subject_name = records[0].subject_name
        data.proposal.todo_matches = []
        updated_reviews: list[UpdatedReview] = []
        observed: dict[tuple[str | None, str | None], tuple[TodoCandidate, str, str]] = {}
        for identity, match, matched_review, reactivate in review_transitions:
            transition = PlanningService.record_review_event(
                db,
                family_id=family_id,
                review=matched_review,
                action="observed",
                reviewed_on=reviewed_on,
                source="upload",
                reactivate=reactivate,
            )
            data.proposal.todo_matches.append(match)
            if notes or review_materials_enabled(db):
                assert (
                    matched_review.id is not None and matched_review.knowledge_item_id is not None
                )
                observed[identity] = (match, matched_review.id, matched_review.knowledge_item_id)
            updated_reviews.append(
                UpdatedReview(
                    review_id=matched_review.id,
                    step=transition.step,
                    due_date=transition.due_date,
                    active=transition.active,
                )
            )
        if not data.manual_entry and coverage_enabled:
            apply_confirmed_coverage(
                db,
                family_id,
                str(submission.child_id),
                stored_proposal,
                coverage_confirmed,
                reviewed_on=reviewed_on,
            )
        data.proposal.coverage_matches = []
        if data.manual_entry:
            data.proposal.source = "人工录入"
            if job and job.state in {
                JobState.queued.value,
                JobState.running.value,
                JobState.failed.value,
            }:
                job.state = JobState.cancelled.value
        stored = data.proposal.model_dump()
        confirmed = (
            bind_confirmed_curriculum(
                notes, AnalysisProposal.model_validate(stored_proposal), occurrences, observed
            )
            if notes
            else []
        )
        if MATERIAL_FINGERPRINT_KEY in stored_proposal:
            stored[MATERIAL_FINGERPRINT_KEY] = stored_proposal[MATERIAL_FINGERPRINT_KEY]
        if review_materials_enabled(db):
            bind_review_materials(
                db,
                submission,
                AnalysisProposal.model_validate(stored_proposal)
                if stored_proposal and not data.manual_entry
                else None,
                coverage_confirmed,
                observed,
            )
        submission.proposal_json = curriculum_snapshot_json(stored, confirmed)
        edit_drafts.discard(db, draft)
        submission.state = SubmissionState.confirmed.value
        submission.error_code = None
        submission.error_message = None
        submission.confirmed_at = utcnow()
        from push_kids.knowledge.learning_context import invalidate_input

        invalidate_input(db, family_id, str(submission.child_id))
        ChildrenService.invalidate_review_inventory(db, family_id, str(submission.child_id))
        purge_stages(db, family_id, submission_id=submission_id)
        db.commit()
        # The flat fields describe the first record so clients built before multi-subject
        # confirmation keep working; `records` is the complete result.
        return ConfirmationResult(
            record_id=records[0].record_id if records else None,
            subject_id=records[0].subject_id if records else None,
            knowledge_item_ids=[item for record in records for item in record.knowledge_item_ids],
            review_item_ids=[item for record in records for item in record.review_item_ids],
            records=records,
            updated_reviews=updated_reviews,
        )

    @classmethod
    def _confirmation_plans(
        cls,
        db: Session,
        family_id: str,
        submission: LearningSubmission,
        catalogue: list[Subject],
        data: ConfirmSubmission,
    ) -> list[tuple[Subject, str, list[KnowledgeProposal]]]:
        """Turn one confirmation request into one plan per subject, or fail before writing.

        Grouping is decided by the parent's request, never re-guessed here: `groups` says which
        knowledge point belongs to which subject, and a subject outside the child's catalogue needs
        an explicit `create_subject` answer.
        """
        points = data.proposal.knowledge_points
        groups = (
            data.groups
            or [
                ConfirmGroup(
                    subject_id=data.subject_id,
                    subject_name=data.proposal.subject_name,
                    create_subject=data.create_subject,
                    knowledge_indexes=list(range(len(points))),
                )
            ]
            if points
            else []
        )
        assigned: set[int] = set()
        buckets: list[tuple[ConfirmGroup, list[KnowledgeProposal]]] = []
        for group in groups:
            bucket: list[KnowledgeProposal] = []
            for index in group.knowledge_indexes:
                if index < 0 or index >= len(points):
                    raise ValueError("科目分组和知识点对不上，请刷新草稿后重试")
                if index in assigned:
                    raise ValueError("同一个知识点不能同时归到两个科目")
                assigned.add(index)
                if normalize_knowledge_name(points[index].name):
                    bucket.append(points[index])
            if bucket:
                buckets.append((group, bucket))
        if data.groups is not None and len(assigned) != len(points):
            raise ValueError("每个知识点都要归到一个科目，请核对后再确认")
        if not buckets and not data.proposal.todo_matches:
            raise ValueError("至少需要保留一个有效知识点")
        plans: list[tuple[Subject, str, list[KnowledgeProposal]]] = []
        for group, bucket in buckets:
            subject = cls._resolve_confirm_subject(
                db,
                family_id,
                submission,
                catalogue,
                group=group,
                subject_kind=data.proposal.subject_kind,
                manual_entry=data.manual_entry,
            )
            if subject.kind != "learning":
                raise ValueError("活动请通过活动记录入口保存，不加入复习计划")
            if any(plan[0].id == subject.id for plan in plans):
                raise ValueError("同一个科目只能出现一次，请把它的知识点合并到一组")
            summary = (group.summary or data.proposal.summary).strip()
            if not summary:
                raise ValueError("请填写这次学习的总结")
            for point in bucket:
                point.subject_name = subject.name
            combine_decomposition_materials(db, submission, bucket)
            for point in bucket:
                # A parent can type a specific range directly into a blank knowledge card.
                if point.direct_evidence or not is_number_decomposition(
                    subject.name, point.name, point.category
                ):
                    continue
                if data.manual_entry and len(points) == 1 and summary == submission.input_text:
                    # Only a single, explicitly retained parent description belongs to this point.
                    for start in range(0, len(summary), 200):
                        point.direct_evidence.append(
                            EvidenceReference(
                                source="parent_text", detail=summary[start : start + 200]
                            )
                        )
                if point.name != DECOMPOSITION_NAME and not any(
                    entry.detail == point.name for entry in point.direct_evidence
                ):
                    point.direct_evidence.append(
                        EvidenceReference(source="parent_text", detail=point.name)
                    )
            decomposition_evidence = {
                (evidence.source, evidence.image_index, evidence.detail)
                for point in bucket
                if is_number_decomposition(point.subject_name, point.name, point.category)
                for evidence in point.direct_evidence
            }
            if len(decomposition_evidence) > 20:
                raise ValueError(
                    "数的分合来源超过一次可完整保存的20条，请缩小本次范围，或分开提交确认；原草稿仍保留"
                )
            bucket = unique_knowledge_points(bucket)
            plans.append((subject, summary, bucket))
        return plans

    @classmethod
    def _resolve_confirm_subject(
        cls,
        db: Session,
        family_id: str,
        submission: LearningSubmission,
        catalogue: list[Subject],
        *,
        group: ConfirmGroup,
        subject_kind: str,
        manual_entry: bool,
    ) -> Subject:
        if group.subject_id:
            subject = db.scalar(
                select(Subject)
                .where(
                    Subject.id == group.subject_id,
                    Subject.family_id == family_id,
                    Subject.child_id == submission.child_id,
                )
                .with_for_update()
                .execution_options(populate_existing=True)
            )
            if subject is None:
                raise NotFoundError("没有找到所选科目")
            return subject
        name = group.subject_name.strip()
        names = [str(item.name) for item in catalogue]
        if not name:
            raise ValueError("请为这段内容选择科目")
        if is_merged_subject_label(name, names):
            raise ValueError("科目里像是写了好几个科目，请分别归类后再确认")
        existing = db.scalar(
            select(Subject)
            .where(
                Subject.family_id == family_id,
                Subject.child_id == submission.child_id,
                Subject.name == name,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if existing is not None:
            return existing
        # "英文" and "英语" are the same subject: reuse the configured one instead of adding a twin.
        matched = match_subject(name, names)
        if matched is not None:
            return next(item for item in catalogue if item.name == matched)
        if subject_kind != "learning":
            raise ValueError("活动请通过活动记录入口保存，不加入复习计划")
        # A name outside the catalogue means a new subject. Only a parent may add one: an explicit
        # answer is required unless they typed it themselves or no catalogue exists yet.
        if catalogue and not group.create_subject and not manual_entry:
            raise ConsentRequiredError(f"「{name}」还不在科目列表里，要新增这个科目吗？")
        subject = Subject(
            family_id=family_id,
            child_id=submission.child_id,
            name=name,
            kind=subject_kind,
            is_custom=is_custom_subject(name, subject_kind),
        )
        db.add(subject)
        db.flush()
        catalogue.append(subject)
        return subject
