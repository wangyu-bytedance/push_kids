"""Inject learning's transaction boundary into the analysis worker."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.orm import Session

from push_kids.agent_processing.contracts import AnalysisProposal
from push_kids.knowledge.content_contracts import TargetProposal
from push_kids.knowledge.curriculum_directory_contracts import ResolveRequest, ResolveResult
from push_kids.knowledge.education_targets import read_target_manifest, read_targets
from push_kids.learning.education_service import batch_counts, publish_aggregates, subject_scope
from push_kids.learning.service import LearningService
from push_kids.material_analysis import service as material
from push_kids.material_analysis.contracts import InputBinding, SourceRef
from push_kids.material_analysis.evidence import QuestionEvidence
from push_kids.persistence.models import AgentJob, LearningSubmission
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import utcnow


def complete_analysis(
    db: Session,
    job: AgentJob,
    submission: LearningSubmission,
    proposal: AnalysisProposal | None,
    attempt: int,
    lease: datetime,
    *,
    automatic_enabled: bool,
) -> bool:
    return LearningService.complete_analysis(
        db, job, submission, proposal, attempt, lease, automatic_enabled=automatic_enabled
    )


def resolution_questions(
    db: Session,
    binding: InputBinding,
    *,
    input_id: str,
    decision_revision: int,
    question_ids: Sequence[str],
) -> tuple[dict[str, QuestionEvidence], dict[str, list[SourceRef]]]:
    """Build one resolver shard in the authorized job transaction, without parent answers."""
    current, decision, loaded, shared = material.get_context(
        db, binding.actor, binding.batch_id, binding.revision, question_ids, lock=True
    )
    if (current, decision) != (input_id, decision_revision):
        raise ConflictError("材料或决定已更新")
    questions = {key: node for key, (_, node) in loaded.items()}
    if (
        set(questions) != set(question_ids)
        or not set(shared).issubset(questions)
        or any(q.proposal_revision != binding.proposal_revision for q, _, _ in questions.values())
    ):
        raise ConflictError("题目或提案已更新")
    return questions, shared


@dataclass(frozen=True, slots=True)
class _TargetPlan:
    """Live worker memory only. Never recreate a lost plan from staged rows."""

    binding_json: str = field(repr=False)
    input_id: str
    job_id: str
    attempt: int
    lease: datetime
    cancel_revision: int
    requests: tuple[str, ...] = field(repr=False)
    manifest: tuple[tuple[int, str, str], ...]


def _staged(
    db: Session, binding: InputBinding, input_id: str, *, allow_empty: bool
) -> tuple[tuple[int, str, str], ...]:
    # The input was locked by the caller. A scope mismatch is never an empty plan.
    return read_target_manifest(
        db,
        binding.actor.family_id,
        binding.actor.child_id,
        input_id=input_id,
        proposal_revision=binding.proposal_revision + 1,
        allow_empty=allow_empty,
    )


def freeze_learning_targets(
    db: Session,
    binding: InputBinding,
    *,
    job_id: str,
    attempt: int,
    lease: datetime,
    generated: Sequence[TargetProposal],
    requests: Sequence[ResolveRequest],
) -> _TargetPlan:
    """Only after generation terminates, before resolution or any target is staged.

    The complete generation output is independent of the planned resolution shards.
    A missing output, failure or continuation must use the incomplete analysis path.
    """
    actor = binding.actor
    sub, job = material.lock_batch(db, actor, binding.batch_id)
    if (
        binding.kind != "learning"
        or sub.intake_actor != actor.actor_id
        or sub.intake_kind != binding.kind
        or sub.state != "analyzing"
        or not job
        or (job.id, job.state, job.attempts, job.lease_until) != (job_id, "running", attempt, lease)
        or lease <= utcnow()
        or len(generated) > 400
        or len(requests) > 400
    ):
        raise ConflictError("目标计划不可用")
    input_id, batch = material.batch_snapshot(
        db,
        actor,
        binding.batch_id,
        binding.revision,
        lock=True,
        counts=lambda session, key: batch_counts(session, actor, key),
    )
    if (
        batch.phase != "processing"
        or batch.proposal_revision != binding.proposal_revision
        or batch.continuation
        or batch.issue
        or _staged(db, binding, input_id, allow_empty=True)
    ):
        raise ConflictError("不能从已发布或未完成的目标重建计划")
    scope_id, decision, units = material.independent_units(
        db, actor, binding.batch_id, binding.revision, lock=True
    )
    if (scope_id, decision) != (input_id, batch.decision_revision):
        raise ConflictError("题目范围已更新")
    frozen = []
    targets: list[TargetProposal] = []
    for request in requests:
        encoded = request.model_dump_json()
        verified = ResolveRequest.model_validate_json(encoded)
        if (
            (verified.batch_id, verified.revision) != (binding.batch_id, binding.revision)
            or len({q for t in verified.targets for q in t.question_ids}) > 20
            or len(targets) + len(verified.targets) > len(generated)
        ):
            raise ConflictError("目标分片与输入不符")
        frozen.append(encoded)
        targets.extend(verified.targets)
    if (
        targets != list(generated)
        or len({t.target_id for t in targets}) != len(targets)
        or {q for t in targets for q in t.question_ids} != set(units)
    ):
        raise ConflictError("目标计划未覆盖原提取结果")
    return _TargetPlan(
        binding.model_dump_json(),
        input_id,
        job_id,
        attempt,
        lease,
        batch.cancel_revision,
        tuple(frozen),
        tuple((n, t.subject_id, t.target_id) for n, t in enumerate(targets, 1)),
    )


def publish_learning_targets(
    db: Session, plan: _TargetPlan, *, results: Sequence[ResolveResult]
) -> str:
    """After staging in this transaction, before releasing the lease. Caller owns rollback."""
    binding = InputBinding.model_validate_json(plan.binding_json)
    actor = binding.actor
    version = binding.proposal_revision + 1
    input_id, batch = material.batch_snapshot(
        db,
        actor,
        binding.batch_id,
        binding.revision,
        lock=True,
        counts=lambda session, key: batch_counts(session, actor, key),
    )
    if (
        (input_id, batch.proposal_revision, batch.cancel_revision)
        != (plan.input_id, binding.proposal_revision, plan.cancel_revision)
        or batch.phase != "processing"
        or plan.lease <= utcnow()
        or len(results) != len(plan.requests)
        or _staged(db, binding, input_id, allow_empty=not plan.manifest) != plan.manifest
    ):
        raise ConflictError("目标阶段尚未完整结束")
    by_subject: dict[str, list[str]] = {}
    for expected, result in zip(plan.requests, results, strict=True):
        request = ResolveRequest.model_validate_json(expected)
        checked = ResolveResult.model_validate_json(result.model_dump_json())
        actual = {r.target_id: r for r in checked.items}
        if (
            (checked.batch_id, checked.revision) != (request.batch_id, request.revision)
            or len(actual) != len(checked.items)
            or actual.keys() != {t.target_id for t in request.targets}
        ):
            raise ConflictError("查证结果与预期分片不符")
        for subject in dict.fromkeys(t.subject_id for t in request.targets):
            group = [t for t in request.targets if t.subject_id == subject]
            rows = read_targets(
                db,
                subject_scope(db, actor, subject),
                input_id=input_id,
                proposal_revision=version,
                target_ids=[t.target_id for t in group],
            )
            for target in group:
                tid = target.target_id
                if rows[tid][:2] != (target, actual[tid]):
                    raise ConflictError("已登记目标与查证结果不符")
                by_subject.setdefault(subject, []).append(tid)
    if by_subject:
        publish_aggregates(
            db,
            actor,
            input_id=input_id,
            batch_id=binding.batch_id,
            revision=binding.revision,
            proposal_revision=version,
            target_ids_by_subject=by_subject,
        )
    return material.finish_analysis(
        db,
        binding,
        job_id=plan.job_id,
        attempt=plan.attempt,
        lease=plan.lease,
        expected_cancel_revision=plan.cancel_revision,
        verified_targets=plan.manifest,
    )
