"""Resolve literal evidence through the approved catalogue. No model-selected identifiers."""

import uuid

from sqlalchemy import delete
from sqlalchemy.orm import Session

from push_kids.agent_processing.contracts import EvidenceReference, KnowledgeProposal
from push_kids.knowledge.catalog_contracts import KnowledgeScope
from push_kids.knowledge.catalog_repository import register_target, resolve_proposal_points
from push_kids.mistakes.models import MistakeKnowledgeLink, MistakeQuestion
from push_kids.platform.errors import ConflictError


def classify(
    db: Session,
    q: MistakeQuestion,
    fragments: list[str] | None = None,
    *,
    image_pages: tuple[int, ...] = (),
) -> None:
    text = str(q.question)
    if fragments is not None and any(x not in text for x in fragments):
        raise ValueError("请从原题中指定知识点依据")
    scope = KnowledgeScope(
        family_id=str(q.family_id),
        child_id=str(q.child_id),
        subject_id=str(q.subject_id),
        subject_name=str(q.subject_name),
    )
    evidence = fragments if fragments is not None else [text[:120]]
    proposals = [
        KnowledgeProposal(
            name=x,
            subject_name=scope.subject_name,
            category="汉字" if scope.subject_name == "语文" and len(x) == 1 else "知识点",
            direct_evidence=[
                EvidenceReference(source="image", image_index=page, detail=x)
                for page in image_pages
            ]
            if image_pages
            else [EvidenceReference(source="parent_text", detail=x)],
        )
        for x in evidence
        if x
    ]
    resolved = resolve_proposal_points(db, scope, proposals, text) if proposals else None
    targets = {r.identity_key: r for r in resolved.ready} if resolved else {}
    if fragments and (not targets or (resolved and resolved.unresolved)):
        raise ConflictError("没有唯一的规范归属，请保留待归类或修改依据")
    if sum(max(1, len(r.points)) for r in targets.values()) > 20:
        if fragments:
            raise ValueError("请分次核对知识点")
        targets = {}
    db.execute(
        delete(MistakeKnowledgeLink).where(
            MistakeKnowledgeLink.family_id == q.family_id,
            MistakeKnowledgeLink.child_id == q.child_id,
            MistakeKnowledgeLink.question_id == q.id,
        )
    )
    for target in targets.values():
        cid = register_target(db, scope, target)
        for point in target.points or (None,):
            db.add(
                MistakeKnowledgeLink(
                    family_id=q.family_id,
                    child_id=q.child_id,
                    question_id=q.id,
                    concept_id=cid,
                    name=target.definition.name,
                    point_id=str(uuid.uuid5(uuid.UUID(cid), point.code)) if point else "",
                    point_name=point.name if point else None,
                    target_json=target.model_dump_json(),
                )
            )
    q.state = "pending" if targets else "unclassified"
    q.question_type = next(iter(targets.values())).definition.name if len(targets) == 1 else None
    db.flush()
