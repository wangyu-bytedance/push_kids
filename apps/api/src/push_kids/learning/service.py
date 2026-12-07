from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from push_kids.agent_processing.checkpoints import purge_decision_stages, purge_stages
from push_kids.agent_processing.contracts import (
    MATERIAL_FINGERPRINT_KEY,
    AnalysisOutputExhaustedError,
    AnalysisProposal,
    EvidenceReference,
    KnowledgeProposal,
    TodoCandidate,
    review_candidate_key,
    unique_knowledge_points,
)
from push_kids.agent_processing.coverage_jobs import ensure_coverage_job
from push_kids.agent_processing.curriculum_contracts import curriculum_snapshot_json
from push_kids.agent_processing.history_search import add_search_terms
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
from push_kids.knowledge.learning_context import decomposition_identity
from push_kids.knowledge.math_concepts import (
    DECOMPOSITION_NAME,
    is_number_decomposition,
    knowledge_identity,
)
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.knowledge.review_materials import enabled as review_materials_enabled
from push_kids.learning.coverage import apply_confirmed_coverage
from push_kids.learning.curriculum import (
    apply_curriculum_changes,
    bind_confirmed_curriculum,
    stored_curriculum,
)
from push_kids.learning.schemas import (
    ConfirmationResult,
    ConfirmedRecord,
    ConfirmGroup,
    ConfirmSubmission,
    MediaClaimRequest,
    MediaUploadTicket,
    MediaUploadTicketRequest,
    PhotoDraftCreate,
    SubjectGroupView,
    SubmissionCreate,
    SubmissionDetailView,
    SubmissionView,
    UpdatedReview,
)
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
    KnowledgeOccurrence,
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
    ConflictError,
    ConsentRequiredError,
    NotFoundError,
)
from push_kids.platform.pagination import decode_cursor, encode_cursor
from push_kids.platform.time import local_date, utcnow


class LearningService:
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
    ) -> LearningSubmission:
        query = select(LearningSubmission).where(
            LearningSubmission.id == submission_id, LearningSubmission.family_id == family_id
        )
        if for_update:
            query = query.with_for_update().execution_options(populate_existing=True)
        item = db.scalar(query)
        if item is None:
            raise NotFoundError("没有找到这条学习记录")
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
    ) -> LearningSubmission:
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
        submission = LearningSubmission(family_id=family_id, **data.model_dump())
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
    ) -> LearningSubmission:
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
        submission = cls._submission(db, context.family_id, data.submission_id, for_update=True)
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
        if claimed_count + pending_count >= 9:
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
            return cls._submission(db, context.family_id, ticket.submission_id)
        initial_expiry = ticket.expires_at
        if initial_expiry.tzinfo is None:
            initial_expiry = initial_expiry.replace(tzinfo=UTC)
        if ticket.state != MediaState.ticketed.value or initial_expiry <= utcnow():
            raise ConflictError("上传凭据已失效，请重新上传")
        claimed = store.claim(data.file_id, ticket.storage_path, context.openid)

        submission = cls._submission(db, context.family_id, ticket.submission_id, for_update=True)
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
        if count >= 9:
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
    ) -> LearningSubmission:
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
            cls._add_idempotency_record(db, family_id, idempotency_key, fingerprint, submission.id)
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
    ) -> LearningSubmission:
        # Locking the submission row serializes concurrent appends so positions stay unique.
        submission = cls._submission(db, family_id, submission_id, for_update=True)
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
    def finalize_upload(cls, db: Session, family_id: str, submission_id: str) -> LearningSubmission:
        # Finishing an upload that already has media is in-flight work, not new intake, so an
        # archived profile still gets its analysis (`BHV-025`); otherwise the photos the parent
        # already sent would become dead rows.
        submission = cls._submission(db, family_id, submission_id, for_update=True)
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
    def get_view(cls, db: Session, family_id: str, submission_id: str) -> SubmissionDetailView:
        submission = cls._submission(db, family_id, submission_id)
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
        return SubmissionDetailView(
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
                and not job_count
            ),
            created_at=submission.created_at,
            updated_at=submission.updated_at,
        )

    @classmethod
    def list_views(
        cls,
        db: Session,
        family_id: str,
        child_id: str,
        state: str | None = None,
        pending_only: bool = False,
        offset: int = 0,
    ) -> list[SubmissionView]:
        return cls.list_page(
            db,
            family_id,
            child_id,
            state=state,
            pending_only=pending_only,
            offset=offset,
        )["items"]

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
            LearningSubmission.family_id == family_id, LearningSubmission.child_id == child_id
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
    ) -> SubmissionView:
        job = db.scalar(
            select(AgentJob).where(AgentJob.submission_id == submission_id).with_for_update()
        )
        submission = cls._submission(db, family_id, submission_id, for_update=True)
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
            LearningSubmission.state == SubmissionState.pending_confirmation.value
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

    @classmethod
    def confirm(
        cls,
        db: Session,
        family_id: str,
        submission_id: str,
        data: ConfirmSubmission,
        *,
        coverage_enabled: bool = True,
    ) -> ConfirmationResult:
        if review_materials_enabled(db):
            begin_sqlite_write(db)
        # Match checkpoint/deletion lock order, including conversion of a running job
        # to manual input. Read scope first, then re-read the submission under its lock.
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
            record, knowledge_ids, review_ids = cls._create_learning_record(
                db,
                family_id,
                submission,
                subject=subject,
                summary=summary,
                points=points,
                source="人工录入" if data.manual_entry else data.proposal.source,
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

    @classmethod
    def _create_learning_record(
        cls,
        db: Session,
        family_id: str,
        submission: LearningSubmission,
        *,
        subject: Subject,
        summary: str,
        points: list[KnowledgeProposal],
        source: str,
    ) -> tuple[LearningRecord, list[str], list[str]]:
        record = LearningRecord(
            family_id=family_id,
            child_id=submission.child_id,
            subject_id=subject.id,
            submission_id=submission.id,
            occurred_at=submission.occurred_at,
            summary=summary,
            source=source,
        )
        db.add(record)
        db.flush()
        knowledge_ids: list[str] = []
        review_ids: list[str] = []
        for point in points:
            name, category = knowledge_identity(subject.name, point.name, point.category)
            normalized = normalize_knowledge_name(name)
            if not normalized:
                continue
            knowledge_query = select(KnowledgeItem).where(
                KnowledgeItem.family_id == family_id,
                KnowledgeItem.child_id == submission.child_id,
                KnowledgeItem.subject_id == subject.id,
                KnowledgeItem.normalized_name == normalized,
                KnowledgeItem.category == point.category,
            )
            if point.existing_knowledge_id:
                knowledge_query = knowledge_query.where(
                    KnowledgeItem.id == point.existing_knowledge_id
                )
            knowledge = (
                decomposition_identity(
                    db,
                    family_id=family_id,
                    child_id=str(submission.child_id),
                    subject_id=str(subject.id),
                    name=point.name,
                    selected_id=point.existing_knowledge_id,
                )
                if is_number_decomposition(subject.name, point.name, point.category)
                else db.scalar(knowledge_query)
            )
            if point.existing_knowledge_id and knowledge is None:
                raise ValueError("关联知识点与所选科目或编辑内容不一致，请取消关联后重试")
            if knowledge is None:
                from push_kids.knowledge.learning_context import record_confirmation

                record_confirmation(db, family_id, str(submission.child_id), new_knowledge=True)
                knowledge = KnowledgeItem(
                    family_id=family_id,
                    child_id=submission.child_id,
                    subject_id=subject.id,
                    name=name,
                    normalized_name=normalized,
                    category=category,
                    review_method=point.review_method,
                    estimated_minutes=point.estimated_minutes,
                    confidence=point.confidence,
                    evidence_json=json.dumps(
                        [item.model_dump() for item in point.direct_evidence], ensure_ascii=False
                    ),
                )
                db.add(knowledge)
                db.flush()
            else:
                # Keep the first recognition provenance; only fill gaps left by older records.
                if knowledge.confidence is None:
                    knowledge.confidence = point.confidence
                # Never fill source evidence from a later submission: its image indices belong
                # to a different media batch than the review's first source_submission_id.
            add_search_terms(db, knowledge)
            ensure_coverage_job(db, knowledge)
            db.add(
                KnowledgeOccurrence(
                    family_id=family_id,
                    knowledge_item_id=knowledge.id,
                    learning_record_id=record.id,
                    occurred_at=submission.occurred_at,
                )
            )
            initial = initial_review_state(local_date(submission.occurred_at), local_date())
            review = db.scalar(
                select(ReviewItem)
                .where(ReviewItem.knowledge_item_id == knowledge.id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
            if review is None:
                review = ReviewItem(
                    family_id=family_id,
                    child_id=submission.child_id,
                    knowledge_item_id=knowledge.id,
                    source_submission_id=submission.id,
                    step=initial.step,
                    due_date=initial.due_date,
                    interval_days=initial.interval_days,
                    review_count=initial.review_count,
                    heat_milli=initial.heat_milli,
                    lapse_count=initial.lapse_count,
                    policy_revision="curve_heat_v1",
                    state_version=initial.state_version,
                )
                PlanningService.initialize_queue(review, local_date())
                db.add(review)
                db.flush()
            if knowledge.id is None or review.id is None:
                raise RuntimeError("confirmed entities have no generated id")
            knowledge_ids.append(knowledge.id)
            review_ids.append(review.id)
        if record.id is None:
            raise RuntimeError("confirmed record has no generated id")
        return record, knowledge_ids, review_ids
