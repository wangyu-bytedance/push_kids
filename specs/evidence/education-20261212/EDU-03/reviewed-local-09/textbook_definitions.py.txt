"""Bounded structural matching and first confirmation of textbook fallback definitions.

These commands do not contact a provider or create learning facts. The learning
owner persists suggestions and owns the surrounding permission/version checks.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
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
    reviewed_identities,
    validate_scope,
)
from push_kids.knowledge.content_contracts import (
    ContentView,
    DefinitionKey,
    Hanzi,
    Math,
    Sentence,
    SummaryFallback,
    TargetProposal,
    Word,
)
from push_kids.knowledge.content_templates import (
    content_parts,
    same_observed_points,
    semantic_key,
    target_supported,
)
from push_kids.knowledge.curriculum_directory_contracts import Resolution
from push_kids.knowledge.identity import (
    CATALOG_REVISION,
    canonical_identity_key,
    definition_signature,
    education_signature,
    family_catalog_scope,
    is_grammar_task,
    resolve_targets,
)
from push_kids.knowledge.identity_models import DefinitionMap, KnowledgeConceptDefinition
from push_kids.knowledge.ordered_collections import read_complete_content
from push_kids.knowledge.private_observations import normalized_description, private_observations
from push_kids.platform.errors import (
    ClientUpgradeRequiredError,
    ConflictError,
    ConsentRequiredError,
)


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
    # A v2 semantic digest cannot be losslessly turned into a legacy goal and
    # boundary. Keep the item unresolved without offering a duplicate v1 write.
    if any(row.catalog_revision == "edu-def-2" for row in rows):
        return TextbookDefinitionPlan(reason="client_upgrade_required", evidence=fragments)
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
    if any(row.catalog_revision == "edu-def-2" for row in rows):
        raise ClientUpgradeRequiredError("已有新版知识定义，请升级后重新核对")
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


def _definition_facts(
    db: Session,
    scope: KnowledgeScope,
    target: TargetProposal,
    view: ContentView,
    *,
    lock: bool,
    target_sources: Mapping[str, tuple[str, str]] | None,
    word_sources: Mapping[str, tuple[str, str]] | None,
) -> tuple[DefinitionKey, str]:
    """Use immutable 02 content and 04's reviewed bindings, never a display-name match."""
    validate_scope(db, scope)
    if (
        scope.subject_id != target.subject_id
        or target.content_id != view.content_id
        or view.issue
        or view.read_only
        or view.part != 1
        or isinstance(view.content, SummaryFallback)
        or target.kind != view.content.kind
        or not same_observed_points(view.observed_points, target.focus)
    ):
        raise ConflictError("请重新核对目标和当前内容")
    stored, value = read_complete_content(db, scope.family_id, scope.child_id, target.content_id)
    if (
        not same_observed_points(stored.observed_points, view.observed_points)
        or stored.model_copy(update={"observed_points": view.observed_points}) != view
    ):
        raise ConflictError("内容或考点已变化")
    # Only the command owner can reload and authorize the physical source edges.
    # Never infer an absent quote from the target, including for old pending proposals.
    if word_sources is not None:
        if target_sources is not None or not isinstance(value, Word):
            raise ConflictError("请重新核对目标来源")
        target_sources = word_sources
    if not isinstance(target_sources, Mapping) or not target_sources:
        raise ConflictError("请提供每道题的直接依据")
    if not target_supported(value, target, target_sources):
        raise ConflictError("目标与题目任务不符，请重新核对")
    try:
        content_parts(
            value,
            content_id=view.content_id,
            revision=view.content_revision,
            source_ids=target.source_ids,
            points=target.focus,
            unknown_fields=view.unknown_fields,
            unasked_fields=view.unasked_fields,
        )
        key = semantic_key(
            scope.subject_name, value, target=target, unknown_fields=view.unknown_fields
        )
    except ValueError:
        raise ConflictError("目标与内容依据不一致") from None
    if not key:
        raise ConflictError("知识定义缺少区分条件")
    if isinstance(value, Hanzi):
        name = value.character
    elif isinstance(value, Word):
        name = value.lemma
    elif isinstance(value, Sentence):
        name = value.function
    elif isinstance(value, Math):
        name = value.problem_family
    else:
        name = value.title
    mapped = reviewed_identities(db, scope, [key], lock=lock).get(key)
    if mapped:
        if mapped[3] != value.kind:
            raise ConflictError("知识类型存在冲突")
        return DefinitionKey(
            kind=value.kind,
            semantic_key=key,
            signature_version=2 if mapped[1].startswith("cn2:") else 1,
            canonical_id=mapped[0],
        ), name
    # A missing reviewed result can also mean ambiguity, a revoked binding or corrupt data.
    check = (
        select(DefinitionMap.id)
        .where(
            DefinitionMap.scope_key.in_(("public", family_catalog_scope(scope.family_id))),
            DefinitionMap.subject_name == scope.subject_name,
            DefinitionMap.semantic_key == key,
        )
        .limit(1)
    )
    if db.scalar(check.with_for_update() if lock else check) is not None:
        raise ConflictError("已有定义映射需要复核")
    return DefinitionKey(
        kind=value.kind, signature_version=2, semantic_key=key, canonical_id=None
    ), name


def prepare_education_definition(
    db: Session,
    scope: KnowledgeScope,
    target: TargetProposal,
    content: ContentView,
    *,
    target_sources: Mapping[str, tuple[str, str]] | None = None,
    word_sources: Mapping[str, tuple[str, str]] | None = None,
) -> DefinitionKey:
    """Inspect a current, server-owned target. This neither registers nor confirms it."""
    return _definition_facts(
        db,
        scope,
        target,
        content,
        lock=False,
        target_sources=target_sources,
        word_sources=word_sources,
    )[0]


def confirm_education_definition(
    db: Session,
    scope: KnowledgeScope,
    target: TargetProposal,
    content: ContentView,
    *,
    result: Resolution,
    confirmed: bool,
    independent_from: str | None = None,
    target_sources: Mapping[str, tuple[str, str]] | None = None,
    word_sources: Mapping[str, tuple[str, str]] | None = None,
) -> DefinitionKey:
    """First private confirmation only, inside the caller's locked, versioned command.

    The command owner reloads the authorized target, evidence and decision before
    invoking this service and owns replay, commit and rollback. No learning writes.
    """
    if confirmed is not True:
        raise ConsentRequiredError("请先确认本条新知识定义")
    if (
        target.target_id != result.target_id
        or set(target.question_ids) != set(result.question_ids)
        or result.resolution != "needs_definition_confirmation"
        or result.identity_state != "needs_confirmation"
        or result.canonical_id is not None
        or result.coverage_eligible
        or result.origin.citations
        or result.origin.kind not in ("ai_personal", "parent_manual")
        or result.origin.lookup in ("ambiguous", "missing_material", "verified")
        or (
            independent_from is not None
            and (not independent_from.strip() or len(independent_from) > 300)
        )
    ):
        raise ConflictError("请重新核对当前目标的定义与来源")
    definition, name = _definition_facts(
        db,
        scope,
        target,
        content,
        lock=True,
        target_sources=target_sources,
        word_sources=word_sources,
    )
    if definition.canonical_id:
        raise ConflictError("已存在等价定义，请重新核对候选")
    private = family_catalog_scope(scope.family_id)
    signature = education_signature(private, definition.semantic_key)
    concept = KnowledgeConceptDefinition
    matches = db.scalars(
        select(concept.id)
        .where(
            concept.scope_key.in_(("public", private)),
            concept.subject_name == scope.subject_name,
            concept.name == name,
            concept.active.is_(True),
        )
        .order_by(concept.id)
        .limit(21)
        .with_for_update()
    ).all()
    if len(matches) > 20:
        raise ConflictError("候选过多，请进一步核对")
    if (matches or result.candidates) and not independent_from:
        raise ConsentRequiredError("请说明与相近知识的区别")
    if (
        db.scalar(
            select(concept.id)
            .where(
                concept.scope_key == private,
                concept.subject_name == scope.subject_name,
                concept.definition_signature == signature,
            )
            .limit(1)
            .with_for_update()
        )
        is not None
    ):
        raise ConflictError("已有定义需要重新核对")
    row = KnowledgeConceptDefinition(
        scope_key=private,
        family_id=scope.family_id,
        subject_name=scope.subject_name,
        target_kind=definition.kind,
        concept_code="edu2:" + signature,
        definition_signature=signature,
        name=name,
        catalog_revision="edu-def-2",
        structured_identity_json=json.dumps(
            {"semantic_key": definition.semantic_key}, separators=(",", ":")
        ),
        source_kind="parent_private",
        source_reference=independent_from or "家长确认个人知识定义",
    )
    db.add(row)
    db.flush()
    db.add(
        DefinitionMap(
            scope_key=private,
            subject_name=scope.subject_name,
            signature_version=2,
            semantic_key=definition.semantic_key,
            concept_id=row.id,
            original_signature=signature,
            reviewed=True,
        )
    )
    db.flush()
    return definition.model_copy(update={"canonical_id": str(row.id)})
