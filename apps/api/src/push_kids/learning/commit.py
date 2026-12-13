"""One authority writes the record, occurrences, knowledge, evidence and initial plan."""

import json

from sqlalchemy import insert, or_, select, update
from sqlalchemy.orm import Session

from push_kids.agent_processing.contracts import KnowledgeProposal
from push_kids.agent_processing.coverage_jobs import ensure_coverage_job
from push_kids.agent_processing.history_search import add_search_terms
from push_kids.knowledge.catalog_contracts import KnowledgeScope, ResolvedTarget
from push_kids.knowledge.catalog_repository import bind_identity, resolve_proposal_points
from push_kids.knowledge.identity import describes_two_part_method, registered_point_order
from push_kids.knowledge.learning_context import decomposition_identity
from push_kids.knowledge.math_concepts import (
    DECOMPOSITION_CATEGORY,
    DECOMPOSITION_EXCLUDED_CATEGORIES,
    DECOMPOSITION_NAME,
    is_number_decomposition,
    knowledge_identity,
)
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.knowledge.observed_points import record_observed_points
from push_kids.knowledge.review_materials import enabled, new_material
from push_kids.learning.education_contracts import BackfillChunk, SaveLine
from push_kids.learning.education_models import CoverageClock, LearningEvent, SaveLineRow
from push_kids.learning.intake import canonical, digest
from push_kids.learning.intake_models import LearningCommitReceipt
from push_kids.learning.resolutions import legacy_candidates
from push_kids.material_analysis.contracts import ActorScope
from push_kids.persistence.models import (
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    ReviewItem,
    Subject,
    new_id,
)
from push_kids.planning.policies import initial_review_state
from push_kids.planning.service import PlanningService
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import local_date, utcnow


def _confirmed_target(
    db: Session,
    scope: KnowledgeScope,
    point: KnowledgeProposal,
    index: int,
    photo_key: str | None = None,
) -> ResolvedTarget | None:
    """Adapt an older client's explicitly approved object, never its proposed foreign IDs."""
    if photo_key is not None:
        verified = resolve_proposal_points(db, scope, [point], "", photo_identity_key=photo_key)
        if len(verified.ready) != 1 or verified.ready[0].identity_key != photo_key:
            raise ConflictError("原照片的知识点依据已变化，请重新核对")
        return verified.ready[0].model_copy(update={"source_index": index})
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
    photo_bindings: dict[str, str] | None = None,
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
        photo_key = (
            photo_bindings.get(point.photo_binding_fingerprint()) if photo_bindings else None
        )
        target = (
            targets[index] if targets else _confirmed_target(db, scope, point, index, photo_key)
        )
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
        decomposition = is_number_decomposition(subject.name, point.name, point.category)
        # An old manual card has no typed method. Require the complete parent observation,
        # not a generated label, an unrelated fragment or a numeric substring.
        if (
            not target
            and subject.name == "数学"
            and not any(marker in point.category for marker in DECOMPOSITION_EXCLUDED_CATEGORIES)
            and len(point.direct_evidence) == 1
            and point.direct_evidence[0].source == "parent_text"
            and point.direct_evidence[0].detail == point.name == submission.input_text
            and describes_two_part_method(point.name)
        ):
            decomposition = True
            name, category = DECOMPOSITION_NAME, DECOMPOSITION_CATEGORY
        if target:
            target = registered_point_order(scope, target)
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
                if point.existing_knowledge_id or existing is not None or decomposition:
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
                or_(
                    KnowledgeItem.identity_key.startswith("cn:"),
                    KnowledgeItem.identity_key.startswith("cn2:"),
                ),
            )
            canonical_rows = list(db.scalars(canonical_query.limit(2)))
            if (
                canonical_rows
                and not decomposition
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
                if decomposition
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
        if knowledge.id in knowledge_ids:
            raise ConflictError("本次学习中同一知识只能保存一次")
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
        review = review_for_learning(db, submission, knowledge)
        if knowledge.id is None or review.id is None:
            raise RuntimeError("confirmed entities have no generated id")
        knowledge_ids.append(knowledge.id)
        review_ids.append(review.id)
    if record.id is None:
        raise RuntimeError("confirmed record has no generated id")
    # Legacy input lacks verified textbook links. Never carry a positive reconciliation
    # through this new event or create a clock for an unexamined historical collection.
    if db.info.get("education_schema_ready") is not False:
        db.execute(
            update(CoverageClock)
            .where(
                CoverageClock.family_id == family_id,
                CoverageClock.child_id == submission.child_id,
                CoverageClock.subject_id == subject.id,
            )
            .values(revision=CoverageClock.revision + 1, reconciled=False)
        )
    return record, knowledge_ids, review_ids


def review_for_learning(
    db: Session, submission: LearningSubmission, knowledge: KnowledgeItem
) -> ReviewItem:
    """Preserve a prior schedule and only initialize a missing one."""
    family_id = str(submission.family_id)
    initial = initial_review_state(local_date(submission.occurred_at), local_date())
    review = db.scalar(
        select(ReviewItem)
        .where(
            ReviewItem.family_id == family_id,
            ReviewItem.child_id == submission.child_id,
            ReviewItem.knowledge_item_id == knowledge.id,
        )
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
    return review


def commit_textbook_entries(
    db: Session,
    actor: ActorScope,
    chunk: BackfillChunk,
    bindings: dict[str, tuple[str, str, str, str]],
    *,
    operation_row_id: str,
) -> list[SaveLine]:
    """Persist one locked, reviewed selection in the caller's transaction."""
    from push_kids.children.service import ChildrenService
    from push_kids.knowledge.learning_context import record_confirmation

    family, child = actor.family_id, actor.child_id
    tenant = {"family_id": family, "child_id": child}
    source = "parent_textbook_backfill"
    event = digest([source, chunk.progress_id, chunk.selection_id, chunk.range_digest])
    identities = [bindings[e.semantic_key][1] for e in chunk.entries]
    if len(set(identities)) != len(identities):
        raise ConflictError("同一补录知识不能重复选择")
    existing = locked_progress(db, actor, chunk.subject_id, identities)
    sub = LearningSubmission(
        family_id=family,
        child_id=child,
        intake_actor=actor.actor_id,
        source=source,
        state="confirmed",
        occurred_at=chunk.occurred_at,
        confirmed_at=utcnow(),
    )
    db.add(sub)
    db.flush()
    record = LearningRecord(
        family_id=family,
        child_id=child,
        subject_id=chunk.subject_id,
        submission_id=sub.id,
        occurred_at=chunk.occurred_at,
        source=source,
        summary="家长确认教材补录",
    )
    db.add(record)
    db.flush()
    lines: list[SaveLine] = []
    commit_id = new_id()
    for entry in chunk.entries:
        _, key, name, kind = bindings[entry.semantic_key]
        item, occurrence, review = append_learning(
            db, sub, record, existing.get(key), key, name, kind, review_opt_in=chunk.review_opt_in
        )
        lines.append(
            SaveLine(
                item_id=entry.candidate_id,
                state="accepted",
                issue=None,
                commit_id=commit_id,
                record_id=str(record.id),
                knowledge_id=str(item.id),
                occurrence_id=str(occurrence.id),
                review_id=str(review.id) if review else None,
            )
        )
    created = len(lines) - len(existing)
    db.add(
        LearningCommitReceipt(
            family_id=family,
            child_id=child,
            id=commit_id,
            submission_id=sub.id,
            input_revision=1,
            actor_id=actor.actor_id,
            segment_key=digest([event, 1, "confirmBackfill", [line.item_id for line in lines]]),
            payload_digest=digest(chunk.model_dump(mode="json")),
            save_mode="manual_confirm",
            new_count=created,
            reused_count=len(existing),
            result_json=canonical(
                {
                    "knowledge_item_ids": [line.knowledge_id for line in lines],
                    "record_ids": [record.id],
                    "review_item_ids": [line.review_id for line in lines if line.review_id],
                    "items": [
                        {"name": bindings[e.semantic_key][2], "points": [], "point_count": 0}
                        for e in chunk.entries
                    ],
                }
            ),
        )
    )
    db.flush()
    db.execute(
        insert(LearningEvent),
        [
            dict(
                **tenant,
                submission_id=sub.id,
                subject_id=chunk.subject_id,
                event_digest=event,
                identity_key=bindings[entry.semantic_key][1],
                occurrence_id=line.occurrence_id,
                commit_id=commit_id,
                origin=source,
                covered=True,
                semantic_key=entry.semantic_key,
                active=True,
            )
            for entry, line in zip(chunk.entries, lines, strict=True)
        ],
    )
    db.execute(
        insert(SaveLineRow),
        [
            dict(
                **tenant,
                operation_row_id=operation_row_id,
                chunk=chunk.chunk,
                ordinal=(chunk.chunk - 1) * 20 + index,
                candidate_id=line.item_id,
                **line.model_dump(exclude={"item_id"}),
            )
            for index, line in enumerate(lines, 1)
        ],
    )
    record_confirmation(db, family, child, new_knowledge=bool(created))
    if chunk.review_opt_in:
        ChildrenService.invalidate_review_inventory(db, family, child)
    db.flush()
    return lines


def locked_progress(
    db: Session, actor: ActorScope, subject_id: str, identities: list[str]
) -> dict[str, KnowledgeItem]:
    if not 1 <= len(identities) <= 20 or len(set(identities)) != len(identities):
        raise ConflictError("请核对重复学习内容")
    family, child = actor.family_id, actor.child_id
    existing = {
        str(item.identity_key): item
        for item in db.scalars(
            select(KnowledgeItem)
            .where(
                KnowledgeItem.family_id == family,
                KnowledgeItem.child_id == child,
                KnowledgeItem.subject_id == subject_id,
                KnowledgeItem.identity_key.in_(identities),
            )
            .order_by(KnowledgeItem.id)
            .limit(20)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    }
    if any(
        (item.family_id, item.child_id, item.subject_id) != (family, child, subject_id)
        or item.superseded_by_knowledge_id
        or item.review_status != "normal"
        or key not in identities
        for key, item in existing.items()
    ):
        raise ConflictError("请先核对历史进度")
    return existing


def append_learning(
    db: Session,
    sub: LearningSubmission,
    record: LearningRecord,
    item: KnowledgeItem | None,
    key: str,
    name: str,
    kind: str,
    *,
    review_opt_in: bool,
) -> tuple[KnowledgeItem, KnowledgeOccurrence, ReviewItem | None]:
    family, child = str(sub.family_id), str(sub.child_id)
    if item is None:
        item = KnowledgeItem(
            family_id=family,
            child_id=child,
            subject_id=record.subject_id,
            name=name,
            normalized_name=normalize_knowledge_name(name),
            identity_key=key,
            category={
                "math": "数学方法",
                "hanzi": "汉字",
                "word": "单词",
                "sentence": "句式",
            }.get(kind, "知识点"),
        )
        db.add(item)
        db.flush()
        add_search_terms(db, item)
    occurrence = KnowledgeOccurrence(
        family_id=family,
        knowledge_item_id=item.id,
        learning_record_id=record.id,
        occurred_at=sub.occurred_at,
    )
    db.add(occurrence)
    db.flush()
    review = review_for_learning(db, sub, item) if review_opt_in else None
    return item, occurrence, review
