"""Completion of the ordered locate stage under the existing input and job locks."""

from collections.abc import Sequence
from datetime import datetime
from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.material_analysis.access import _lease, _pages, _read_input, scoped
from push_kids.material_analysis.contracts import ActorScope, ImageRef, InputBinding
from push_kids.material_analysis.models import MaterialInput, MaterialQuestion, MaterialRun
from push_kids.material_analysis.nodes import load_nodes
from push_kids.material_analysis.queries import StaleRevision, encoded
from push_kids.platform.time import utcnow


def marker(db: Session, scope: ActorScope, item: MaterialInput) -> MaterialRun | None:
    r = MaterialRun
    return db.scalar(
        select(r)
        .where(scoped(r, scope), r.input_id == item.id, r.stage == "locate_complete")
        .execution_options(populate_existing=True)
    )


def _proof(
    db: Session, scope: ActorScope, item: MaterialInput, job_id: str, *, lock: bool
) -> tuple[list[str], str]:
    r = MaterialRun
    stmt = (
        select(r)
        .where(scoped(r, scope), r.input_id == item.id, r.stage == "locate")
        .order_by(r.shard)
        .limit(31)
        .execution_options(populate_existing=True)
    )
    rows = list(db.scalars(stmt.with_for_update() if lock else stmt))
    if (
        not rows
        or len(rows) > 30
        or any(
            row.shard != i
            or row.state != "succeeded"
            or row.issue is not None
            or row.lease_until is not None
            or row.job_id != job_id
            or row.input_id != item.id
            or row.model_calls < 1
            for i, row in enumerate(rows, 1)
        )
    ):
        raise StaleRevision("定位分片尚未完整")
    fingerprints = [row.fingerprint for row in rows]
    digest = sha256(
        encoded([item.id, item.revision, item.digest, job_id, len(rows), fingerprints])
    ).hexdigest()
    return fingerprints, digest


def require_location(db: Session, scope: ActorScope, item: MaterialInput, *, lock: bool) -> None:
    seal = marker(db, scope, item)
    if (
        not seal
        or seal.state != "succeeded"
        or seal.issue
        or seal.input_id != item.id
        or item.continuation
    ):
        raise StaleRevision("材料尚未完成定位")
    actual, digest = _proof(db, scope, item, seal.job_id, lock=lock)
    if (seal.shard, seal.fingerprint) != (len(actual), digest):
        raise StaleRevision("定位范围已变化")


def seal_location(
    db: Session,
    binding: InputBinding,
    *,
    job_id: str,
    attempt: int,
    lease: datetime,
    fingerprints: Sequence[str],
) -> bool:
    """The host supplies the complete ordered plan. No extra model work or billing."""
    item = _lease(db, binding, job_id, attempt, lease)
    scope = binding.actor
    _pages(db, scope, item)
    if item.continuation or item.issue or not 1 <= len(fingerprints) <= 30:
        raise StaleRevision("定位不可终结")
    actual, digest = _proof(db, scope, item, job_id, lock=True)
    if actual != list(fingerprints) or not db.scalar(
        select(MaterialQuestion.id)
        .where(scoped(MaterialQuestion, scope), MaterialQuestion.input_id == item.id)
        .limit(1)
    ):
        raise StaleRevision("定位范围已变化")
    old = marker(db, scope, item)
    if lease <= utcnow():
        raise StaleRevision("任务已过期")
    if old:
        if (old.job_id, old.shard, old.fingerprint, old.state, old.issue) != (
            job_id,
            len(actual),
            digest,
            "succeeded",
            None,
        ):
            raise StaleRevision("定位范围已变化")
        return False
    db.add(
        MaterialRun(
            family_id=scope.family_id,
            child_id=scope.child_id,
            input_id=item.id,
            job_id=job_id,
            stage="locate_complete",
            shard=len(actual),
            fingerprint=digest,
            state="succeeded",
            generation=attempt,
            attempts=1,
            input_tokens=0,
            output_tokens=0,
            model_calls=0,
            lookup_calls=0,
            elapsed_ms=0,
            cost_fen=0,
        )
    )
    db.flush()
    return True


def independent_units(
    db: Session,
    scope: ActorScope,
    batch_id: str,
    revision: int,
    *,
    lock: bool = False,
) -> tuple[str, int, dict[str, tuple[str | None, list[ImageRef]]]]:
    """Project only the independently locatable units on the entire sealed input."""
    item, _ = _read_input(db, scope, batch_id, revision, lock=lock)
    require_location(db, scope, item, lock=lock)
    nodes = load_nodes(db, scope, item, None, limit=100)
    parents = {q.parent_question_id for _, (q, _, _) in nodes.values() if q.parent_question_id}
    units = {
        q.question_id: (
            q.display_locator,
            [
                r
                for r in refs
                if isinstance(r, ImageRef) and r.role in ("stem", "diagram", "instruction")
            ],
        )
        for _, (q, refs, _) in nodes.values()
        if q.question_id not in parents and q.transcription_status != "no_learning_target"
    }
    return item.id, item.decision_revision, units
