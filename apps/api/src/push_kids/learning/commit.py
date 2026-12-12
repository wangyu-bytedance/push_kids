"""One authority writes the record, occurrences, knowledge, evidence and initial plan."""

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.agent_processing.contracts import KnowledgeProposal
from push_kids.agent_processing.coverage_jobs import ensure_coverage_job
from push_kids.agent_processing.history_search import add_search_terms
from push_kids.knowledge.catalog_contracts import KnowledgeScope, ResolvedTarget
from push_kids.knowledge.catalog_repository import bind_identity, resolve_proposal_points
from push_kids.knowledge.learning_context import decomposition_identity
from push_kids.knowledge.math_concepts import is_number_decomposition, knowledge_identity
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.knowledge.observed_points import record_observed_points
from push_kids.knowledge.review_materials import enabled, new_material
from push_kids.learning.resolutions import legacy_candidates
from push_kids.persistence.models import (
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    ReviewItem,
    Subject,
)
from push_kids.planning.policies import initial_review_state
from push_kids.planning.service import PlanningService
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import local_date


def _confirmed_target(
    db: Session, scope: KnowledgeScope, point: KnowledgeProposal, index: int
) -> ResolvedTarget | None:
    """Adapt an older client's explicitly approved object, never its proposed foreign IDs."""
    name = point.name.strip()
    category = point.category
    if scope.subject_name == "语文" and len(name) == 1 and "\u3400" <= name <= "\u9fff":
        category = "汉字"
    # Old proposals may refer to different photographs. Only the confirmed literal
    # belongs to this point without independently resolving the original fragments.
    literal = point.model_copy(update={"direct_evidence": [], "category": category})
    result = resolve_proposal_points(db, scope, [literal], name)
    if (
        len(result.ready) > 1
        or result.remaining_count
        or any(entry.candidate_ids for entry in result.unresolved)
    ):
        raise ConflictError("请拆分知识对象或在新版选择归属后保存")
    if not result.ready:
        return None
    return result.ready[0].model_copy(update={"source_index": index})


def create_learning_record(
    db: Session,
    family_id: str,
    submission: LearningSubmission,
    *,
    subject: Subject,
    summary: str,
    points: list[KnowledgeProposal],
    source: str,
    targets: list[ResolvedTarget] | None = None,
    commit_id: str | None = None,
    require_canonical: bool = False,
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
    scope = KnowledgeScope(
        family_id=family_id,
        child_id=str(submission.child_id),
        subject_id=str(subject.id),
        subject_name=str(subject.name),
    )
    seen: set[str] = set()
    for index, point in enumerate(points):
        target = targets[index] if targets else _confirmed_target(db, scope, point, index)
        if not targets and require_canonical:
            if not target:
                raise ConflictError("该知识尚未登记，请先在新版核对归属")
            choices = legacy_candidates(db, scope, target)
            if choices and point.existing_knowledge_id not in choices:
                raise ConflictError("请先核对需要沿用的历史进度")
            if point.existing_knowledge_id and not choices:
                existing_key = db.scalar(
                    select(KnowledgeItem.identity_key).where(
                        KnowledgeItem.family_id == family_id,
                        KnowledgeItem.child_id == submission.child_id,
                        KnowledgeItem.subject_id == subject.id,
                        KnowledgeItem.id == point.existing_knowledge_id,
                    )
                )
                if existing_key != target.identity_key:
                    raise ConflictError("归属与已登记的知识不符")
        name, category = knowledge_identity(subject.name, point.name, point.category)
        if target:
            if target.identity_key in seen:
                raise ConflictError("同一知识点请保留一条并合并依据")
            seen.add(target.identity_key)
            if targets or require_canonical:
                name, category = target.definition.name, point.category
        normalized = normalize_knowledge_name(name)
        if not normalized:
            continue
        knowledge_query = select(KnowledgeItem).where(
            KnowledgeItem.family_id == family_id,
            KnowledgeItem.child_id == submission.child_id,
            KnowledgeItem.subject_id == subject.id,
        )
        if target:
            knowledge = db.scalar(
                knowledge_query.where(
                    KnowledgeItem.identity_key == target.identity_key
                ).with_for_update()
            )
            if (
                knowledge is not None
                and point.existing_knowledge_id
                and knowledge.id != point.existing_knowledge_id
            ):
                raise ConflictError("归属与已有规范身份不一致，请核对")
            if not targets and not require_canonical and knowledge is None:
                # The compatibility client cannot silently take over an unresolved legacy row.
                # Preserve its old history path only if it already has a matching record.
                existing = db.scalar(
                    knowledge_query.where(KnowledgeItem.normalized_name == normalized).limit(1)
                )
                if (
                    point.existing_knowledge_id
                    or existing is not None
                    or is_number_decomposition(subject.name, point.name, point.category)
                ):
                    target = None
            if target and knowledge is None and point.existing_knowledge_id:
                knowledge = db.scalar(
                    knowledge_query.where(
                        KnowledgeItem.id == point.existing_knowledge_id
                    ).with_for_update()
                )
        if not target:
            canonical_query = knowledge_query.where(
                KnowledgeItem.normalized_name == normalized,
                KnowledgeItem.identity_key.startswith("cn:"),
            )
            canonical_rows = list(db.scalars(canonical_query.limit(2)))
            if (
                canonical_rows
                and not is_number_decomposition(subject.name, point.name, point.category)
                and (
                    not point.existing_knowledge_id
                    or not db.scalar(
                        canonical_query.where(KnowledgeItem.id == point.existing_knowledge_id)
                    )
                )
            ):
                raise ConflictError("请先明确选择已登记知识的归属")
            knowledge_query = knowledge_query.where(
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
                else db.scalar(knowledge_query.limit(1))
            )
            if knowledge is None and canonical_rows:
                raise ConflictError("请核对知识归属后再保存")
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
            if target:
                knowledge.identity_key = target.identity_key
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
        occurrence = KnowledgeOccurrence(
            family_id=family_id,
            knowledge_item_id=knowledge.id,
            learning_record_id=record.id,
            occurred_at=submission.occurred_at,
        )
        db.add(occurrence)
        if target:
            bind_identity(
                db,
                scope,
                target,
                knowledge,
                reuse_legacy_confirmed=point.existing_knowledge_id is not None,
            )
            db.flush()
            record_observed_points(db, scope, str(knowledge.id), str(occurrence.id), target)
            if commit_id and enabled(db):
                new_material(
                    db,
                    family_id=family_id,
                    child_id=str(submission.child_id),
                    submission_id=str(submission.id),
                    knowledge_id=str(knowledge.id),
                    source_key=f"c:{commit_id}:{knowledge.id}:prepare",
                    knowledge_index=target.source_index,
                    name=name,
                    subject_name=str(subject.name),
                    evidence=[item.detail for item in target.evidence],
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
