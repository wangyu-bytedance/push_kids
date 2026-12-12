"""Keep model suggestions distinct from approvals in the existing per-input slots."""

from __future__ import annotations

from sqlalchemy.orm import Session

from push_kids.agent_processing.contracts import AnalysisProposal
from push_kids.knowledge.catalog_contracts import (
    EvidenceFragment,
    KnowledgeScope,
    ResolvedTarget,
)
from push_kids.knowledge.textbook_definitions import (
    confirm_textbook_definition,
    prepare_textbook_definition,
)
from push_kids.learning.schemas import ResolveSelection
from push_kids.platform.errors import ConflictError


def proposed_definition(
    db: Session,
    scope: KnowledgeScope,
    proposal: AnalysisProposal,
    idx: int,
    original: str,
) -> tuple[dict, tuple[ResolvedTarget, ...]]:
    hint = proposal._textbook_hints[idx]
    plan = prepare_textbook_definition(
        db, scope, proposal.knowledge_points[idx], original, hint, source_index=idx
    )
    source = hint["source"]
    origin = {
        "source": source,
        "reason": hint["reason"],
        "reference": hint["reference"] if source == "textbook" else "",
    }
    if plan.ready:
        return {"textbook": origin}, plan.ready
    reason = "textbook_conflict" if hint.get("conflict") else plan.reason
    return {
        "textbook": {**origin, "suggestion": plan.supplement},
        "reason": reason,
        "candidate_ids": list(plan.candidate_ids),
        "candidates": list(plan.candidates),
        "textbook_evidence": [e.model_dump(mode="json") for e in plan.evidence],
        "evidence": plan.supplement["evidence"] if plan.supplement else original[:200],
    }, ()


def accept_definition(
    db: Session,
    scope: KnowledgeScope,
    proposal: AnalysisProposal,
    idx: int,
    original: str,
    data: dict,
    body: ResolveSelection,
) -> ResolvedTarget:
    provenance = data["textbook"]
    proposed = provenance.get("suggestion")
    if not proposed:
        raise ConflictError("请核对教材或补充缺少的材料")
    if body.candidate_id:
        if body.candidate_id not in data["candidate_ids"]:
            raise ConflictError("不属于本次的候选")
        refreshed = prepare_textbook_definition(
            db,
            scope,
            proposal.knowledge_points[idx],
            original,
            {**proposed, "source": provenance["source"]},
            source_index=idx,
            selected_identity=body.candidate_id,
        )
        if len(refreshed.ready) != 1:
            raise ConflictError("候选已变化，请重新核对")
        return refreshed.ready[0]
    confirmation = body.textbook_confirmation
    if not confirmation or confirmation.kind != proposed["kind"]:
        raise ConflictError("请在当前建议中核对后确认")
    if data["reason"] == "ambiguous_identity" and not confirmation.independent_from:
        raise ConflictError("请改选已有知识，或明确新知识与已有知识的区别")
    fragments = tuple(EvidenceFragment.model_validate(e) for e in data["textbook_evidence"])
    try:
        target = confirm_textbook_definition(
            db, scope, **confirmation.model_dump(), source_index=idx, evidence_fragments=fragments
        )
    except ValueError as exc:
        raise ConflictError("请核对知识点范围和本次考点是否与材料依据一致") from exc
    data["confirmed_definition"] = confirmation.model_dump(mode="json")
    return target
