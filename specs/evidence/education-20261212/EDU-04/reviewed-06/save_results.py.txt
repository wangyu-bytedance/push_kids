"""Commit a bounded segment of a server-owned resolution plan in the caller's transaction."""

from __future__ import annotations

import json
from collections import defaultdict

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from push_kids.agent_processing.contracts import EvidenceReference, KnowledgeProposal
from push_kids.children.service import ChildrenService
from push_kids.knowledge.batch_aggregation import SupportedTarget
from push_kids.knowledge.catalog_contracts import KnowledgeScope, ResolvedTarget
from push_kids.knowledge.catalog_repository import reviewed_identities
from push_kids.knowledge.learning_context import invalidate_input, record_confirmation
from push_kids.knowledge.observed_points import observe_supported_points
from push_kids.learning.commit import append_learning, create_learning_record, locked_progress
from push_kids.learning.education_models import (
    AggregateRow,
    CoverageClock,
    LearningEvent,
    OccurrenceSource,
    SaveLineRow,
)
from push_kids.learning.intake import canonical, digest, require_author
from push_kids.learning.intake_models import LearningCommitReceipt, LearningIntent, ResolutionSlot
from push_kids.learning.resolutions import subject_for
from push_kids.material_analysis.contracts import ActorScope, BatchSnapshot
from push_kids.persistence.models import KnowledgeItem, LearningRecord, LearningSubmission, new_id
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import utcnow


def save_segment(
    db: Session,
    sub: LearningSubmission,
    intent: LearningIntent,
    *,
    actor: str,
    automatic: bool,
    selected: ResolutionSlot | None = None,
    allowed_ids: set[str] | None = None,
) -> None:
    family, child, sid = str(sub.family_id), str(sub.child_id), str(sub.id)
    if (intent.family_id, intent.child_id, intent.submission_id) != (family, child, sid):
        raise ConflictError("保存意图与当前输入不一致")
    if automatic and (intent.save_mode != "auto" or actor != intent.actor_id):
        raise ConflictError("未授权自动保存")
    if (
        not intent.expires_at
        or intent.expires_at <= utcnow()
        or sub.state != "pending_confirmation"
    ):
        raise ConflictError("当前计划已失效，请核对后重试")
    require_author(db, family, actor)
    db.flush()
    scope = (
        ResolutionSlot.family_id == family,
        ResolutionSlot.submission_id == sid,
        ResolutionSlot.input_revision == intent.input_revision,
    )
    query = select(ResolutionSlot).where(*scope, ResolutionSlot.state == "ready")
    if selected is not None:
        query = query.where(ResolutionSlot.id == selected.id)
    if allowed_ids is not None:
        query = query.where(ResolutionSlot.id.in_(allowed_ids))
    rows = db.scalars(query.order_by(ResolutionSlot.ordinal).limit(20).with_for_update()).all()
    if not rows:
        intent.phase = "needs_input"
        return
    segment = digest([str(r.slot_key) for r in rows])
    commit_id = new_id()
    intent.phase = "saving"
    groups: dict[str, list[tuple[ResolvedTarget, KnowledgeProposal]]] = defaultdict(list)
    for row in rows:
        decision = json.loads(str(row.decision_json))
        target = ResolvedTarget.model_validate(decision["target"])
        if not row.subject_id:
            raise ConflictError("请先选定学习科目")
        point = KnowledgeProposal(
            name=target.definition.name,
            category={"math": "数学方法", "hanzi": "汉字", "word": "单词", "sentence": "句式"}.get(
                target.definition.kind, "知识点"
            ),
            subject_name=target.definition.subject_name,
            existing_knowledge_id=decision.get("selected_legacy"),
            direct_evidence=[
                EvidenceReference(source=e.source, image_index=e.image_index, detail=e.detail[:200])
                for e in target.evidence
            ],
        )
        groups[str(row.subject_id)].append((target, point))
    stored = json.loads(sub.proposal_json or "{}")
    ids: list[str] = []
    records: list[str] = []
    reviews: list[str] = []
    created = 0
    for subject_id, entries in sorted(groups.items()):
        subject = subject_for(db, sub, subject_id)
        targets = [item[0] for item in entries]
        keys = [t.identity_key for t in targets]
        existing = set(
            db.scalars(
                select(KnowledgeItem.identity_key)
                .where(
                    KnowledgeItem.family_id == family,
                    KnowledgeItem.child_id == child,
                    KnowledgeItem.subject_id == subject_id,
                    KnowledgeItem.identity_key.in_(keys),
                )
                .order_by(KnowledgeItem.id)
                .with_for_update()
            )
        )
        for target, point in entries:
            if target.identity_key not in existing and not point.existing_knowledge_id:
                created += 1
        record, knowledge_ids, review_ids = create_learning_record(
            db,
            family,
            sub,
            subject=subject,
            summary=stored.get("summary") or "已记录学习内容",
            points=[e[1] for e in entries],
            targets=targets,
            source=stored.get("source") or "课内",
            commit_id=commit_id,
        )
        ids.extend(knowledge_ids)
        records.append(str(record.id))
        reviews.extend(review_ids)
    if len(ids) != len(rows):
        raise ConflictError("保存结果不完整")
    for row in rows:
        row.state = "saved"
        row.commit_id = commit_id
    db.add(
        LearningCommitReceipt(
            id=commit_id,
            family_id=family,
            child_id=child,
            submission_id=sid,
            input_revision=intent.input_revision,
            segment_key=segment,
            payload_digest=digest([intent.input_digest, segment, [r.decision_json for r in rows]]),
            save_mode="auto" if automatic else "manual_confirm",
            actor_id=actor,
            new_count=created,
            reused_count=len(ids) - created,
            result_json=canonical(
                {
                    "knowledge_item_ids": ids,
                    "record_ids": records,
                    "review_item_ids": reviews,
                    "items": [
                        {
                            "name": t.definition.name,
                            "points": [p.name for p in t.points[:3]],
                            "point_count": len(t.points),
                        }
                        for entries in groups.values()
                        for t, _ in entries
                    ],
                }
            ),
        )
    )
    invalidate_input(db, family, child)
    ChildrenService.invalidate_review_inventory(db, family, child)
    db.flush()
    more = db.scalar(
        select(ResolutionSlot.id)
        .where(*scope, ResolutionSlot.state.in_(["unresolved", "ready"]))
        .limit(1)
    )
    sub.error_code = None
    sub.error_message = None
    if more:
        intent.phase = "needs_input"
    else:
        intent.phase = "saved"
        sub.state = "confirmed"
        sub.confirmed_at = utcnow()
        stored["todo_matches"] = []
        stored["coverage_matches"] = []
        sub.proposal_json = canonical(stored)


def _record_textbook_groups(
    db: Session,
    actor: ActorScope,
    scope: KnowledgeScope,
    row: AggregateRow,
    members: list[SupportedTarget],
    *,
    concept_id: str,
    knowledge_id: str,
    occurrence_id: str,
) -> bool:
    import re

    from push_kids.knowledge.content_contracts import Word
    from push_kids.knowledge.curriculum_directory_contracts import BookSnapshot
    from push_kids.knowledge.ordered_collections import append_occurrence, read_complete_content
    from push_kids.material_analysis.service import read_book

    claimed = [m for m in members if m.result.coverage_eligible]
    if not claimed:
        return False
    book = read_book(db, actor, row.input_id, scope.subject_id, model=BookSnapshot)
    if not book or not book.book.edition_revision:
        raise ConflictError("缺少本批教材版本")
    linked: set[tuple[str | None, str | None]] = set()
    for member in claimed:
        result = member.result
        refs = result.origin.citations
        if (
            result.canonical_id != concept_id
            or result.origin.kind != "textbook_verified"
            or result.origin.lookup != "verified"
            or not refs
            or any(
                not ref.entry_id
                or ref.directory_revision != book.directory_revision
                or ref.quote != member.target.goal
                or ref.objective != member.target.goal
                for ref in refs
            )
        ):
            raise ConflictError("本批教材和目录证据不一致")
        if member.target.kind != "word":
            continue
        _, word = read_complete_content(
            db, actor.family_id, actor.child_id, member.target.content_id
        )
        if not isinstance(word, Word):
            raise ConflictError("词条内容已变化")
        # A model-proposed unit/theme alone is not evidence of a directory group.
        labels = set.intersection(
            *(set(re.split(r"[，。；：、,;:|/\\]", ref.quote)) for ref in refs)
        )
        unit = word.unit if word.unit in labels else None
        theme = word.theme if word.theme in labels else None
        if (unit or theme) and (unit, theme) not in linked:
            append_occurrence(
                db,
                scope,
                book=book,
                unit=unit,
                theme=theme,
                knowledge_id=knowledge_id,
                occurrence_id=occurrence_id,
                content_id=member.target.content_id,
            )
            linked.add((unit, theme))
    return True


def save_education_slice(
    db: Session,
    actor: ActorScope,
    sub: LearningSubmission,
    batch: BatchSnapshot,
    entries: list[tuple[SaveLineRow, AggregateRow, KnowledgeScope, list[SupportedTarget], bool]],
    *,
    automatic: bool,
) -> None:
    """One formal receipt per chunk, one record per subject, one occurrence per identity."""
    if not 1 <= len(entries) <= 20 or (sub.family_id, sub.child_id, sub.id, sub.occurred_at) != (
        actor.family_id,
        actor.child_id,
        batch.batch_id,
        batch.occurred_at,
    ):
        raise ConflictError("学习批次归属不符")
    family, child = actor.family_id, actor.child_id
    event = digest(["learning", batch.batch_id])
    commit_id = new_id()
    grouped: dict[str, list] = defaultdict(list)
    for entry in entries:
        grouped[entry[2].subject_id].append(entry)
    events = []
    sources = []
    records = []
    summary = {}
    accepted = {}
    created = 0
    for sid, group in sorted(grouped.items()):
        scope = group[0][2]
        keys = [row.semantic_key for _, row, _, _, _ in group]
        bindings = reviewed_identities(db, scope, keys, lock=True)
        if len(bindings) != len(keys):
            raise ConflictError("知识归属已变化或重复")
        identities = [bindings[key][1] for key in keys]
        existing = locked_progress(db, actor, sid, identities)
        if db.scalar(
            select(LearningEvent.id)
            .where(
                LearningEvent.family_id == family,
                LearningEvent.child_id == child,
                LearningEvent.subject_id == sid,
                LearningEvent.event_digest == event,
                LearningEvent.identity_key.in_(identities),
            )
            .limit(1)
            .with_for_update()
        ):
            raise ConflictError("本次学习已经保存")
        created += len(group) - len(existing)
        record = LearningRecord(
            family_id=family,
            child_id=child,
            subject_id=sid,
            submission_id=sub.id,
            occurred_at=batch.occurred_at,
            source=sub.source,
            summary="学习记录",
        )
        db.add(record)
        db.flush()
        records.append(str(record.id))
        for line, row, _, members, is_new in group:
            concept, key, name, kind = bindings[row.semantic_key]
            if row.concept_id != concept or any(m.target.kind != kind for m in members):
                raise ConflictError("知识身份复核失败")
            item, occurrence, review = append_learning(
                db, sub, record, existing.get(key), key, name, kind, review_opt_in=True
            )
            assert review is not None
            points = observe_supported_points(
                db,
                scope,
                knowledge_id=str(item.id),
                occurrence_id=str(occurrence.id),
                semantic_key=row.semantic_key,
                concept_id=concept,
                members=members,
                allow_private_registration=is_new and not automatic,
            )
            # Prefix the opaque link ID with immutable question/source order. The
            # scoped occurrence index can then seek a page without reading the batch.
            from push_kids.material_analysis.service import learning_history_sources

            pairs = sorted(
                {
                    (sid, physical)
                    for member in members
                    for _, physical, sid, _, _, _ in member.edges
                }
            )
            source_order = {}
            for offset in range(0, len(pairs), 50):
                source_order.update(
                    learning_history_sources(
                        db, actor, input_id=row.input_id, sources=pairs[offset : offset + 50]
                    )
                )
            for member in members:
                for support, _, source_id, order, code, _ in member.edges:
                    _, revision, ordinal = source_order[source_id]
                    if revision != batch.revision or not 1 <= ordinal <= 20:
                        raise ConflictError("材料来源顺序有变化")
                    sources.append(
                        dict(
                            id=f"{order:03d}{ordinal:03d}" + new_id()[6:],
                            family_id=family,
                            child_id=child,
                            occurrence_id=occurrence.id,
                            support_id=support,
                            point_id=points[code] if code else None,
                            content_id=member.target.content_id,
                        )
                    )
            verified = _record_textbook_groups(
                db,
                actor,
                scope,
                row,
                members,
                concept_id=concept,
                knowledge_id=str(item.id),
                occurrence_id=str(occurrence.id),
            )
            events.append(
                dict(
                    family_id=family,
                    child_id=child,
                    submission_id=sub.id,
                    subject_id=sid,
                    event_digest=event,
                    identity_key=key,
                    occurrence_id=occurrence.id,
                    commit_id=commit_id,
                    origin="textbook_verified" if verified else members[0].result.origin.kind,
                    covered=verified,
                    semantic_key=row.semantic_key,
                    active=True,
                )
            )
            summary[row.id] = {
                "name": name,
                "point_count": len(points),
                "points": list(dict.fromkeys(p.name for m in members for p in m.target.focus))[:3],
            }
            accepted[line.id] = (str(record.id), str(occurrence.id), str(item.id), str(review.id))
        clock = db.scalar(
            select(CoverageClock)
            .where(
                CoverageClock.family_id == family,
                CoverageClock.child_id == child,
                CoverageClock.subject_id == sid,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if clock:
            clock.revision += 1
        else:
            db.execute(
                insert(CoverageClock),
                [
                    dict(
                        family_id=family,
                        child_id=child,
                        subject_id=sid,
                        revision=1,
                        reconciled=False,
                    )
                ],
            )
    lines = [entry[0] for entry in entries]
    for line in lines:
        line.state = "accepted"
        line.commit_id = commit_id
        line.record_id, line.occurrence_id, line.knowledge_id, line.review_id = accepted[line.id]
    segment = digest(
        [event, batch.revision, "confirmLearning", [line.aggregate_id for line in lines]]
    )
    receipt = LearningCommitReceipt(
        id=commit_id,
        family_id=family,
        child_id=child,
        submission_id=sub.id,
        input_revision=batch.revision,
        segment_key=segment,
        payload_digest=digest([segment, actor.actor_id, [r.semantic_key for _, r, *_ in entries]]),
        actor_id=actor.actor_id,
        save_mode="auto" if automatic else "manual_confirm",
        new_count=created,
        reused_count=len(entries) - created,
        result_json=canonical(
            {
                "knowledge_item_ids": [line.knowledge_id for line in lines],
                "record_ids": records,
                "review_item_ids": [line.review_id for line in lines],
                "items": [summary[line.aggregate_id] for line in lines],
            }
        ),
    )
    db.add(receipt)
    db.flush([receipt])
    db.execute(insert(LearningEvent), events)
    db.execute(insert(OccurrenceSource), sources)
    record_confirmation(db, family, child, new_knowledge=bool(created))
    ChildrenService.invalidate_review_inventory(db, family, child)
    db.flush()
