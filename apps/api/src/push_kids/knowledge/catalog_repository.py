"""Family-scoped catalogue commands participating in the caller's transaction."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from push_kids.knowledge.catalog_contracts import (
    CanonicalDefinition,
    EvidenceFragment,
    IdentityTarget,
    KnowledgeScope,
    ProposalPoint,
    ResolutionBatch,
    ResolvedTarget,
    UnresolvedTarget,
)
from push_kids.knowledge.identity import (
    CATALOG_REVISION,
    canonical_identity_key,
    definition_signature,
    education_identity_key,
    family_catalog_scope,
    is_grammar_task,
    resolve_targets,
)
from push_kids.knowledge.identity_models import (
    DefinitionMap,
    ExamPointDefinition,
    KnowledgeConceptDefinition,
)
from push_kids.knowledge.math_concepts import DECOMPOSITION_EXCLUDED_CATEGORIES
from push_kids.knowledge.math_identity import MATH_STANDARD_POINT, resolve_standard_math
from push_kids.knowledge.private_observations import (
    private_observations,
    verify_private_observations,
)
from push_kids.persistence.models import Child, KnowledgeItem, Subject
from push_kids.platform.errors import ConflictError, ConsentRequiredError, NotFoundError


def validate_scope(db: Session, scope: KnowledgeScope) -> None:
    allowed = db.scalar(
        select(Subject.id)
        .join(Child, Child.id == Subject.child_id)
        .where(
            Subject.id == scope.subject_id,
            Subject.family_id == scope.family_id,
            Subject.child_id == scope.child_id,
            Subject.name == scope.subject_name,
            Subject.kind == "learning",
            Child.id == scope.child_id,
            Child.family_id == scope.family_id,
        )
    )
    if allowed is None:
        raise NotFoundError("学习科目不存在")


def _serialized_identity(value: dict[str, str]) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def definition_id(definition: CanonicalDefinition) -> str:
    return str(
        uuid.uuid5(uuid.NAMESPACE_URL, "push-kids:concept:" + definition_signature(definition))
    )


def _ensure_definition(db: Session, definition: CanonicalDefinition) -> KnowledgeConceptDefinition:
    signature = definition_signature(definition)
    row = db.scalar(
        select(KnowledgeConceptDefinition)
        .where(
            KnowledgeConceptDefinition.scope_key == definition.scope_key,
            KnowledgeConceptDefinition.subject_name == definition.subject_name,
            KnowledgeConceptDefinition.definition_signature == signature,
        )
        .with_for_update()
    )
    if row is not None:
        if (
            row.structured_identity_json != _serialized_identity(definition.structured_identity)
            or not row.active
        ):
            raise ConflictError("知识定义已变化，请重新核对")
        return row
    row = KnowledgeConceptDefinition(
        id=definition_id(definition),
        scope_key=definition.scope_key,
        family_id=definition.family_id,
        subject_name=definition.subject_name,
        target_kind=definition.kind,
        concept_code=definition.code,
        definition_signature=signature,
        structured_identity_json=_serialized_identity(definition.structured_identity),
        name=definition.name,
        source_kind=definition.source_kind,
        source_reference=definition.source_reference,
        catalog_revision=definition.revision,
    )
    try:
        with db.begin_nested():
            db.add(row)
            db.flush()
    except IntegrityError:
        existing = db.scalar(
            select(KnowledgeConceptDefinition)
            .where(
                KnowledgeConceptDefinition.scope_key == definition.scope_key,
                KnowledgeConceptDefinition.subject_name == definition.subject_name,
                KnowledgeConceptDefinition.definition_signature == signature,
            )
            .with_for_update()
        )
        if existing is None:
            raise
        if not existing.active or existing.structured_identity_json != _serialized_identity(
            definition.structured_identity
        ):
            raise ConflictError("知识定义已变化，请重新核对") from None
        return existing
    return row


def verify_resolution(db: Session, scope: KnowledgeScope, resolved: ResolvedTarget) -> None:
    if (
        resolved.definition.subject_name != scope.subject_name
        or resolved.identity_key != canonical_identity_key(resolved.definition)
    ):
        raise ConflictError("知识归属与本次输入不一致")
    if resolved.definition.scope_key == "public":
        result = resolve_targets(
            scope,
            (
                IdentityTarget(
                    kind=resolved.definition.kind,
                    structured_identity=resolved.definition.structured_identity,
                    evidence=resolved.evidence,
                    source_index=resolved.source_index,
                ),
            ),
        )
        if len(result.ready) != 1 or result.ready[0] != resolved:
            raise ConflictError("规范知识计划已失效，请重新核对")
        return
    if (
        resolved.definition.scope_key != family_catalog_scope(scope.family_id)
        or resolved.definition.family_id != scope.family_id
    ):
        raise NotFoundError("知识定义不存在")
    registered = db.scalar(
        select(KnowledgeConceptDefinition).where(
            KnowledgeConceptDefinition.id == definition_id(resolved.definition),
            KnowledgeConceptDefinition.family_id == scope.family_id,
            KnowledgeConceptDefinition.active.is_(True),
            KnowledgeConceptDefinition.definition_signature
            == definition_signature(resolved.definition),
        )
    )
    if registered is None:
        raise ConflictError("私有知识尚未确认")
    if (
        registered.structured_identity_json
        != _serialized_identity(resolved.definition.structured_identity)
        or registered.concept_code != resolved.definition.code
        or registered.target_kind != resolved.definition.kind
        or registered.subject_name != scope.subject_name
    ):
        raise ConflictError("私有知识归属已变化")
    verify_private_observations(resolved)


def bind_identity(
    db: Session,
    scope: KnowledgeScope,
    resolved: ResolvedTarget,
    knowledge: KnowledgeItem,
    *,
    reuse_legacy_confirmed: bool = False,
) -> str:
    validate_scope(db, scope)
    verify_resolution(db, scope, resolved)
    if (knowledge.family_id, knowledge.child_id, knowledge.subject_id) != (
        scope.family_id,
        scope.child_id,
        scope.subject_id,
    ):
        raise NotFoundError("知识点不存在")
    previous = knowledge.identity_key
    if (
        previous
        and previous != resolved.identity_key
        and (not str(previous).startswith("legacy:") or not reuse_legacy_confirmed)
    ):
        raise ConflictError("历史知识归属需明确确认，不能自动迁移进度")
    knowledge.identity_key = resolved.identity_key
    return _register_definition(db, resolved)


def register_target(db: Session, scope: KnowledgeScope, resolved: ResolvedTarget) -> str:
    """Register a verified source without manufacturing a child's learned item."""
    validate_scope(db, scope)
    verify_resolution(db, scope, resolved)
    return _register_definition(db, resolved)


def _register_definition(db: Session, resolved: ResolvedTarget) -> str:
    definition = _ensure_definition(db, resolved.definition)
    for point in resolved.points:
        row = db.scalar(
            select(ExamPointDefinition).where(
                ExamPointDefinition.concept_id == definition.id,
                ExamPointDefinition.point_code == point.code,
            )
        )
        if row is None:
            row = ExamPointDefinition(
                id=str(uuid.uuid5(uuid.UUID(definition.id), point.code)),
                concept_id=definition.id,
                point_code=point.code,
                name=point.name,
                rule=point.rule,
            )
            try:
                with db.begin_nested():
                    db.add(row)
                    db.flush()
            except IntegrityError:
                row = db.scalar(
                    select(ExamPointDefinition)
                    .where(
                        ExamPointDefinition.concept_id == definition.id,
                        ExamPointDefinition.point_code == point.code,
                    )
                    .with_for_update()
                )
                if row is None:
                    raise
        if not row.active or (row.name, row.rule) != (point.name, point.rule):
            raise ConflictError("考点定义已变化，请重新核对")
    db.flush()
    return str(definition.id)


def register_private_definition(
    db: Session,
    scope: KnowledgeScope,
    target: IdentityTarget,
    *,
    name: str,
    confirmed: bool,
    independent_from: str,
) -> ResolvedTarget:
    validate_scope(db, scope)
    if not confirmed:
        raise ConsentRequiredError("请明确确认添加家庭私有知识")
    if (
        not name.strip()
        or len(name) > 120
        or not independent_from.strip()
        or len(independent_from) > 300
    ):
        raise ValueError("请填写知识名称及其与已有概念的区别")
    identity = dict(target.structured_identity)
    if target.kind == "hanzi":
        char = unicodedata.normalize("NFC", identity.get("character", ""))
        if (
            len(char) != 1
            or not ("\u3400" <= char <= "\u9fff")
            or not any(char in e.detail for e in target.evidence)
        ):
            raise ValueError("请核对单字对象及来源")
        identity = {"character": char}
    elif target.kind == "word":
        if not all(identity.get(k, "").strip() for k in ("lemma", "sense")) or not any(
            identity["lemma"] in e.detail for e in target.evidence
        ):
            raise ValueError("词条和义项须明确且有直接来源")
        identity = {"lemma": identity["lemma"], "sense": identity["sense"]}
    else:
        key = {"math": "method_code", "sentence": "frame_code", "concept": "concept_code"}[
            target.kind
        ]
        code = identity.get(key, "")
        if (
            not re.fullmatch(r"[a-z][a-z0-9-]{1,60}", code)
            or not identity.get("boundary", "").strip()
        ):
            raise ValueError("请填写已明确的概念代码及其适用边界")
        identity = {key: code, "boundary": identity["boundary"]}
    if any(len(v) > 300 for v in identity.values()):
        raise ValueError("结构化知识描述过长")
    controlled = resolve_targets(scope, (target,))
    if controlled.ready:
        return controlled.ready[0]
    provisional = CanonicalDefinition(
        scope_key=family_catalog_scope(scope.family_id),
        family_id=scope.family_id,
        subject_name=scope.subject_name,
        kind=target.kind,
        code="private",
        name=name.strip(),
        structured_identity=identity,
        source_kind="parent_private",
        source_reference=independent_from.strip(),
        revision=CATALOG_REVISION,
    )
    definition = provisional.model_copy(
        update={"code": "private-" + definition_signature(provisional)[:64]}
    )
    points, support = private_observations(target.evidence)
    row = _ensure_definition(db, definition)
    if row.name != definition.name:
        definition = definition.model_copy(update={"name": str(row.name)})
    resolved = ResolvedTarget(
        source_index=target.source_index,
        target_slot=canonical_identity_key(definition),
        identity_key=canonical_identity_key(definition),
        definition=definition,
        points=points,
        evidence=target.evidence,
        point_evidence=support,
    )
    _register_definition(db, resolved)
    return resolved


def _fragments(point: ProposalPoint, input_text: str) -> tuple[EvidenceFragment, ...]:
    result: list[EvidenceFragment] = []
    for evidence in point.direct_evidence[:20]:
        detail = str(evidence.detail).strip()
        if not detail:
            continue
        source = str(evidence.source)
        if source not in {"image", "parent_text"} or (
            source == "image" and evidence.image_index is None
        ):
            continue
        if source == "parent_text" and not input_text.strip():
            continue
        if source == "parent_text" and detail not in input_text:
            # Original text is authoritative when an extraction paraphrases it.
            # Long unlocatable paraphrases stay unresolved until the parent supplies a fragment.
            if len(input_text.strip()) > 300:
                continue
            detail = input_text.strip()
        payload = f"{source}:{evidence.image_index}:{detail}"
        result.append(
            EvidenceFragment(
                key="fragment:" + hashlib.sha256(payload.encode()).hexdigest(),
                detail=detail,
                source=source,
                image_index=evidence.image_index,
            )
        )
    if not result and input_text.strip():
        detail = input_text.strip()
        if len(detail) <= 300:
            result.append(
                EvidenceFragment(
                    key="text:" + hashlib.sha256(detail.encode()).hexdigest(),
                    detail=detail,
                    source="parent_text",
                )
            )
    return tuple(result)


_HANZI = r"[\u3400-\u9fff]"
_CLAUSES = re.compile(r"[，,；;。！？!\n]")
_JOIN = r"(?:并且|以及|还有|和|与|及|跟|并|再)"
_ACTION = r"(?:认读|识读|识字|认字|认识|书写|写字|描红|笔顺|练写|听写)"
_ACTIONS = rf"{_ACTION}(?:{_JOIN}?{_ACTION})*"
_TYPE = r"(?:汉字|生字|单字)"
_LESSON = r"(?:(?:今天)?(?:(?:学习|练习|复习)了?|学了))"
_SEPARATOR = rf"(?:、|{_JOIN}|\s+)"
_NEXT_OBJECT = re.compile(rf"{_SEPARATOR}({_HANZI})")
_LIST = rf"{_HANZI}(?:{_NEXT_OBJECT.pattern})*"
_PREFIX = rf"(?:{_LESSON})?(?:{_ACTIONS}了?)?{_TYPE}?[：:]?"
_PHRASE = re.compile(rf"{_PREFIX}(?P<objects>{_LIST})(?:{_ACTIONS})?")
_NO_OBJECT = re.compile(rf"{_PREFIX}(?:{_ACTIONS})?")
_SYNTAX = re.compile(rf"{_ACTION}|{_TYPE}|{_LESSON}|{_JOIN}|今天|学会|这些|分别|这两个")


def _literal_list(value: str) -> bool:
    """A typed, unannotated character sequence. Descriptions use the grammar below."""
    return bool(
        re.fullmatch(rf"{_HANZI}+", value) and (len(value) == 1 or not _SYNTAX.search(value))
    )


def _hanzi_list(clause: str, *, literal: str = "") -> str:
    """Accept complete clauses only. Never turn unconsumed prose into objects."""
    words = re.sub(r"[“”‘’「」『』]", "", clause).strip()
    if _literal_list(words):
        return words
    if _NO_OBJECT.fullmatch(words):
        return ""
    match = _PHRASE.fullmatch(words)
    if match:
        # A delimiter is syntax at a delimiter position only. Thus 和、与 and
        # 清、和、晴 preserve the very characters which can also connect objects.
        objects = match["objects"]
        return objects[0] + "".join(m[1] for m in _NEXT_OBJECT.finditer(objects, 1))
    # A separate extracted list may be quoted as a whole with a task verb.
    # Even here the full source must match and only that exact list is eligible.
    if (
        literal
        and _literal_list(literal)
        and re.fullmatch(rf"{_PREFIX}{re.escape(literal)}(?:{_ACTIONS})?", words)
    ):
        return literal
    return ""


def _hanzi_objects(name: str) -> str:
    parts = [_hanzi_list(part) for part in _CLAUSES.split(name) if part.strip()]
    return "".join(parts) if all(parts) else ""


def _object_evidence(
    fragments: tuple[EvidenceFragment, ...], token: str, *, hanzi: bool, literal: str
) -> tuple[EvidenceFragment, ...]:
    """Do not assign a neighboring word's action to the current observed object."""
    selected: list[EvidenceFragment] = []
    for item in fragments:
        parts = _CLAUSES.split(item.detail)
        for i, part in enumerate(parts):
            if not part or token not in part:
                continue
            if hanzi:
                if token not in _hanzi_list(part, literal=literal):
                    continue
            elif len(set(re.findall(r"[A-Za-z]+", part))) > 1 and any(
                w in part for w in ("词义", "拼写", "听写", "意思")
            ):
                return ()
            if len(parts) == 1:
                selected.append(item)
            else:
                key = hashlib.sha256(f"{item.key}:{i}".encode()).hexdigest()
                selected.append(item.model_copy(update={"detail": part, "key": key}))
    return tuple(selected) if len(selected) <= 20 else ()


def resolve_proposal_points(
    db: Session,
    scope: KnowledgeScope,
    points: Sequence[ProposalPoint],
    input_text: str,
    *,
    offset: int = 0,
    selected_identity: str | None = None,
    teaching_goals: Sequence[str] = (),
    photo_identity_key: str | None = None,
) -> ResolutionBatch:
    """Adapt verified extraction hints; names select a type, never establish equivalence."""
    validate_scope(db, scope)
    if len(points) > 20:
        raise ValueError("一次最多解析20个提取目标")
    if offset < 0 or offset > 400:
        raise ValueError("无效的目标起点")
    if photo_identity_key is not None and len(points) != 1:
        raise ValueError("照片身份须逐项核对")
    # Parent-confirmed names are an exact lookup surface, never a semantic alias.
    # A name must also occur verbatim in this source before it can become a candidate.
    private_rows = (
        list(
            db.scalars(
                select(KnowledgeConceptDefinition)
                .where(
                    KnowledgeConceptDefinition.scope_key == family_catalog_scope(scope.family_id),
                    KnowledgeConceptDefinition.family_id == scope.family_id,
                    KnowledgeConceptDefinition.subject_name == scope.subject_name,
                    KnowledgeConceptDefinition.name.in_([point.name for point in points]),
                    KnowledgeConceptDefinition.active.is_(True),
                )
                .order_by(KnowledgeConceptDefinition.name, KnowledgeConceptDefinition.id)
                .limit(401)
            )
        )
        if points and photo_identity_key is None
        else []
    )
    ready: list[ResolvedTarget] = []
    unresolved: list[UnresolvedTarget] = []
    selected_found = False
    for index, point in enumerate(points):
        fragments = _fragments(point, input_text)
        if not fragments:
            unresolved.append(UnresolvedTarget(source_index=index, reason="missing_evidence"))
            continue
        evidence = "\n".join(e.detail for e in fragments)
        if photo_identity_key is not None:
            definitions = [
                resolve_standard_math(
                    point_code=MATH_STANDARD_POINT,
                    subject=scope.subject_name,
                    name=point.name,
                    focus="",
                    evidence=fragment.detail,
                )
                for fragment in fragments
                if fragment.source == "image"
            ]
            if len(definitions) != len(fragments) or any(
                definition is None
                or point.name != definition.name
                or canonical_identity_key(definition) != photo_identity_key
                for definition in definitions
            ):
                unresolved.append(
                    UnresolvedTarget(source_index=index, reason="unregistered_identity")
                )
                continue
            definition = definitions[0]
            assert definition is not None
            if selected_identity is not None and selected_identity != photo_identity_key:
                raise ConflictError("所选知识不属于本批有效候选")
            selected_found = selected_identity is not None
            target = IdentityTarget(
                kind="math",
                structured_identity=definition.structured_identity,
                evidence=fragments,
                source_index=index,
            )
            ready.extend(resolve_targets(scope, (target,)).ready)
            continue
        grammar = scope.subject_name == "英语" and is_grammar_task(
            point.name,
            point.category,
            evidence,
            teaching_goals[index] if index < len(teaching_goals) else "",
        )
        hints: list[tuple[str, dict[str, str]]] = []
        if scope.subject_name == "语文" and any(
            v in point.category for v in ("汉字", "生字", "识字")
        ):
            chars = _hanzi_objects(point.name)
            hints = [
                ("hanzi", {"character": char})
                for char in dict.fromkeys(chars)
                if "\u3400" <= char <= "\u9fff" and char in evidence
            ]
        elif scope.subject_name == "数学":
            hints = [
                ("math", {"method_code": code})
                for code in ("number-parts", "meeting", "catch-up")
                if code != "number-parts"
                or not any(marker in point.category for marker in DECOMPOSITION_EXCLUDED_CATEGORIES)
            ]
        elif scope.subject_name == "英语":
            hints = [
                ("word", {"lemma": lemma, "sense": sense})
                for lemma, sense in (("apple", "fruit"), ("animal", "living-creature"))
                if re.search(r"(?<![A-Za-z])" + lemma + r"(?![A-Za-z])", point.name) and not grammar
            ]
            hints.extend(
                ("sentence", {"frame_code": code})
                for code in (
                    "can-ability-statement",
                    "can-permission-question",
                    "can-ability-question",
                )
            )
        candidates: list[ResolvedTarget] = []
        mixed = False
        for kind, identity in hints:
            source = fragments
            if kind in {"hanzi", "word"}:
                token = identity["character" if kind == "hanzi" else "lemma"]
                source = _object_evidence(
                    fragments, token, hanzi=kind == "hanzi", literal=point.name
                )
                if not source:
                    mixed = True
                    break
            target = IdentityTarget(
                kind=kind, structured_identity=identity, evidence=source, source_index=index
            )
            candidates.extend(resolve_targets(scope, (target,)).ready)
        if mixed:
            unresolved.append(UnresolvedTarget(source_index=index, reason="missing_evidence"))
            continue
        if len(private_rows) <= 400:
            for row in private_rows:
                if grammar and row.target_kind == "word":
                    continue
                if row.name != point.name or not any(str(row.name) in e.detail for e in fragments):
                    continue
                stored_identity = json.loads(str(row.structured_identity_json))
                if (
                    "goal" in stored_identity
                    or "boundary" in stored_identity
                    and "sense" in stored_identity
                ):
                    # Textbook suggestions require structural goal/boundary matching.
                    continue
                private = CanonicalDefinition(
                    scope_key=str(row.scope_key),
                    family_id=scope.family_id,
                    subject_name=scope.subject_name,
                    kind=row.target_kind,
                    code=str(row.concept_code),
                    name=str(row.name),
                    structured_identity=stored_identity,
                    source_kind="parent_private",
                    source_reference=str(row.source_reference),
                    revision=str(row.catalog_revision),
                )
                candidates.append(
                    ResolvedTarget(
                        source_index=index,
                        target_slot=canonical_identity_key(private),
                        identity_key=canonical_identity_key(private),
                        definition=private,
                        points=(),
                        evidence=fragments,
                    )
                )
        unique = {candidate.identity_key: candidate for candidate in candidates}
        if selected_identity is not None:
            if selected_identity in unique:
                unique = {selected_identity: unique[selected_identity]}
                selected_found = True
            else:
                unique = {}
        if not unique:
            unresolved.append(UnresolvedTarget(source_index=index, reason="unregistered_identity"))
        elif len(unique) > 1 and not all(
            t.definition.kind == "hanzi" and t.definition.scope_key == "public"
            for t in unique.values()
        ):
            unresolved.append(
                UnresolvedTarget(
                    source_index=index,
                    reason="ambiguous_identity",
                    candidate_ids=tuple(unique)[:20],
                )
            )
        else:
            values = list(unique.values())
            available = max(0, 400 - len(ready))
            ready.extend(values[:available])
            if len(values) > available:
                unresolved.append(UnresolvedTarget(source_index=index, reason="target_limit"))
    if selected_identity is not None and not selected_found:
        raise ConflictError("所选知识不属于本批有效候选")
    return ResolutionBatch(
        ready=tuple(ready[offset : offset + 20]),
        unresolved=tuple(unresolved),
        remaining_count=max(0, len(ready) - offset - 20),
    )


def verified_mapping_key(mapping: DefinitionMap, row: KnowledgeConceptDefinition) -> str | None:
    """Verify the original signature as well as the scoped, reviewed crosswalk."""
    if (
        not mapping.reviewed
        or mapping.concept_id != row.id
        or mapping.scope_key != row.scope_key
        or mapping.subject_name != row.subject_name
        or mapping.original_signature != row.definition_signature
        or not re.fullmatch("[0-9a-f]{64}", str(mapping.semantic_key))
    ):
        return None
    try:
        if mapping.signature_version == 2:
            key = education_identity_key(str(row.scope_key), str(mapping.semantic_key))
        elif mapping.signature_version == 1:
            original = CanonicalDefinition.model_validate(
                {
                    "scope_key": row.scope_key,
                    "family_id": row.family_id,
                    "subject_name": row.subject_name,
                    "kind": row.target_kind,
                    "code": row.concept_code,
                    "name": row.name,
                    "structured_identity": json.loads(str(row.structured_identity_json)),
                    "source_kind": row.source_kind,
                    "source_reference": row.source_reference,
                    "revision": row.catalog_revision,
                }
            )
            key = canonical_identity_key(original)
        else:
            return None
    except ValueError:
        return None
    return key if key.split(":", 1)[1] == row.definition_signature else None


def reviewed_identities(
    db: Session,
    scope: KnowledgeScope,
    semantic_keys: Sequence[str],
    *,
    lock: bool = False,
) -> dict[str, tuple[str, str, str, str]]:
    """A conflict or unverifiable binding cannot authorize a merge or a new definition."""
    if db.info.get("education_schema_ready") is False:
        return {}
    requested = set(semantic_keys)
    if not 1 <= len(semantic_keys) <= 100 or any(
        not re.fullmatch("[0-9a-f]{64}", key) for key in requested
    ):
        raise ValueError("invalid mapping request")
    validate_scope(db, scope)
    private = family_catalog_scope(scope.family_id)
    concept = KnowledgeConceptDefinition
    stmt = (
        select(DefinitionMap, concept)
        .join(concept, concept.id == DefinitionMap.concept_id)
        .where(
            DefinitionMap.scope_key.in_(("public", private)),
            DefinitionMap.subject_name == scope.subject_name,
            DefinitionMap.semantic_key.in_(requested),
        )
        .order_by(DefinitionMap.id)
        .limit(4 * len(requested) + 1)
        .execution_options(populate_existing=True)
    )
    rows = db.execute(stmt.with_for_update() if lock else stmt).all()
    if len(rows) > 4 * len(requested):
        return {}
    verified: dict[str, tuple[str, str, str, str]] = {}
    seen: set[str] = set()
    for mapping, row in rows:
        semantic = str(mapping.semantic_key)
        key = verified_mapping_key(mapping, row)
        expected_scope = "public" if row.family_id is None else private
        if (
            semantic in seen
            or semantic not in requested
            or key is None
            or not row.active
            or row.family_id not in (None, scope.family_id)
            or row.scope_key != expected_scope
            or row.subject_name != scope.subject_name
        ):
            verified.pop(semantic, None)
        else:
            verified[semantic] = (str(row.id), key, str(row.name), str(row.target_kind))
        seen.add(semantic)
    return verified
