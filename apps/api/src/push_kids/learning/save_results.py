"""Commit a bounded segment of a server-owned resolution plan in the caller's transaction."""

from __future__ import annotations

import json
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.agent_processing.contracts import EvidenceReference, KnowledgeProposal
from push_kids.children.service import ChildrenService
from push_kids.knowledge.catalog_contracts import ResolvedTarget
from push_kids.knowledge.learning_context import invalidate_input
from push_kids.learning.commit import create_learning_record
from push_kids.learning.intake import canonical, digest, require_author
from push_kids.learning.intake_models import LearningCommitReceipt, LearningIntent, ResolutionSlot
from push_kids.learning.resolutions import subject_for
from push_kids.persistence.models import KnowledgeItem, LearningSubmission, new_id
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
