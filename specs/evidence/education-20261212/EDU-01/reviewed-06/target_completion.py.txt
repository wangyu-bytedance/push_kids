"""Bind the host's verified target output to the proposal published in its transaction."""

from hashlib import sha256

from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.material_analysis.access import scoped
from push_kids.material_analysis.contracts import ActorScope, Id
from push_kids.material_analysis.location import require_location
from push_kids.material_analysis.models import MaterialInput, MaterialQuestion, MaterialRun
from push_kids.material_analysis.queries import StaleRevision, encoded
from push_kids.persistence.models import AgentJob
from push_kids.platform.time import utcnow

_id = TypeAdapter(Id)


def _digest(
    item: MaterialInput,
    proposal: int,
    job_id: str,
    attempt: int,
    manifest: tuple[tuple[int, str, str], ...],
) -> str:
    if type(manifest) is not tuple or len(manifest) > 400:
        raise StaleRevision("目标清单范围无效")
    seen = set()
    for index, entry in enumerate(manifest, 1):
        if type(entry) is not tuple or len(entry) != 3:
            raise StaleRevision("目标清单范围无效")
        ordinal, subject, target = entry
        if type(ordinal) is not int or ordinal != index:
            raise StaleRevision("目标次序不完整")
        try:
            _id.validate_python(subject, strict=True)
            _id.validate_python(target, strict=True)
        except ValueError:
            raise StaleRevision("目标标识无效") from None
        if target in seen:
            raise StaleRevision("目标重复")
        seen.add(target)
    values = [
        "target_complete",
        item.family_id,
        item.child_id,
        item.actor_id,
        item.submission_id,
        item.id,
        item.revision,
        item.digest,
        job_id,
        attempt,
        proposal,
        len(manifest),
        manifest,
    ]
    return sha256(encoded(values)).hexdigest()


def _existing(
    db: Session, scope: ActorScope, item: MaterialInput, proposal: int
) -> list[MaterialRun]:
    r = MaterialRun
    return list(
        db.scalars(
            select(r)
            .where(
                scoped(r, scope),
                r.input_id == item.id,
                r.stage == "target_complete",
                r.shard == proposal,
            )
            .limit(2)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    )


def completion_row(
    db: Session,
    scope: ActorScope,
    item: MaterialInput,
    job_id: str,
    attempt: int,
    manifest: tuple[tuple[int, str, str], ...],
) -> MaterialRun:
    """Only finish_analysis calls this after the host has matched plan, results and staging."""
    require_location(db, scope, item, lock=True)
    proposal = item.proposal_revision + 1
    digest = _digest(item, proposal, job_id, attempt, manifest)
    if _existing(db, scope, item, proposal):
        raise StaleRevision("提案版本已登记")
    if not manifest:
        q = MaterialQuestion
        rows = db.execute(
            select(q.transcription_status, q.issue)
            .where(scoped(q, scope), q.input_id == item.id)
            .limit(101)
            .with_for_update()
        ).all()
        if not 1 <= len(rows) <= 100 or any(
            status != "no_learning_target" or issue != "no_learning_target"
            for status, issue in rows
        ):
            raise StaleRevision("不能从目标缺失推断无学习目标")
    return MaterialRun(
        family_id=scope.family_id,
        child_id=scope.child_id,
        input_id=item.id,
        job_id=job_id,
        stage="target_complete",
        shard=proposal,
        fingerprint=digest,
        generation=attempt,
        state="succeeded",
        attempts=1,
        model_calls=0,
        lookup_calls=0,
        cost_fen=0,
        elapsed_ms=0,
        input_tokens=0,
        output_tokens=0,
    )


def require_completion(
    db: Session,
    scope: ActorScope,
    item: MaterialInput,
    manifest: tuple[tuple[int, str, str], ...] | None,
) -> None:
    """Recheck the raw cross-subject order, before grouping or selecting a save slice."""
    seals = _existing(db, scope, item, item.proposal_revision)
    if not manifest or len(seals) != 1:
        raise StaleRevision("没有完整目标证明")
    seal = seals[0]
    job = db.scalar(
        select(AgentJob)
        .where(
            AgentJob.family_id == scope.family_id,
            AgentJob.submission_id == item.submission_id,
            AgentJob.id == seal.job_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if (
        not job
        or (job.family_id, job.submission_id, job.id)
        != (scope.family_id, item.submission_id, seal.job_id)
        or job.attempts != seal.generation
        or not 1 <= seal.generation <= 3
        or job.state not in ("running", "succeeded")
        or (job.state == "running" and (not job.lease_until or job.lease_until <= utcnow()))
        or seal.state != "succeeded"
        or seal.issue
        or seal.input_id != item.id
        or seal.stage != "target_complete"
        or seal.fingerprint
        != _digest(item, item.proposal_revision, seal.job_id, seal.generation, manifest)
    ):
        raise StaleRevision("目标版本或范围已变化")
