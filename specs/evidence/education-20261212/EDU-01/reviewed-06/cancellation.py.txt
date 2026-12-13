"""Negotiated 03 cancellation of a frozen input, including replay after termination."""

from collections.abc import Callable

from sqlalchemy import update
from sqlalchemy.orm import Session

from push_kids.material_analysis.access import _increment, active_input, lock_batch, scoped
from push_kids.material_analysis.contracts import ActorScope, Batch, CancelPending
from push_kids.material_analysis.edits import CancelLearning, Registry, Unavailable
from push_kids.material_analysis.models import MaterialRun
from push_kids.material_analysis.queries import StaleRevision
from push_kids.material_analysis.service import (
    Counts,
    _project,
)
from push_kids.platform.errors import ForbiddenError

CancelDomain = Callable[[Session, ActorScope, str, int], None]
StopJob = Callable[[Session, ActorScope, str], None]


def cancel_pending(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    body: CancelPending,
    operation_id: str,
    *,
    registry: Registry,
    cancel_learning: CancelLearning | None,
    cancel_mistake: CancelDomain | None,
    stop_job: StopJob,
    counts: Counts | None = None,
) -> Batch:
    """The caller has checked both capabilities. This use case owns the transaction."""
    try:
        sub, job = lock_batch(db, scope, batch_id, allow_cancelled_replay=True)
        item = active_input(db, scope, batch_id)
        if item.actor_id != scope.actor_id or sub.intake_actor != scope.actor_id:
            raise ForbiddenError("请由发起人取消未决项")
        receipt = registry.claim(
            db,
            **scope.model_dump(),
            operation_id=operation_id,
            command="cancelPending",
            resource_id=batch_id,
            method="POST",
            path=f"/api/v1/children/{scope.child_id}/education/batches/{batch_id}/cancel",
            payload=body.model_dump(mode="json"),
        )
        if receipt.replayed:
            if receipt.response is None:
                raise StaleRevision("取消操作未结束")
            result = Batch.model_validate(receipt.response)
            db.commit()
            return result
        if (
            sub.state in ("cancelled", "confirmed")
            or item.phase not in ("uploading", "queued", "processing", "partial", "ready")
            or body.expected_revision != item.revision
            or body.expected_proposal_revision != item.proposal_revision
            or body.expected_decision_revision != item.decision_revision
        ):
            raise StaleRevision("材料已变化，请刷新后核对")
        _increment(db, scope, item, body.expected_cancel_revision)
        if sub.intake_kind == "learning" and cancel_learning is not None:
            cancel_learning(db, scope, item.id, item.proposal_revision, batch_id=item.submission_id)
        elif sub.intake_kind == "mistake" and cancel_mistake is not None:
            cancel_mistake(db, scope, batch_id, item.revision)
        else:
            raise Unavailable("当前不能撤销未决项")
        db.execute(
            update(MaterialRun)
            .where(
                scoped(MaterialRun, scope),
                MaterialRun.input_id == item.id,
                MaterialRun.state == "running",
            )
            .values(state="cancelled", lease_until=None)
        )
        stop_job(db, scope, batch_id)
        db.flush()
        db.refresh(sub)
        if job:
            db.refresh(job)
        if sub.state != "cancelled" or (job and job.state in ("queued", "running")):
            raise StaleRevision("任务仍在处理")
        item.phase = "cancelled"
        db.flush()
        result = _project(db, scope, item, sub, counts)
        registry.advance(db, receipt, state="cancelled", response=result.model_dump(mode="json"))
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise
