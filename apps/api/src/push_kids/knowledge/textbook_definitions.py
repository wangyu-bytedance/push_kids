"""Bounded structural matching and first confirmation of textbook fallback definitions.

These commands do not contact a provider or create learning facts. The learning
owner persists suggestions and owns the surrounding permission/version checks.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from pydantic import Field
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from push_kids.knowledge.catalog_contracts import (
    CanonicalDefinition,
    CatalogueValue,
    EvidenceFragment,
    IdentityTarget,
    KnowledgeScope,
    ProposalPoint,
    ResolvedTarget,
    TargetKind,
)
from push_kids.knowledge.catalog_repository import (
    _ensure_definition,
    _fragments,
    _register_definition,
    validate_scope,
)
from push_kids.knowledge.identity import (
    CATALOG_REVISION,
    canonical_identity_key,
    definition_signature,
    family_catalog_scope,
    is_grammar_task,
    resolve_targets,
)
from push_kids.knowledge.identity_models import KnowledgeConceptDefinition
from push_kids.knowledge.private_observations import normalized_description, private_observations
from push_kids.platform.errors import ConflictError, ConsentRequiredError


class PrivateDefinitionSuggestion(CatalogueValue):
    name: str = Field(min_length=1, max_length=120)
    kind: TargetKind
    goal: str = Field(min_length=1, max_length=300)
    boundary: str = Field(min_length=1, max_length=300)
    focus: str = Field(min_length=1, max_length=300)
    evidence: str = Field(min_length=1, max_length=300)


class TextbookDefinitionPlan(CatalogueValue):
    ready: tuple[ResolvedTarget, ...] = Field(default=(), max_length=20)
    reason: str | None = None
    candidate_ids: tuple[str, ...] = Field(default=(), max_length=20)
    candidates: tuple[dict[str, str], ...] = Field(default=(), max_length=20)
    supplement: dict[str, Any] | None = None
    evidence: tuple[EvidenceFragment, ...] = Field(default=(), max_length=20)


def _kind(scope: KnowledgeScope, point: ProposalPoint, evidence: str, goal: str) -> TargetKind:
    if scope.subject_name == "语文" and any(t in point.category for t in ("汉字", "生字", "识字")):
        return "hanzi"
    if scope.subject_name == "英语":
        if is_grammar_task(point.name, point.category, evidence, goal):
            return "concept"
        if re.fullmatch(r"[A-Za-z]+(?:[-'][A-Za-z]+)*", point.name.strip()):
            return "word"
        if any(t in point.category for t in ("句", "表达")):
            return "sentence"
    return "math" if scope.subject_name == "数学" else "concept"


def _definition(
    scope: KnowledgeScope, suggestion: PrivateDefinitionSuggestion
) -> CanonicalDefinition:
    values = (
        suggestion.name,
        suggestion.goal,
        suggestion.boundary,
        suggestion.focus,
        suggestion.evidence,
    )
    if any(not value.strip() for value in values):
        raise ValueError("请填写知识名称、学习目标、适用边界、本次考点与材料依据")
    identity = {
        "goal": normalized_description(suggestion.goal),
        "boundary": normalized_description(suggestion.boundary),
    }
    if suggestion.kind == "hanzi":
        char = suggestion.name.strip()
        if len(char) != 1 or not "\u3400" <= char <= "\u9fff" or char not in suggestion.evidence:
            raise ValueError("汉字须按有来源的单字确认")
        # Recognition, handwriting and dictation are observations of one character.
        identity = {"character": char}
    elif suggestion.kind == "word":
        lemma = normalized_description(suggestion.name)
        if not re.fullmatch(r"[a-z]+(?:[-'][a-z]+)*", lemma) or not re.search(
            r"(?<![A-Za-z])" + re.escape(lemma) + r"(?![A-Za-z])",
            suggestion.evidence,
            flags=re.IGNORECASE,
        ):
            raise ValueError("词条须有直接来源且义项明确")
        identity = {"lemma": lemma, "sense": identity["goal"], "boundary": identity["boundary"]}
    provisional = CanonicalDefinition(
        scope_key=family_catalog_scope(scope.family_id),
        family_id=scope.family_id,
        subject_name=scope.subject_name,
        kind=suggestion.kind,
        code="private",
        name=suggestion.name.strip(),
        structured_identity=identity,
        source_kind="parent_private",
        source_reference="家长首次确认的学习目标与适用边界",
        revision=CATALOG_REVISION,
    )
    return provisional.model_copy(
        update={"code": "private-" + definition_signature(provisional)[:64]}
    )


def _registered(row: KnowledgeConceptDefinition) -> CanonicalDefinition:
    definition = CanonicalDefinition(
        scope_key=str(row.scope_key),
        family_id=str(row.family_id),
        subject_name=str(row.subject_name),
        kind=row.target_kind,
        code=str(row.concept_code),
        name=str(row.name),
        structured_identity=json.loads(str(row.structured_identity_json)),
        source_kind="parent_private",
        source_reference=str(row.source_reference),
        revision=str(row.catalog_revision),
    )
    if definition_signature(definition) != row.definition_signature:
        raise ValueError("私有定义身份无法核实")
    return definition


def _candidates(
    db: Session, scope: KnowledgeScope, definition: CanonicalDefinition
) -> list[KnowledgeConceptDefinition]:
    # Exact structural matching is indexed; same-name rows only expose ambiguity.
    # Never truncate and then claim either absence or uniqueness.
    base = select(KnowledgeConceptDefinition).where(
        KnowledgeConceptDefinition.scope_key == family_catalog_scope(scope.family_id),
        KnowledgeConceptDefinition.family_id == scope.family_id,
        KnowledgeConceptDefinition.subject_name == scope.subject_name,
        KnowledgeConceptDefinition.active.is_(True),
    )
    exact = db.scalar(
        base.where(
            KnowledgeConceptDefinition.definition_signature == definition_signature(definition)
        ).limit(1)
    )
    if exact is not None:
        return [exact]
    return list(
        db.scalars(
            base.where(KnowledgeConceptDefinition.name == definition.name)
            .order_by(KnowledgeConceptDefinition.id)
            .limit(21)
        )
    )


def _target(
    definition: CanonicalDefinition,
    evidence: tuple[EvidenceFragment, ...],
    focus: str,
    source_index: int,
) -> ResolvedTarget:
    points, support = private_observations(evidence, focus)
    key = canonical_identity_key(definition)
    return ResolvedTarget(
        source_index=source_index,
        target_slot=key,
        identity_key=key,
        definition=definition,
        points=points,
        evidence=evidence,
        point_evidence=support,
    )


def prepare_textbook_definition(
    db: Session,
    scope: KnowledgeScope,
    point: ProposalPoint,
    input_text: str,
    hint: dict[str, Any],
    *,
    source_index: int = 0,
    selected_identity: str | None = None,
) -> TextbookDefinitionPlan:
    """Called after the controlled resolver found no unambiguous target; never writes."""
    validate_scope(db, scope)
    if hint.get("conflict"):
        return TextbookDefinitionPlan(reason="ambiguous_identity")
    fragments = _fragments(point, input_text)
    if not fragments:
        return TextbookDefinitionPlan(reason="missing_evidence")
    if hint.get("source") not in {"textbook", "ai"}:
        return TextbookDefinitionPlan(reason="unregistered_identity")
    try:
        suggestion = PrivateDefinitionSuggestion(
            name=point.name,
            kind=_kind(
                scope, point, "\n".join(f.detail for f in fragments), str(hint.get("goal") or "")
            ),
            goal=hint.get("goal", ""),
            boundary=hint.get("boundary", ""),
            focus=hint.get("focus", ""),
            evidence=next(
                (
                    f.detail
                    for f in fragments
                    if normalized_description(str(hint.get("focus", "")))
                    in normalized_description(f.detail)
                ),
                fragments[0].detail,
            ),
        )
        definition = _definition(scope, suggestion)
        _target(definition, fragments, suggestion.focus, source_index)
    except ValueError:
        return TextbookDefinitionPlan(reason="missing_evidence")
    draft = suggestion.model_dump(mode="json")
    try:
        rows = _candidates(db, scope, definition)
    except SQLAlchemyError:
        return TextbookDefinitionPlan(
            reason="history_unavailable", supplement=draft, evidence=fragments
        )
    if len(rows) > 20:
        return TextbookDefinitionPlan(
            reason="history_incomplete", supplement=draft, evidence=fragments
        )
    try:
        definitions = [_registered(row) for row in rows]
    except ValueError:
        return TextbookDefinitionPlan(
            reason="history_unavailable", supplement=draft, evidence=fragments
        )
    by_key = {canonical_identity_key(value): value for value in definitions}
    if selected_identity is not None:
        if selected_identity not in by_key:
            raise ConflictError("所选知识不属于本批有效候选")
        result = by_key[selected_identity]
    elif canonical_identity_key(definition) in by_key:
        result = by_key[canonical_identity_key(definition)]
    elif by_key:
        options = tuple(
            {
                "id": key,
                "name": value.name,
                "description": " · ".join(
                    filter(
                        None,
                        (
                            value.structured_identity.get("goal"),
                            value.structured_identity.get("sense"),
                            value.structured_identity.get("boundary"),
                        ),
                    )
                )[:120]
                or value.source_reference[:120],
            }
            for key, value in by_key.items()
        )
        return TextbookDefinitionPlan(
            reason="ambiguous_identity",
            candidate_ids=tuple(by_key),
            candidates=options,
            supplement=draft,
            evidence=fragments,
        )
    else:
        return TextbookDefinitionPlan(
            reason="unregistered_identity", supplement=draft, evidence=fragments
        )
    return TextbookDefinitionPlan(
        ready=(_target(result, fragments, suggestion.focus, source_index),)
    )


def confirm_textbook_definition(
    db: Session,
    scope: KnowledgeScope,
    *,
    name: str,
    kind: TargetKind,
    goal: str,
    boundary: str,
    focus: str,
    evidence: str,
    confirmed: bool,
    source_index: int = 0,
    independent_from: str | None = None,
    evidence_fragments: tuple[EvidenceFragment, ...] = (),
) -> ResolvedTarget:
    """Recheck at confirmation; caller commits definition, occurrence and receipt atomically."""
    validate_scope(db, scope)
    if not confirmed:
        raise ConsentRequiredError("请明确确认首次新增知识")
    suggestion = PrivateDefinitionSuggestion(
        name=name, kind=kind, goal=goal, boundary=boundary, focus=focus, evidence=evidence
    )
    definition = _definition(scope, suggestion)
    if suggestion.kind == "hanzi":
        source = EvidenceFragment(
            key="confirmed:" + hashlib.sha256(evidence.encode()).hexdigest(),
            source="parent_text",
            detail=evidence,
        )
        controlled = resolve_targets(
            scope,
            (
                IdentityTarget(
                    kind="hanzi",
                    structured_identity=definition.structured_identity,
                    evidence=evidence_fragments or (source,),
                    source_index=source_index,
                ),
            ),
        )
        if controlled.ready:
            return controlled.ready[0]
    if independent_from is not None:
        if not independent_from.strip() or len(independent_from) > 300:
            raise ValueError("请亲自填写与已有候选的区别")
        definition = definition.model_copy(update={"source_reference": independent_from.strip()})
    fragment = EvidenceFragment(
        key="confirmed:" + hashlib.sha256(evidence.encode()).hexdigest(),
        source="parent_text",
        detail=evidence,
    )
    fragments = tuple({f.key: f for f in evidence_fragments}.values())
    if not any(f.detail == evidence for f in fragments):
        fragments = (*fragments, fragment)
    if len(fragments) > 20:
        raise ValueError("一次最多保留20份材料依据")
    _target(definition, fragments, focus, source_index)
    try:
        rows = _candidates(db, scope, definition)
    except SQLAlchemyError as exc:
        raise ConflictError("历史查询暂不可用，请重试核对后再确认") from exc
    if len(rows) > 20:
        raise ConflictError("历史候选不完整，请先核对已有知识")
    exact = [row for row in rows if row.definition_signature == definition_signature(definition)]
    if exact:
        try:
            definition = _registered(exact[0])
        except ValueError as exc:
            raise ConflictError("历史身份无法核实，请重新核对") from exc
    elif rows and not independent_from:
        raise ConflictError("存在同名不同范围的知识，请先核对已有候选")
    else:
        row = _ensure_definition(db, definition)
        definition = _registered(row)
    resolved = _target(definition, fragments, focus, source_index)
    _register_definition(db, resolved)
    return resolved


def merge_textbook_targets(prior: ResolvedTarget, target: ResolvedTarget) -> ResolvedTarget:
    """Merge a batch's observations, keeping each private point's exact source links."""
    if prior.identity_key != target.identity_key:
        raise ConflictError("不能合并不同知识目标")
    evidence = tuple({f.key: f for f in (*prior.evidence, *target.evidence)}.values())
    points = tuple({p.code: p for p in (*prior.points, *target.points)}.values())
    if len(evidence) > 20 or len(points) > 20:
        raise ConflictError("同一知识目标的材料过多，请分批确认")
    support: dict[str, tuple[str, ...]] = {}
    if prior.definition.source_kind == "parent_private":
        for point in points:
            _, observed = private_observations(evidence, point.rule)
            support.update(observed)
    return prior.model_copy(
        update={"evidence": evidence, "points": points, "point_evidence": support}
    )
