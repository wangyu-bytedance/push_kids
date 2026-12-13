"""Leased provider work, cumulative attempt budgets and proposal publication."""

from collections.abc import Sequence
from datetime import datetime
from typing import get_args

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from push_kids.material_analysis.access import (
    _increment,
    _lease,
    _pages,
    active_input,
    lock_batch,
    scoped,
)
from push_kids.material_analysis.contracts import (
    ActorScope,
    Continuation,
    InputBinding,
    Issue,
    Retry,
)
from push_kids.material_analysis.evidence import (
    QuestionEvidence,
    source_adapter,
)
from push_kids.material_analysis.location import marker
from push_kids.material_analysis.models import (
    MaterialInput,
    MaterialQuestion,
    MaterialRun,
    MaterialSource,
)
from push_kids.material_analysis.nodes import insert_nodes
from push_kids.material_analysis.queries import NeedsSplit, StaleRevision
from push_kids.material_analysis.target_completion import completion_row
from push_kids.platform.errors import ForbiddenError, NotFoundError
from push_kids.platform.time import utcnow


def _running_shard(
    db: Session,
    binding: InputBinding,
    item: MaterialInput,
    job_id: str,
    attempt: int,
    lease: datetime,
    shard: int,
    fingerprint: str,
) -> MaterialRun | None:
    run = db.scalar(
        select(MaterialRun)
        .where(
            scoped(MaterialRun, binding.actor),
            MaterialRun.input_id == item.id,
            MaterialRun.stage == "locate",
            MaterialRun.shard == shard,
            MaterialRun.fingerprint == fingerprint,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not run or run.job_id != job_id or run.fingerprint != fingerprint:
        raise StaleRevision("分片未登记")
    if run.state == "succeeded":
        return None
    if run.generation != attempt or run.state != "running" or run.lease_until != lease:
        raise StaleRevision("分片已失效")
    return run


def fail_shard(
    db: Session,
    binding: InputBinding,
    *,
    job_id: str,
    attempt: int,
    lease: datetime,
    shard: int,
    fingerprint: str,
    issue: Issue,
) -> None:
    if issue not in {
        "provider_timeout",
        "service_failure",
        "invalid_result",
        "invalid_evidence",
        "budget_exhausted",
        "needs_split",
    }:
        raise ValueError("invalid_input")
    item = _lease(db, binding, job_id, attempt, lease)
    run = _running_shard(db, binding, item, job_id, attempt, lease, shard, fingerprint)
    if run is None:
        raise StaleRevision("分片已经完成")
    run.issue = issue
    run.state = "failed"
    run.lease_until = None
    db.flush()


_TRANSIENT = {"provider_timeout", "service_failure"}
_HARD_PRIORITY = ("budget_exhausted", "lookup_budget_exhausted", "needs_split")
_HARD = frozenset(_HARD_PRIORITY)


def _failure_reason(
    db: Session, scope: ActorScope, item: MaterialInput, issue: Issue | None
) -> str | None:
    """Reduce the whole locked ledger, independent of shard order. Never rewrite its errors."""
    r = MaterialRun
    allowed = get_args(Issue)
    states = db.execute(
        select(r.state, r.issue)
        .where(scoped(r, scope), r.input_id == item.id, r.state != "succeeded")
        .distinct()
        .limit(len(allowed) + 1)
    ).all()
    if any(state != "failed" or code not in allowed for state, code in states):
        raise StaleRevision("仍有分片未结束")
    reasons = {code for _, code in states if code is not None}
    if issue:
        reasons.add(issue)
    if item.continuation:
        # The boundary already attached to a successful shard remains authoritative.
        return Continuation.model_validate_json(item.continuation).reason
    for code in (
        *_HARD_PRIORITY,
        "invalid_result",
        "invalid_evidence",
        "provider_timeout",
        "service_failure",
    ):
        if code in reasons:
            return code
    return issue or min(reasons, default=None)


def _boundary(
    db: Session,
    scope: ActorScope,
    item: MaterialInput,
    last: MaterialQuestion | None,
    reason: str | None,
    supplied: Continuation | None,
) -> str | None:
    prior = Continuation.model_validate_json(item.continuation) if item.continuation else None
    if prior and supplied and prior != supplied:
        raise StaleRevision("不可覆盖已发布的续点")
    boundary = prior or supplied
    if not boundary and reason not in _HARD:
        return reason
    ref_json = (
        db.scalar(
            select(MaterialSource.source_ref)
            .where(scoped(MaterialSource, scope), MaterialSource.question_row_id == last.id)
            .order_by(MaterialSource.ordinal.desc())
            .limit(1)
        )
        if last
        else None
    )
    ref = source_adapter.validate_json(ref_json) if ref_json else None
    position = (
        last.reading_order if last else 0,
        ref.page_ordinal if ref else None,
        ref.source_id if ref else None,
    )
    if not boundary:
        boundary = Continuation.model_validate(
            dict(
                last_reading_order=position[0],
                page_ordinal=position[1],
                after_source_id=position[2],
                reason=reason,
                action="split_material" if reason == "needs_split" else "narrow_scope",
                remaining_unknown=True,
            )
        )
    if (
        (boundary.last_reading_order, boundary.page_ordinal, boundary.after_source_id) != position
        or (reason in _HARD and reason != boundary.reason)
        or not boundary.remaining_unknown
    ):
        raise ValueError("invalid_evidence")
    item.continuation = boundary.model_dump_json()
    return boundary.reason


def finish_analysis(
    db: Session,
    binding: InputBinding,
    *,
    job_id: str,
    attempt: int,
    lease: datetime,
    expected_cancel_revision: int,
    issue: Issue | None = None,
    continuation: Continuation | None = None,
    verified_targets: tuple[tuple[int, str, str], ...] | None = None,
) -> str:
    """Publish before releasing the job. Only the host that checked the full original
    plan against the successful results and staged targets may pass verified_targets.
    """
    item = _lease(db, binding, job_id, attempt, lease)
    scope = binding.actor
    _pages(db, scope, item)
    if issue is not None and issue not in get_args(Issue):
        raise ValueError("invalid_input")
    failure = _failure_reason(db, scope, item, issue)
    q = MaterialQuestion
    last = db.scalar(
        select(q)
        .where(scoped(q, scope), q.input_id == item.id)
        .order_by(q.reading_order.desc())
        .limit(1)
    )
    problem = db.scalar(
        select(q.issue)
        .where(scoped(q, scope), q.input_id == item.id, q.issue.is_not(None))
        .order_by(q.reading_order)
        .limit(1)
    )
    reason = _boundary(
        db,
        scope,
        item,
        last,
        failure or problem,
        continuation,
    )
    completion = None
    if verified_targets is not None:
        if (
            binding.kind != "learning"
            or not last
            or failure
            or item.issue
            or item.continuation
            or (reason and (reason != "no_learning_target" or verified_targets))
        ):
            raise StaleRevision("目标阶段尚未完整完成")
        completion = completion_row(db, scope, item, job_id, attempt, verified_targets)
    elif last and not reason and item.authorization == "auto":
        reason = "not_checked"
    if not last and not reason:
        raise ValueError("invalid_result")
    if item.proposal_revision >= 2147483647 or lease <= utcnow():
        raise StaleRevision("任务已失效")
    _increment(db, scope, item, expected_cancel_revision)
    if completion is not None:
        db.add(completion)
    item.issue = reason
    if last:
        item.proposal_revision += 1
        item.phase = "partial" if reason else "ready"
    else:
        item.phase = "failed"
    db.flush()
    return item.phase


def publish_shard(
    db: Session,
    binding: InputBinding,
    *,
    job_id: str,
    attempt: int,
    lease: datetime,
    shard: int,
    fingerprint: str,
    nodes: Sequence[QuestionEvidence],
    continuation: Continuation | None = None,
) -> bool:
    """Return False only for the same completed work. Caller commits with job progress."""
    if not 1 <= len(nodes) <= 20 or not 1 <= shard <= 400:
        raise NeedsSplit("请拆分题目")
    item = _lease(db, binding, job_id, attempt, lease)
    pages = _pages(db, binding.actor, item)
    run = _running_shard(db, binding, item, job_id, attempt, lease, shard, fingerprint)
    if run is None:
        return False
    if item.continuation or marker(db, binding.actor, item):
        raise StaleRevision("定位范围已终止")
    if continuation and not continuation.remaining_unknown:
        raise ValueError("invalid_evidence")
    insert_nodes(db, binding.actor, item, pages, nodes)
    if lease <= utcnow():
        raise StaleRevision("任务已过期")
    run.state = "succeeded"
    run.lease_until = None
    if item.issue in _TRANSIENT:
        db.flush()
        if not db.scalar(
            select(MaterialRun.id)
            .where(
                scoped(MaterialRun, binding.actor),
                MaterialRun.input_id == item.id,
                MaterialRun.stage == "locate",
                MaterialRun.state != "succeeded",
            )
            .limit(1)
        ):
            item.issue = None
    if continuation:
        last = nodes[-1][1]
        if (
            continuation.last_reading_order,
            continuation.page_ordinal,
            continuation.after_source_id,
        ) != (
            nodes[-1][0].reading_order,
            last[-1].page_ordinal if last else None,
            last[-1].source_id if last else None,
        ):
            raise ValueError("invalid_evidence")
        item.continuation = continuation.model_dump_json()
        item.issue = continuation.reason
    db.flush()
    return True


def _check_budget(
    db: Session, scope: ActorScope, batch_id: str, learning: bool, amounts: list[int]
) -> None:
    r = MaterialRun
    totals = db.execute(
        select(
            *(
                func.coalesce(func.sum(col), 0)
                for col in (
                    r.model_calls,
                    r.input_tokens,
                    r.output_tokens,
                    r.cost_fen,
                    r.elapsed_ms,
                )
            )
        )
        .join(MaterialInput, r.input_id == MaterialInput.id)
        .where(
            scoped(r, scope),
            scoped(MaterialInput, scope),
            MaterialInput.submission_id == batch_id,
        )
    ).one()
    caps = [30 if learning else 20, 240000, 64000, 300, 240000 if learning else 90000]
    if any(t + n > cap for t, n, cap in zip(totals, amounts, caps, strict=True)):
        raise ValueError("budget_exhausted")


def queue_retry(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    body: Retry,
    *,
    expected_cancel_revision: int,
    eligible_question_ids: Sequence[str],
) -> int:
    """The domain first locks and identifies unresolved work. The job owner requeues it."""
    sub, job = lock_batch(db, scope, batch_id)
    item = active_input(db, scope, batch_id)
    if item.actor_id != scope.actor_id or sub.intake_actor != scope.actor_id:
        raise ForbiddenError("请由发起人重试")
    if (
        item.revision != body.expected_revision
        or item.phase not in ("ready", "partial", "failed")
        or not job
        or job.state not in ("failed", "succeeded")
        or job.attempts is None
        or job.max_attempts is None
        or job.attempts >= min(job.max_attempts, 3)
        or job.submission_id != batch_id
        or job.family_id != scope.family_id
        or item.issue in _HARD | {"invalid_result", "invalid_evidence"}
        or item.continuation
    ):
        raise StaleRevision("当前材料不可重试")
    _pages(db, scope, item)
    if len(eligible_question_ids) > 100 or not set(body.question_ids) <= set(eligible_question_ids):
        raise StaleRevision("重试范围已变化")
    ids = body.question_ids or eligible_question_ids
    q = MaterialQuestion
    r = MaterialRun
    pending = list(
        db.scalars(
            select(r)
            .where(
                scoped(r, scope), r.input_id == item.id, r.stage == "locate", r.state != "succeeded"
            )
            .limit(31)
            .with_for_update()
        )
    )
    if pending and (
        body.question_ids
        or item.issue not in _TRANSIENT
        or len(pending) > 30
        or any(
            row.state != "failed"
            or row.issue not in _TRANSIENT
            or row.job_id != job.id
            or row.generation > job.attempts
            or not 1 <= row.attempts < 3
            for row in pending
        )
        or marker(db, scope, item)
    ):
        raise StaleRevision("未定位分片不可重试")
    if ids:
        actual = set(
            db.scalars(
                select(q.question_id)
                .where(scoped(q, scope), q.input_id == item.id, q.question_id.in_(ids))
                .limit(101)
            )
        )
        if actual != set(ids):
            raise NotFoundError("重试题目不可用")
    elif not pending:
        raise StaleRevision("没有可重试项")
    # The run stores cumulative reservations. Recheck the previous per-call envelope
    # before queueing, then reserve the actual bound again before any provider I/O.
    amounts = [1, 1, 1, 1, 1]
    if pending:
        amounts = [len(pending), 0, 0, 0, 0]
        for row in pending:
            for index, total in enumerate(
                (row.input_tokens, row.output_tokens, row.cost_fen, row.elapsed_ms), 1
            ):
                amounts[index] += (total + row.attempts - 1) // row.attempts
    _check_budget(db, scope, batch_id, sub.intake_kind == "learning", amounts)
    version = _increment(db, scope, item, expected_cancel_revision)
    if item.phase == "ready":
        item.phase = "partial"
        db.flush()
    item.phase = "queued"
    if not pending:
        item.issue = None
    db.flush()
    return version


def resume_analysis(
    db: Session, binding: InputBinding, *, job_id: str, attempt: int, lease: datetime
) -> None:
    """Resume with persisted evidence. Provider requests still require separate reservations."""
    item = _lease(db, binding, job_id, attempt, lease)
    _pages(db, binding.actor, item)
    known = db.scalar(
        select(MaterialQuestion.id)
        .where(scoped(MaterialQuestion, binding.actor), MaterialQuestion.input_id == item.id)
        .limit(1)
    )
    if (
        not known
        or item.issue
        or item.continuation
        or item.phase != "queued"
        or (lease - utcnow()).total_seconds() <= 30
    ):
        raise StaleRevision("没有可恢复的题目")
    _check_budget(db, binding.actor, binding.batch_id, binding.kind == "learning", [1, 1, 1, 1, 1])
    item.phase = "processing"
    db.flush()


def reserve_shard(
    db: Session,
    binding: InputBinding,
    *,
    job_id: str,
    attempt: int,
    lease: datetime,
    shard: int,
    fingerprint: str,
    input_tokens: int,
    output_tokens: int,
    cost_fen: int,
    elapsed_ms: int,
) -> bool:
    """Reserve an upper bound before a single locate call. Commit before provider I/O."""
    if (
        any(
            type(v) is not int or v <= 0
            for v in (attempt, shard, input_tokens, output_tokens, cost_fen, elapsed_ms)
        )
        or attempt > 3
        or shard > 400
        or input_tokens + output_tokens > 32768
        or output_tokens > 4096
        or elapsed_ms > 30000
        or len(fingerprint) != 64
        or not all(c in "0123456789abcdef" for c in fingerprint)
    ):
        raise ValueError("invalid_input")
    scope = binding.actor
    item = _lease(db, binding, job_id, attempt, lease)
    _pages(db, scope, item)
    r = MaterialRun
    prior = db.scalar(
        select(r)
        .where(scoped(r, scope), r.input_id == item.id, r.stage == "locate", r.shard == shard)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if prior:
        if prior.job_id != job_id or prior.fingerprint != fingerprint:
            raise StaleRevision("分片内容已变化")
        if prior.state == "succeeded":
            return False
        if not (
            prior.state == "running"
            and prior.generation < attempt
            or prior.state == "failed"
            and prior.issue in {"provider_timeout", "service_failure"}
            and prior.generation < attempt
        ):
            raise StaleRevision("分片不可重复领取")
    elif item.issue or db.scalar(
        select(r.id)
        .where(
            scoped(r, scope),
            r.input_id == item.id,
            r.stage == "locate",
            (r.generation != attempt) | (r.attempts > 1),
        )
        .limit(1)
        .with_for_update()
    ):
        # Before reclaim, the old generation identifies the original set. After the
        # last reclaim, its cumulative attempts still prove this is a retry.
        raise StaleRevision("只能重试原定位分片")
    if item.continuation or marker(db, scope, item):
        raise StaleRevision("定位范围已终止")
    _check_budget(
        db,
        scope,
        binding.batch_id,
        binding.kind == "learning",
        [1, input_tokens, output_tokens, cost_fen, elapsed_ms],
    )
    if (lease - utcnow()).total_seconds() < 30 + elapsed_ms / 1000:
        raise ValueError("budget_exhausted")
    if prior is None:
        prior = r(
            family_id=scope.family_id,
            child_id=scope.child_id,
            input_id=item.id,
            job_id=job_id,
            stage="locate",
            shard=shard,
            fingerprint=fingerprint,
            attempts=0,
            input_tokens=0,
            output_tokens=0,
            model_calls=0,
            lookup_calls=0,
            elapsed_ms=0,
            cost_fen=0,
        )
        db.add(prior)
    prior.generation = attempt
    prior.attempts += 1
    prior.lease_until = lease
    prior.state = "running"
    prior.issue = None
    prior.model_calls += 1
    prior.input_tokens += input_tokens
    prior.output_tokens += output_tokens
    prior.cost_fen += cost_fen
    prior.elapsed_ms += elapsed_ms
    item.phase = "processing"
    db.flush()
    return True
