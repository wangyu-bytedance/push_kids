from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Awaitable, Callable
from contextlib import ExitStack, suppress
from datetime import timedelta
from time import monotonic

from sqlalchemy import or_, select, true
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from push_kids.agent_processing.checkpoints import (
    StageCheckpoints,
    expire_stages,
    purge_decision_stages,
    purge_stages,
)
from push_kids.agent_processing.completion_contracts import AnalysisCompletionSink
from push_kids.agent_processing.context import (
    build_analysis_input,
    material_fingerprint,
    repeated_material,
)
from push_kids.agent_processing.contracts import (
    MATERIAL_FINGERPRINT_KEY,
    PHOTO_BINDINGS_KEY,
    AnalysisInputError,
    AnalysisProvider,
    analysis_failure_disposition,
)
from push_kids.agent_processing.curriculum_contracts import curriculum_snapshot_json
from push_kids.agent_processing.failures import StageFailure
from push_kids.agent_processing.mistake_extraction import MistakeExtractor
from push_kids.agent_processing.mistake_jobs import MistakeSink, run_mistake
from push_kids.agent_processing.proposal_acceptance import ACCEPTANCE_KEY, accept_proposal
from push_kids.agent_processing.review_material_input import prepare_review_materials
from push_kids.agent_processing.runner import AnalysisAgentRunner
from push_kids.agent_processing.stage_contracts import PIPELINE_REVISION
from push_kids.agent_processing.telemetry import AnalysisTrace, safe_validation_codes
from push_kids.material_analysis.contracts import ActorScope
from push_kids.material_analysis.service import has_education_input
from push_kids.media.store import MediaStore, WeChatCloudMediaStore
from push_kids.persistence.models import (
    AgentJob,
    Child,
    Family,
    JobState,
    LearningSubmission,
    MediaObject,
    MediaState,
    SubmissionMedia,
    SubmissionState,
)
from push_kids.platform.database import Database
from push_kids.platform.errors import ForbiddenError
from push_kids.platform.time import utcnow

logger = logging.getLogger("push_kids.worker")

JOB_LEASE_DURATION = timedelta(minutes=5)
JOB_LEASE_WRITEBACK_RESERVE_SECONDS = 30
REVIEW_IDLE_POLL_SECONDS = 5.0


def stop_education_job(db: Session, scope: ActorScope, batch_id: str) -> None:
    """Called after the input owner has locked and checked the submission and current job."""
    job = db.scalar(
        select(AgentJob)
        .where(AgentJob.family_id == scope.family_id, AgentJob.submission_id == batch_id)
        .with_for_update()
    )
    submission = db.scalar(
        select(LearningSubmission)
        .where(
            LearningSubmission.id == batch_id,
            LearningSubmission.family_id == scope.family_id,
            LearningSubmission.child_id == scope.child_id,
        )
        .with_for_update()
    )
    if (
        not submission
        or (submission.family_id, submission.child_id, submission.id, submission.intake_actor)
        != (scope.family_id, scope.child_id, batch_id, scope.actor_id)
        or submission.state in (SubmissionState.cancelled.value, SubmissionState.confirmed.value)
        or (job and (job.family_id, job.submission_id) != (scope.family_id, batch_id))
    ):
        raise ForbiddenError("当前批次无法取消")
    if job and job.state in (JobState.running.value, JobState.queued.value):
        job.state = JobState.cancelled.value
        job.lease_until = None
    submission.state = SubmissionState.cancelled.value


def _lock_active_scope(db, family_id: str, child_id: str) -> bool:
    family = db.scalar(
        select(Family)
        .where(Family.id == family_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    child = db.scalar(
        select(Child)
        .where(Child.id == child_id, Child.family_id == family_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return (
        (family is None or family.status == "active") and child is not None and not child.deleting
    )


def _safe_job_diagnostic(exc: Exception, *, code: str, reason: str) -> str:
    """Persist only bounded static categories; never provider or child content."""
    raw_codes = (
        getattr(exc, "diagnostics", ())
        if isinstance(exc, StageFailure)
        else getattr(exc, "codes", ())
    )
    codes = safe_validation_codes(tuple(str(item) for item in raw_codes))
    rendered_codes = ",".join(codes) or "none"
    diagnostic = f"code={code};reason={reason}"
    if isinstance(exc, StageFailure):
        safe_stage = (
            exc.stage
            if exc.stage in {"extract", "group", "merge", "review", "match", "reuse"}
            else "pipeline"
        )
        safe_unit = (
            exc.unit
            if re.fullmatch(
                r"m[1-9]|t|group[01]|merge(?:-correction)?|review[01]|match|reuse|"
                r"materials|groups|empty_proposal|history_(?:queries|results|options|payload)|same_day_identity",
                exc.unit,
            )
            else "none"
        )
        diagnostic += f";stage={safe_stage};unit={safe_unit}"
    return (diagnostic + f";validation={rendered_codes}")[:300]


class AnalysisWorker:
    def __init__(
        self,
        database: Database,
        provider: AnalysisProvider,
        media_store: MediaStore,
        poll_seconds: float = 0.25,
        *,
        review_step: Callable[[], Awaitable[bool]] | None = None,
        completion_sink: AnalysisCompletionSink | None = None,
        mistake_sink: MistakeSink | None = None,
        mistake_extractor: MistakeExtractor | None = None,
        curriculum_context_reader: Callable[[Session, LearningSubmission], tuple[dict, bool]]
        | None = None,
    ) -> None:
        self.database = database
        self.provider = provider
        self.media_store = media_store
        self.poll_seconds = poll_seconds
        self._review_step = review_step
        self._completion_sink = completion_sink
        self.mistake_extractor = mistake_extractor
        self._mistake_sink = mistake_sink
        self._curriculum_context_reader = curriculum_context_reader
        self._review_task: asyncio.Task[tuple[float, int]] | None = None
        self._stop = asyncio.Event()
        self._last_cleanup = 0.0
        self._healthy = False
        self._running = False
        self._consecutive_failures = 0

    @property
    def is_ready(self) -> bool:
        return self._running and self._healthy and not self._stop.is_set()

    async def run(self) -> None:
        self._running = True
        self._healthy = False
        review_poll_at = 0.0
        review_failures = 0
        logger.info("worker_runtime_started")
        try:
            while not self._stop.is_set():
                try:
                    processed = await asyncio.to_thread(self.process_one)
                except Exception as exc:
                    self._healthy = False
                    self._consecutive_failures += 1
                    delay = min(30, 2 ** min(self._consecutive_failures - 1, 5))
                    logger.warning(
                        "worker_iteration_failed error_type=%s consecutive_failures=%s",
                        type(exc).__name__,
                        self._consecutive_failures,
                    )
                    await self._wait(delay)
                    continue
                self._healthy = True
                self._consecutive_failures = 0
                if not processed:
                    if self._review_step is not None and not self._stop.is_set():
                        review_task = self._review_task
                        if review_task is not None and review_task.done():
                            if review_task.cancelled():
                                review_poll_at = monotonic() + REVIEW_IDLE_POLL_SECONDS
                            else:
                                review_poll_at, review_failures = review_task.result()
                            self._review_task = None
                        if self._review_task is None and monotonic() >= review_poll_at:
                            self._review_task = asyncio.create_task(
                                self._process_review_step(self._review_step, review_failures)
                            )
                    await self._wait(self.poll_seconds)
        finally:
            self._running = False
            self._healthy = False
            if self._review_task is not None:
                self._cancel_review_step()
                with suppress(asyncio.CancelledError):
                    await self._review_task
                self._review_task = None
            logger.info("worker_runtime_stopped")

    async def _process_review_step(
        self, process_one: Callable[[], Awaitable[bool]], failures: int
    ) -> tuple[float, int]:
        try:
            processed = await process_one()
        except Exception as exc:
            failures += 1
            delay = min(30.0, REVIEW_IDLE_POLL_SECONDS * 2 ** min(failures - 1, 3))
            logger.warning(
                "review_material_iteration_failed error_type=%s consecutive_failures=%s",
                type(exc).__name__,
                failures,
            )
            return monotonic() + delay, failures
        return monotonic() + (0.0 if processed else REVIEW_IDLE_POLL_SECONDS), 0

    async def _wait(self, delay: float) -> None:
        with suppress(asyncio.TimeoutError):
            await asyncio.wait_for(self._stop.wait(), timeout=delay)

    def stop(self) -> None:
        self._stop.set()
        self._cancel_review_step()

    def _cancel_review_step(self) -> None:
        task = self._review_task
        if task is not None and not task.done() and not task.cancelling():
            task.cancel()

    def process_one(self) -> bool:
        if monotonic() - self._last_cleanup >= 60:
            self._last_cleanup = monotonic()
            try:
                expired_count = expire_stages(self.database)
                if expired_count:
                    logger.info("analysis_stage_expiry_cleanup count=%s", expired_count)
                self._cleanup_expired_media()
            except Exception as exc:
                logger.warning("media_cleanup_iteration_failed error_type=%s", type(exc).__name__)
        with self.database.session_factory() as db:
            now = utcnow()
            job = db.scalar(
                select(AgentJob)
                .where(
                    or_(
                        AgentJob.state == JobState.queued.value,
                        (AgentJob.state == JobState.running.value) & (AgentJob.lease_until < now),
                    ),
                    AgentJob.available_at <= now,
                    ~has_education_input(AgentJob.submission_id, AgentJob.family_id)
                    if db.info.get("education_schema_ready") is True
                    else true(),
                )
                .order_by(AgentJob.available_at, AgentJob.created_at, AgentJob.id)
                .limit(1)
                .with_for_update()
            )
            if job is None:
                return False
            submission = db.scalar(
                select(LearningSubmission)
                .where(LearningSubmission.id == job.submission_id)
                .with_for_update()
            )
            if submission is None or submission.state not in (
                SubmissionState.queued.value,
                SubmissionState.analyzing.value,
            ):
                job.state = JobState.cancelled.value
                db.commit()
                return True
            max_attempts = job.max_attempts or 3
            if (job.attempts or 0) >= max_attempts:
                job.state = JobState.failed.value
                job.error_message = (
                    "code=analysis_failed;reason=lease_recovery_exhausted;validation=none"
                )
                submission.state = SubmissionState.failed.value
                submission.error_code = "analysis_failed"
                submission.error_message = "分析暂时失败，请重试"
                db.commit()
                logger.warning(
                    "analysis_job_terminal_failed "
                    "job_id=%s attempt=%s max_attempts=%s stage=lease_recovery_exhausted",
                    job.id,
                    job.attempts,
                    max_attempts,
                )
                return True
            lease_recovery = job.state == JobState.running.value
            job.state = JobState.running.value
            job.attempts = (job.attempts or 0) + 1
            job.lease_until = now + JOB_LEASE_DURATION
            submission.state = SubmissionState.analyzing.value
            db.commit()
            # MySQL DATETIME can persist less precision than the Python value. Reload the
            # durable lease before keeping it as the late-result comparison token.
            db.refresh(job, attribute_names=["state", "attempts", "lease_until"])
            # The queue round trip succeeded; provider latency is not worker failure.
            self._healthy = True
            job_id, submission_id = job.id, submission.id
            family_id, child_id = str(submission.family_id), str(submission.child_id)
            attempt, lease = job.attempts, job.lease_until
            trace = AnalysisTrace(job_id=str(job_id or "unknown"), attempt=attempt)
            logger.info(
                "analysis_attempt_started job_id=%s attempt=%s max_attempts=%s lease_recovery=%s",
                job_id,
                attempt,
                max_attempts,
                int(lease_recovery),
            )
            stage = "media_query"
            try:
                stage_started = monotonic()
                logger.info(
                    "analysis_media_query_started job_id=%s attempt=%s",
                    job_id,
                    attempt,
                )
                media = list(
                    db.scalars(
                        select(SubmissionMedia)
                        .where(SubmissionMedia.submission_id == submission.id)
                        .order_by(
                            SubmissionMedia.sort_order,
                            SubmissionMedia.created_at,
                            SubmissionMedia.id,
                        )
                        .limit(9)
                    )
                )
                logger.info(
                    "analysis_media_query_completed "
                    "job_id=%s attempt=%s object_count=%s duration_ms=%s",
                    job_id,
                    attempt,
                    len(media),
                    int((monotonic() - stage_started) * 1000),
                )
                with ExitStack() as media_stack:
                    stage = "media_materialize"
                    stage_started = monotonic()
                    logger.info(
                        "analysis_media_materialize_started job_id=%s attempt=%s object_count=%s",
                        job_id,
                        attempt,
                        len(media),
                    )
                    image_paths = []
                    for item in media:
                        image_paths.append(
                            media_stack.enter_context(self.media_store.materialize(item.path or ""))
                        )
                    logger.info(
                        "analysis_media_materialize_completed "
                        "job_id=%s attempt=%s object_count=%s duration_ms=%s",
                        job_id,
                        attempt,
                        len(media),
                        int((monotonic() - stage_started) * 1000),
                    )

                    if submission.intake_kind == "mistake":
                        stage = "provider"
                        run_mistake(
                            db,
                            submission,
                            job,
                            image_paths,
                            self.mistake_extractor,
                            self._mistake_sink,
                            _lock_active_scope,
                        )
                        return True
                    stage = "context_build"
                    stage_started = monotonic()
                    logger.info(
                        "analysis_context_build_started job_id=%s attempt=%s",
                        job_id,
                        attempt,
                    )
                    frozen_context, authorized = (
                        self._curriculum_context_reader(db, submission)
                        if self._curriculum_context_reader is not None
                        else ({}, False)
                    )
                    data = build_analysis_input(
                        db,
                        submission,
                        image_paths,
                        frozen_curriculum=frozen_context,
                        intake_authorized=authorized,
                    )
                    fingerprint = material_fingerprint(data.text, image_paths)
                    repeated = repeated_material(db, submission, fingerprint)
                    logger.info(
                        "analysis_context_build_completed job_id=%s attempt=%s duration_ms=%s",
                        job_id,
                        attempt,
                        int((monotonic() - stage_started) * 1000),
                    )
                    # End the read transaction before the external provider call.
                    db.rollback()

                    stage = "provider"
                    stage_started = monotonic()
                    logger.info(
                        "analysis_provider_started job_id=%s attempt=%s",
                        job_id,
                        attempt,
                    )
                    if not family_id or not child_id:
                        raise AnalysisInputError("submission analysis scope is incomplete")
                    checkpoints = (
                        StageCheckpoints(
                            self.database,
                            family_id,
                            child_id,
                            str(submission_id),
                            str(job_id),
                            attempt,
                            lease,
                        )
                        if callable(getattr(self.provider, "generate_stage", None))
                        else None
                    )
                    provider_time_budget_seconds = (
                        max(
                            0.0,
                            (lease - utcnow()).total_seconds()
                            - JOB_LEASE_WRITEBACK_RESERVE_SECONDS,
                        )
                        if lease is not None
                        else 0.0
                    )
                    proposal = AnalysisAgentRunner(self.database, self.provider).run(
                        data,
                        family_id=family_id,
                        child_id=child_id,
                        trace=trace,
                        time_budget_seconds=provider_time_budget_seconds,
                        checkpoints=checkpoints,
                    )
                    logger.info(
                        "analysis_provider_completed job_id=%s attempt=%s duration_ms=%s",
                        job_id,
                        attempt,
                        int((monotonic() - stage_started) * 1000),
                    )

                    if repeated:
                        proposal.uncertainties = [
                            "这份材料与近期提交完全相同，请核对是否为新的学习记录；本次不自动标记Todo完成。"
                        ] + proposal.uncertainties[:19]
                        proposal.todo_matches = []
                    data.validate_proposal(proposal)
                    if not data.grade or not data.recent_learning:
                        proposal.uncertainties = (
                            proposal.uncertainties
                            + ["年级或已确认历史不完整，请核对知识点粒度；未推断学习阶段。"]
                        )[-20:]
                    # Material paths remain alive, and there is no DB transaction during I/O.
                    acceptance_deadline = monotonic() + max(
                        0.0,
                        (lease - utcnow()).total_seconds() - JOB_LEASE_WRITEBACK_RESERVE_SECONDS,
                    )
                    proposal, acceptance = asyncio.run(
                        accept_proposal(
                            data,
                            proposal,
                            getattr(self.provider, "acceptance_provider", None),
                            acceptance_deadline,
                            trace,
                        )
                    )

                stage = "writeback"
                scope_active = _lock_active_scope(db, family_id, child_id)
                stage_started = monotonic()
                logger.info(
                    "analysis_writeback_started job_id=%s attempt=%s",
                    job_id,
                    attempt,
                )
                job = db.scalar(
                    select(AgentJob)
                    .where(AgentJob.id == job_id)
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
                submission = db.scalar(
                    select(LearningSubmission)
                    .where(LearningSubmission.id == submission_id)
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
                if (
                    job is None
                    or not scope_active
                    or lease is None
                    or lease <= utcnow()
                    or submission is None
                    or job.state != JobState.running.value
                    or job.attempts != attempt
                    or job.lease_until != lease
                    or submission.state != SubmissionState.analyzing.value
                ):
                    db.rollback()
                    logger.warning(
                        "analysis_writeback_skipped job_id=%s attempt=%s reason=lease_changed",
                        job_id,
                        attempt,
                    )
                    return True
                # A post-provider mutation (for example repeated-material protection) must
                # not turn an otherwise valid result into an empty confirmable proposal.
                data.validate_proposal(proposal)
                stored = proposal.model_dump()
                curriculum_notes = proposal.curriculum_notes()
                stored[ACCEPTANCE_KEY] = acceptance.model_dump(mode="json")
                stored[MATERIAL_FINGERPRINT_KEY] = fingerprint
                if proposal._photo_identities:
                    stored[PHOTO_BINDINGS_KEY] = {
                        point.photo_binding_fingerprint(): proposal._photo_identities[i]
                        for i, point in enumerate(proposal.knowledge_points)
                        if i in proposal._photo_identities
                    }
                submission.proposal_json = curriculum_snapshot_json(stored, curriculum_notes)
                if self._completion_sink and self._completion_sink(
                    db, job, submission, proposal, attempt, lease
                ):
                    return True
                prepare_review_materials(db, submission, proposal)
                submission.state = SubmissionState.pending_confirmation.value
                submission.error_code = None
                submission.error_message = None
                job.state = JobState.succeeded.value
                purge_stages(db, str(submission.family_id), submission_id=submission.id)
                db.commit()
                logger.info(
                    "analysis_writeback_completed job_id=%s attempt=%s duration_ms=%s",
                    job_id,
                    attempt,
                    int((monotonic() - stage_started) * 1000),
                )
            except SQLAlchemyError as exc:
                # A failed commit can have an unknown outcome. Preserve the durable lease
                # and let a fresh session recover it instead of overwriting the job state.
                db.rollback()
                logger.warning(
                    "analysis_job_failed "
                    "job_id=%s attempt=%s max_attempts=%s stage=%s error_type=%s",
                    job_id,
                    attempt,
                    max_attempts,
                    stage,
                    type(exc).__name__,
                )
                raise
            except Exception as exc:
                db.rollback()
                scope_active = _lock_active_scope(db, family_id, child_id)
                job = db.scalar(
                    select(AgentJob)
                    .where(AgentJob.id == job_id)
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
                submission = db.scalar(
                    select(LearningSubmission)
                    .where(LearningSubmission.id == submission_id)
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
                if (
                    job is None
                    or not scope_active
                    or lease is None
                    or lease <= utcnow()
                    or submission is None
                    or job.state != JobState.running.value
                    or job.attempts != attempt
                    or job.lease_until != lease
                    or submission.state != SubmissionState.analyzing.value
                ):
                    db.rollback()
                    logger.warning(
                        "analysis_failure_writeback_skipped "
                        "job_id=%s attempt=%s stage=%s reason=lease_changed",
                        job_id,
                        attempt,
                        stage,
                    )
                    return True
                if (
                    stage == "context_build"
                    and isinstance(exc, ForbiddenError)
                    and self._completion_sink
                    and self._completion_sink(db, job, submission, None, attempt, lease)
                ):
                    # The learning owner rechecked the author under the active lease.
                    return True
                logger.warning(
                    "analysis_job_failed "
                    "job_id=%s attempt=%s max_attempts=%s stage=%s error_type=%s",
                    job.id,
                    job.attempts,
                    job.max_attempts or 3,
                    stage,
                    type(exc).__name__,
                )
                disposition = analysis_failure_disposition(exc)
                message = disposition.public_message
                terminal_code = disposition.code
                job.error_message = _safe_job_diagnostic(
                    exc,
                    code=disposition.code,
                    reason=disposition.reason,
                )
                if disposition.retryable and (job.attempts or 0) < (job.max_attempts or 3):
                    job.state = JobState.queued.value
                    delay = job.attempts or 1
                    if isinstance(exc, StageFailure):
                        from random import uniform

                        delay = max(exc.retry_after, min(60, 2**delay) + uniform(0, 1))
                    job.available_at = utcnow() + timedelta(seconds=delay)
                    submission.state = SubmissionState.queued.value
                else:
                    job.state = JobState.failed.value
                    submission.state = SubmissionState.failed.value
                    submission.error_code = terminal_code
                    submission.error_message = message
                    if (
                        isinstance(exc, StageFailure)
                        and not exc.retryable
                        and (exc.reason, exc.stage, exc.unit)
                        in {("quality", "review", "review1"), ("validation", "reuse", "reuse")}
                    ):
                        cleanup_count = purge_decision_stages(
                            db, family_id, child_id, str(submission.id)
                        )
                        trace.info(
                            "analysis_stage_cleanup",
                            stage=exc.stage,
                            unit=exc.unit,
                            cleanup_count=cleanup_count,
                            reason=exc.reason,
                            revision=PIPELINE_REVISION,
                        )
                outcome = job.state
                db.commit()
                event = (
                    "analysis_job_requeued"
                    if outcome == JobState.queued.value
                    else "analysis_job_terminal_failed"
                )
                logger.warning(
                    "%s job_id=%s attempt=%s max_attempts=%s stage=%s "
                    "retryable=%s reason=%s error_code=%s",
                    event,
                    job_id,
                    attempt,
                    max_attempts,
                    stage,
                    int(disposition.retryable),
                    disposition.reason,
                    disposition.code,
                )
            return True

    def _cleanup_expired_media(self) -> None:
        if not isinstance(self.media_store, WeChatCloudMediaStore):
            return
        with self.database.session_factory() as db:
            cleanup_candidates = list(
                db.scalars(
                    select(MediaObject)
                    .join(LearningSubmission, MediaObject.submission_id == LearningSubmission.id)
                    .where(
                        MediaObject.family_id == LearningSubmission.family_id,
                        # A cancelled input can still own committed answers on a shared page.
                        ~has_education_input(
                            LearningSubmission.id,
                            LearningSubmission.family_id,
                            LearningSubmission.child_id,
                        )
                        if db.info.get("education_schema_ready") is True
                        else true(),
                        or_(
                            MediaObject.state == "retiring",
                            (
                                (MediaObject.state == MediaState.ticketed.value)
                                & (MediaObject.expires_at <= utcnow())
                            ),
                            (
                                (MediaObject.state == MediaState.claimed.value)
                                & (LearningSubmission.state == SubmissionState.cancelled.value)
                            ),
                        ),
                    )
                    .order_by(MediaObject.expires_at)
                    .limit(20)
                    .with_for_update()
                )
            )
            for item in cleanup_candidates:
                storage_ref = item.storage_ref or item.storage_path
                if not storage_ref:
                    continue
                self.database.require_current_schema(db)
                try:
                    self.media_store.delete(storage_ref)
                except Exception:
                    logger.warning(
                        "media_cleanup_failed media_id=%s state=%s",
                        item.id,
                        item.state,
                    )
                    continue
                item.state = MediaState.deleted.value
            db.commit()
