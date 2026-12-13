"""Bind the legacy learning intent and the frozen input without starting a second worker."""

import json
from collections.abc import Callable, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.learning import intake
from push_kids.learning.education_contracts import LearningStart
from push_kids.learning.education_models import AggregateRow
from push_kids.learning.education_service import (
    Operations,
    SelectionConflict,
    StaleRevision,
    authorize,
    batch_counts,
)
from push_kids.learning.intake_models import LearningIntent
from push_kids.learning.schemas import IntakeOptions
from push_kids.material_analysis import service as material
from push_kids.material_analysis.contracts import (
    ActorScope,
    Batch,
    InputBinding,
    Retry,
    SourceSnapshot,
    Version,
)
from push_kids.persistence.models import LearningSubmission
from push_kids.platform.context import RequestContext, revalidate_write_context
from push_kids.platform.errors import ConflictError, ForbiddenError, NotFoundError
from push_kids.platform.time import utcnow

Snapshots = Callable[[Session, ActorScope, str, int], Sequence[SourceSnapshot]]
Enqueue = Callable[[Session, ActorScope, str, int, tuple[str, ...]], None]
RetryMistake = Callable[[Session, ActorScope, str, str, Retry], Batch]


class Unavailable(ConflictError):
    code = "capability_unavailable"


def _freeze(
    db: Session,
    actor: ActorScope,
    sub: LearningSubmission,
    intent: LearningIntent,
    pages: Sequence[SourceSnapshot],
    enqueue: Enqueue,
) -> None:
    if len(pages) != intent.media_count or len(pages) > 9 or intent.phase != "uploading":
        raise SelectionConflict("上传数量与原计划不一致")
    if (
        (intent.family_id, intent.child_id, intent.actor_id, intent.submission_id)
        != (actor.family_id, actor.child_id, actor.actor_id, sub.id)
        or not intent.expires_at
        or intent.expires_at <= utcnow()
    ):
        raise StaleRevision("上传授权已失效")
    material_key = intake.material_key(
        sub,
        json.loads(str(intent.context_json)),
        [page.content_digest for page in pages],
        str(intent.event_nonce) if intent.event_nonce else None,
    )
    if db.scalar(
        select(LearningIntent.submission_id)
        .where(
            LearningIntent.family_id == actor.family_id,
            LearningIntent.child_id == actor.child_id,
            LearningIntent.material_key == material_key,
            LearningIntent.submission_id != sub.id,
        )
        .limit(1)
        .with_for_update()
    ):
        raise SelectionConflict("相同材料已登记，请明确是否另记一次")
    intent.material_key = material_key
    intent.phase = "analyzing"
    intent.input_digest = intake.digest(
        [intent.input_digest, [p.model_dump(mode="json") for p in pages]]
    )
    binding = InputBinding.model_validate(
        dict(
            batch_id=sub.id,
            revision=1,
            actor=actor,
            proposal_revision=0,
            occurred_at=sub.occurred_at,
            created_at=sub.created_at,
            kind="learning",
            authorization=intent.save_mode,
            digest=intent.input_digest,
        )
    )
    material.freeze_input(db, binding, pages, text=str(sub.input_text) if sub.input_text else None)
    enqueue(db, actor, binding.batch_id, 1, ())


def _retry_ids(db: Session, actor: ActorScope, input_id: str, batch: Batch) -> tuple[str, ...]:
    from push_kids.learning.education_contracts import AggregateDetail
    from push_kids.learning.education_service import aggregate_view

    rows = db.scalars(
        select(AggregateRow)
        .where(
            AggregateRow.family_id == actor.family_id,
            AggregateRow.child_id == actor.child_id,
            AggregateRow.input_id == input_id,
            AggregateRow.proposal_revision == batch.proposal_revision,
            AggregateRow.state != "stale",
        )
        .order_by(AggregateRow.id)
        .limit(401)
        .with_for_update()
    ).all()
    if len(rows) > 400:
        raise SelectionConflict("重试范围过大")
    eligible: set[str] = set()
    blocked: set[str] = set()
    for row in rows:
        detail = AggregateDetail.model_validate_json(row.summary)
        retryable = (
            row.state in {"needs_confirmation", "proposed"}
            and detail.draft_revision == 0
            and detail.lookup in {"lookup_unavailable", "lookup_budget_exhausted"}
        )
        target = eligible if retryable else blocked
        cursor = None
        while True:
            page = aggregate_view(
                db,
                actor,
                batch.batch_id,
                batch.revision,
                row.id,
                section="members",
                cursor=cursor,
                limit=50,
            )
            target.update(m.question_id for m in page.items)
            cursor = page.next_cursor
            if not cursor:
                break
    return tuple(sorted(eligible - blocked))


def submit(
    db: Session,
    context: RequestContext,
    actor: ActorScope,
    registry: Operations,
    operation_id: str,
    body: LearningStart | Version | Retry,
    *,
    batch_id: str | None = None,
    enqueue: Enqueue | None = None,
    snapshots: Snapshots | None = None,
    retry_mistake: RetryMistake | None = None,
    allow_auto: bool = False,
) -> Batch:
    try:
        if (context.family_id, context.member_id or "local") != (actor.family_id, actor.actor_id):
            raise ForbiddenError("当前身份不可用")
        # Existing uploads/retries are locked below. New starts must still pass
        # intake.start's active-child check after original-key replay.
        authorize(db, actor, write=True, existing_learning=True)
        revalidate_write_context(db, context)
        path = f"/api/v1/children/{actor.child_id}/education"
        payload = body.model_dump(mode="json")
        if isinstance(body, LearningStart):
            command = "startLearning"
            path += "/learning-batches"
            resource_id = actor.child_id
        else:
            if not batch_id:
                raise NotFoundError("未找到材料")
            sub, _ = material.lock_batch(db, actor, batch_id)
            if sub.intake_kind != "learning":
                if isinstance(body, Retry) and sub.intake_kind == "mistake" and retry_mistake:
                    return retry_mistake(db, actor, batch_id, operation_id, body)
                raise NotFoundError("未找到学习批次")
            if sub.intake_actor != actor.actor_id:
                raise ForbiddenError("请由发起人操作")
            command = "retryPending" if isinstance(body, Retry) else "finalizeLearning"
            suffix = "retry" if isinstance(body, Retry) else "finalize"
            path += f"/batches/{batch_id}/{suffix}"
            resource_id = batch_id
            if isinstance(body, Retry):
                payload["question_ids"].sort()
        op = registry.claim(
            db,
            **actor.model_dump(),
            operation_id=operation_id,
            command=command,
            resource_id=resource_id,
            method="POST",
            path=path,
            payload=payload,
        )
        if op.replayed:
            result = Batch.model_validate(op.response)
            material.current_batch(
                db, actor, result.batch_id, counts=lambda db, i: batch_counts(db, actor, i)
            )
            return result
        if not enqueue:
            raise Unavailable("暂未启用材料处理")
        if isinstance(body, LearningStart):
            if body.occurred_at > utcnow():
                raise ValueError("发生时间不能在未来")
            if (body.expected_media_count and not snapshots) or (
                body.save_mode == "auto" and not allow_auto
            ):
                raise Unavailable("当前录入方式未开放")
            sub = LearningSubmission(
                family_id=actor.family_id,
                child_id=actor.child_id,
                intake_actor=actor.actor_id,
                occurred_at=body.occurred_at,
                input_text=body.input_text,
                source="photo" if body.expected_media_count else "manual",
            )
            options = IntakeOptions(
                save_mode=body.save_mode,
                save_intent=body.save_intent,
                input_revision=1,
                record_another_event=body.record_another_event,
            )
            # Use the existing non-committing staging branch. This operation owns the only commit.
            staged = intake.start(
                db,
                context,
                sub,
                options,
                intake.digest(["edu.2", op.row_id]),
                allow_auto,
                expected=body.expected_media_count,
                deferred=True,
            )
            if staged is not sub:
                raise SelectionConflict("请核对原始录入")
            batch_id = str(sub.id)
            if body.expected_media_count:
                material.begin_upload(
                    db,
                    actor,
                    batch_id,
                    expected_media_count=body.expected_media_count,
                    authorization=body.save_mode,
                )
            else:
                intent = intake.get_intent(db, actor.family_id, batch_id, lock=True)
                if not intent:
                    raise NotFoundError("学习意图不可用")
                _freeze(db, actor, sub, intent, [], enqueue)
        elif isinstance(body, Retry):
            assert batch_id
            input_id, batch = material.batch_snapshot(
                db,
                actor,
                batch_id,
                body.expected_revision,
                lock=True,
                counts=lambda db, i: batch_counts(db, actor, i),
            )
            # Unknown location shards have no question IDs yet. Only 01 can prove a
            # failed shard, remaining budget and retry lease from the frozen run ledger.
            unresolved_scan = (
                not body.question_ids
                and batch.phase in {"partial", "failed"}
                and batch.issue in {"provider_timeout", "service_failure"}
            )
            eligible = () if unresolved_scan else _retry_ids(db, actor, input_id, batch)
            material.queue_retry(
                db,
                actor,
                batch_id,
                body,
                expected_cancel_revision=batch.cancel_revision,
                eligible_question_ids=eligible,
            )
            enqueue(
                db, actor, batch_id, batch.revision, tuple(sorted(body.question_ids)) or eligible
            )
        else:
            assert batch_id
            # An upload reservation is not a frozen input. Replays have already returned.
            # authorize and lock_batch hold this exact child row until commit.
            authorize(db, actor, write=True, existing_learning=False)
            if not snapshots:
                raise Unavailable("暂未启用照片录入")
            intent = intake.get_intent(db, actor.family_id, batch_id, lock=True)
            if (
                not intent
                or intent.phase != "uploading"
                or body.expected_revision != 1
                or not intent.media_count
            ):
                raise StaleRevision("上传计划已变化")
            _freeze(db, actor, sub, intent, snapshots(db, actor, batch_id, 1), enqueue)
        _, result = material.current_batch(
            db, actor, batch_id, counts=lambda db, i: batch_counts(db, actor, i)
        )
        registry.advance(
            db, op, state="committed", status=202, response=result.model_dump(mode="json")
        )
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise
