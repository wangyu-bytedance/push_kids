"""Translate direct observations to server-owned, versioned resolution slots."""

from __future__ import annotations

import json

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from push_kids.agent_processing.contracts import AnalysisProposal
from push_kids.agent_processing.subject_routing import match_subject
from push_kids.knowledge.catalog_contracts import (
    EvidenceFragment,
    IdentityTarget,
    KnowledgeScope,
    ResolvedTarget,
)
from push_kids.knowledge.catalog_repository import (
    register_private_definition,
    resolve_proposal_points,
)
from push_kids.knowledge.learning_context import (
    decomposition_alias_predicate,
    decomposition_category_predicate,
)
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.knowledge.textbook_definitions import merge_textbook_targets
from push_kids.learning.intake import canonical, digest
from push_kids.learning.intake_models import LearningIntent, ResolutionSlot
from push_kids.learning.schemas import ResolveSelection
from push_kids.learning.textbook_resolution import accept_definition, proposed_definition
from push_kids.persistence.models import KnowledgeItem, LearningSubmission, Subject
from push_kids.platform.errors import ConflictError, NotFoundError


def scope_for(sub: LearningSubmission, subject: Subject) -> KnowledgeScope:
    return KnowledgeScope(
        family_id=str(sub.family_id),
        child_id=str(sub.child_id),
        subject_id=str(subject.id),
        subject_name=str(subject.name),
    )


def subject_for(db: Session, sub: LearningSubmission, subject_id: str | None) -> Subject:
    row = db.scalar(
        select(Subject)
        .where(
            Subject.id == subject_id,
            Subject.family_id == sub.family_id,
            Subject.child_id == sub.child_id,
            Subject.kind == "learning",
        )
        .with_for_update()
    )
    if row is None:
        raise NotFoundError("请核对学习科目")
    return row


def legacy_candidates(db: Session, scope: KnowledgeScope, target: ResolvedTarget) -> list[str]:
    # A matching label is only a suggestion. Never adopt an old review by name.
    base = (
        KnowledgeItem.family_id == scope.family_id,
        KnowledgeItem.child_id == scope.child_id,
        KnowledgeItem.subject_id == scope.subject_id,
    )
    if db.scalar(
        select(KnowledgeItem.id).where(*base, KnowledgeItem.identity_key == target.identity_key)
    ):
        return []
    match = KnowledgeItem.normalized_name == normalize_knowledge_name(target.definition.name)
    if target.definition.code == "number-parts":
        match = or_(match, decomposition_alias_predicate()) & decomposition_category_predicate()
    return list(
        db.scalars(
            select(KnowledgeItem.id)
            .where(
                KnowledgeItem.family_id == scope.family_id,
                KnowledgeItem.child_id == scope.child_id,
                KnowledgeItem.subject_id == scope.subject_id,
                KnowledgeItem.identity_key.startswith("legacy:"),
                match,
            )
            .order_by(KnowledgeItem.id)
            .limit(20)
        )
    )


def _legacy_options(db: Session, scope: KnowledgeScope, choices: list[str]) -> dict:
    items = db.scalars(
        select(KnowledgeItem)
        .where(
            KnowledgeItem.family_id == scope.family_id,
            KnowledgeItem.child_id == scope.child_id,
            KnowledgeItem.subject_id == scope.subject_id,
            KnowledgeItem.id.in_(choices),
        )
        .order_by(KnowledgeItem.id)
        .limit(20)
    )
    return {
        "reason": "legacy_progress",
        "candidate_ids": choices,
        "candidates": [
            {"id": k.id, "name": k.name, "description": f"{k.category} · 沿用原有复习进度"}
            for k in items
        ],
    }


def make_plan(
    db: Session,
    sub: LearningSubmission,
    intent: LearningIntent,
    proposal: AnalysisProposal,
    *,
    parent_evidence: str | None = None,
) -> None:
    family, sid = str(sub.family_id), str(sub.id)
    subjects = list(
        db.scalars(
            select(Subject)
            .where(
                Subject.family_id == family,
                Subject.child_id == sub.child_id,
                Subject.kind == "learning",
            )
            .order_by(Subject.id)
            .limit(21)
        )
    )
    names = {str(s.name): s for s in subjects}
    seen: dict[tuple[str, str], ResolutionSlot] = {}
    ordinal = 0

    def append(
        idx: int, subject: Subject | None, decision: dict, slot_key: str, state: str = "unresolved"
    ) -> ResolutionSlot:
        nonlocal ordinal
        if ordinal >= 400:
            raise ConflictError("一次最多核对400个知识对象，请分批提交")
        row = ResolutionSlot(
            family_id=family,
            submission_id=sid,
            input_revision=intent.input_revision,
            slot_key=digest([idx, slot_key]),
            ordinal=ordinal,
            subject_id=subject.id if subject else None,
            source_index=idx,
            state=state,
            decision_json=canonical(decision),
        )
        db.add(row)
        ordinal += 1
        return row

    for idx, point in enumerate(proposal.knowledge_points):
        name = point.subject_name or proposal.subject_name
        matched = match_subject(name, list(names))
        subject = names.get(matched or name)
        if not subject or proposal.subject_kind != "learning":
            append(idx, None, {"reason": "subject_required"}, "subject")
            continue
        if point.name.strip() == subject.name and len(proposal.knowledge_points) > 1:
            continue
        if any(
            e.source == "image"
            and not (e.image_index and e.image_index <= (intent.media_count or 0))
            for e in point.direct_evidence
        ):
            append(idx, subject, {"reason": "missing_evidence"}, "missing")
            continue
        scope = scope_for(sub, subject)
        original = parent_evidence or str(sub.input_text or "")
        if len(proposal.knowledge_points) > 1 and not any(
            e.source == "image" or e.detail in original for e in point.direct_evidence
        ):
            # Never attribute a unique fact in the full batch to a different fragment.
            if point.name not in original:
                append(idx, subject, {"reason": "missing_evidence"}, "unlocated")
                continue
            original = point.name
        offset = 0
        hint = proposal._textbook_hints.get(idx)
        while True:
            batch = resolve_proposal_points(
                db,
                scope,
                [point],
                original,
                offset=offset,
                teaching_goals=(hint["goal"],) if hint else (),
            )
            origin = {}
            if (
                hint
                and intent.save_mode == "auto"
                and (proposal._ai_supplement_enabled or hint.get("source") == "textbook")
                and not offset
                and not batch.remaining_count
                and (
                    hint.get("conflict")
                    or (
                        len(batch.unresolved) == 1
                        and not batch.ready
                        and batch.unresolved[0].reason == "unregistered_identity"
                    )
                )
            ):
                details, ready = proposed_definition(db, scope, proposal, idx, original)
                if not ready:
                    details["fragment"] = original if original != sub.input_text else None
                    append(idx, subject, details, "textbook")
                    break
                batch = batch.model_copy(update={"ready": ready, "unresolved": ()})
                origin = details
            for pending in batch.unresolved:
                candidates = []
                for key in pending.candidate_ids:
                    chosen = resolve_proposal_points(
                        db, scope, [point], original, selected_identity=key
                    ).ready[0]
                    candidates.append(
                        {
                            "id": key,
                            "name": chosen.definition.name,
                            "description": (
                                chosen.definition.structured_identity.get("sense")
                                or chosen.definition.structured_identity.get("boundary")
                                or "、".join(p.name for p in chosen.points)
                                or chosen.definition.source_reference
                            )[:120],
                        }
                    )
                append(
                    idx,
                    subject,
                    {
                        "reason": pending.reason,
                        "candidate_ids": list(pending.candidate_ids),
                        "candidates": candidates,
                        "evidence": original[:200],
                        "fragment": original if original != sub.input_text else None,
                    },
                    "unresolved",
                )
            for result in batch.ready:
                target = result.model_copy(update={"source_index": idx})
                k = (scope.subject_id, target.identity_key)
                if k in seen:
                    row = seen[k]
                    value = json.loads(str(row.decision_json))
                    prior = ResolvedTarget.model_validate(value["target"])
                    value["target"] = merge_textbook_targets(prior, target).model_dump(mode="json")
                    row.decision_json = canonical(value)
                    continue
                choices = legacy_candidates(db, scope, target)
                decision = {
                    **origin,
                    "target": target.model_dump(mode="json"),
                    "catalog_revision": batch.catalog_revision,
                }
                if choices:
                    decision.update(_legacy_options(db, scope, choices))
                row = append(
                    idx, subject, decision, target.target_slot, "unresolved" if choices else "ready"
                )
                seen[k] = row
            if not batch.remaining_count:
                break
            if not batch.ready or offset >= 120:
                raise ConflictError("材料目标过多，请拆分后重新提交")
            offset += len(batch.ready)
    if not ordinal:
        append(0, None, {"reason": "missing_evidence"}, "no_target")
    db.flush()


def choose(
    db: Session, sub: LearningSubmission, intent: LearningIntent, body: ResolveSelection
) -> ResolutionSlot:
    row = db.scalar(
        select(ResolutionSlot)
        .where(
            ResolutionSlot.family_id == sub.family_id,
            ResolutionSlot.submission_id == sub.id,
            ResolutionSlot.id == body.slot_id,
            ResolutionSlot.input_revision == intent.input_revision,
            ResolutionSlot.state == "unresolved",
        )
        .with_for_update()
    )
    if row is None:
        raise ConflictError("候选已处理或已过期")
    subject = subject_for(db, sub, str(row.subject_id or body.subject_id or ""))
    scope = scope_for(sub, subject)
    data = json.loads(str(row.decision_json))
    idx = int(row.source_index or 0)
    if body.textbook_confirmation and not data.get("textbook", {}).get("suggestion"):
        raise ConflictError("没有本次可以确认的知识建议")
    if data.get("textbook", {}).get("suggestion") and data["reason"] != "legacy_progress":
        result = accept_definition(
            db,
            scope,
            AnalysisProposal.model_validate_json(str(sub.proposal_json)),
            idx,
            data.get("fragment") or str(sub.input_text or ""),
            data,
            body,
        )
        choices = legacy_candidates(db, scope, result)
        if choices:
            data.update(_legacy_options(db, scope, choices))
            data["target"] = result.model_dump(mode="json")
            row.decision_json = canonical(data)
            return row
    elif body.supplement:
        if data["reason"] not in {"unregistered_identity", "subject_required", "missing_evidence"}:
            raise ConflictError("请先核对已登记的候选")
        extra = body.supplement
        fragment = EvidenceFragment(
            key=digest(["manual", row.id, extra.evidence]),
            source="parent_text",
            detail=extra.evidence,
        )
        result = register_private_definition(
            db,
            scope,
            IdentityTarget(
                kind=extra.kind,
                structured_identity=extra.structured_identity,
                source_index=idx,
                evidence=(fragment,),
            ),
            name=extra.name,
            confirmed=extra.confirmed,
            independent_from=extra.independent_from,
        )
        choices = legacy_candidates(db, scope, result)
        if choices:
            row.subject_id = subject.id
            row.decision_json = canonical(
                {"target": result.model_dump(mode="json"), **_legacy_options(db, scope, choices)}
            )
            return row
    elif body.candidate_id not in data.get("candidate_ids", []):
        raise ConflictError("不属于本次匹配计划的候选")
    elif data["reason"] == "legacy_progress":
        result = ResolvedTarget.model_validate(data["target"])
        if body.candidate_id not in legacy_candidates(db, scope, result):
            raise ConflictError("历史归属已变化，请刷新")
        data["selected_legacy"] = body.candidate_id
    else:
        proposal = AnalysisProposal.model_validate_json(str(sub.proposal_json))
        batch = resolve_proposal_points(
            db,
            scope,
            [proposal.knowledge_points[idx]],
            data.get("fragment") or str(sub.input_text or ""),
            selected_identity=body.candidate_id,
        )
        if len(batch.ready) != 1:
            raise ConflictError("候选已改变，请重新确认")
        result = batch.ready[0].model_copy(update={"source_index": idx})
        choices = legacy_candidates(db, scope, result)
        if choices:
            row.decision_json = canonical(
                {"target": result.model_dump(mode="json"), **_legacy_options(db, scope, choices)}
            )
            return row
    data["target"] = result.model_dump(mode="json")
    row.subject_id = subject.id
    row.decision_json = canonical(data)
    row.state = "ready"
    return row
