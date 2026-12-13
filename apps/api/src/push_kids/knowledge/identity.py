"""Deterministic canonical identities derived from registered, direct evidence."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata

from push_kids.knowledge.catalog_contracts import (
    CanonicalDefinition,
    EvidenceFragment,
    IdentityTarget,
    KnowledgeScope,
    PointDefinition,
    ResolutionBatch,
    ResolvedTarget,
    UnresolvedTarget,
)
from push_kids.knowledge.math_identity import resolve_math_method

CATALOG_REVISION = "CANONICAL-CATALOG-20261212-01"
_GRAMMAR = re.compile(
    r"语法|词法|复数|词形变化|(?<![A-Za-z])(?:grammar|plurals?|inflections?)(?![A-Za-z])", re.I
)
_NUMBER_PARTS = re.compile(
    r"(?<![0-9])(?:10|[1-9]|十|[一二三四五六七八九])(?:以内)?(?:数)?(?:的)?(?:分与合|分合|分解(?:与组成|和组成|组成)?)(?![0-9])"
)
_MATH_EXCLUSIONS = ("数位", "位值", "质因数", "因式分解", "因数分解")
_WORDS = {"apple": ("fruit", "苹果"), "animal": ("living-creature", "动物")}
_FRAMES = {
    "can-ability-statement": (
        r"(?<![A-Za-z])I can [A-Za-z]+(?![A-Za-z])",
        "I can + 动作",
        "表达自己的能力",
    ),
    "can-permission-question": (
        r"(?<![A-Za-z])Can I [A-Za-z]+(?![A-Za-z])",
        "Can I + 动作",
        "询问自己是否可以做某事",
    ),
    "can-ability-question": (
        r"(?<![A-Za-z])Can you [A-Za-z]+(?![A-Za-z])",
        "Can you + 动作",
        "询问对方的能力",
    ),
}


_TWO_PART_OBSERVATION = re.compile(
    r"(?:数的分与合[：:])?(?:把|将)?(?:10|[1-9])(?:[、和与](?:10|[1-9])){0,9}"
    r"(?:分别)?(?:拆|分)成两部分(?:并|再|然后)(?:合回|重新组成)原数"
)


def describes_two_part_method(text: str) -> bool:
    """Accept complete observations with a bounded number, arity and inverse action."""
    return _TWO_PART_OBSERVATION.fullmatch(text.strip()) is not None


def is_grammar_task(name: str, category: str, evidence: str, goal: str = "") -> bool:
    """Never let a vocabulary label turn an inflection task into a word sense."""
    return any(_GRAMMAR.search(value) for value in (name, category, evidence, goal))


def definition_signature(definition: CanonicalDefinition) -> str:
    """The revision and display label never participate in identity."""
    material = [
        definition.scope_key,
        definition.subject_name,
        definition.kind,
        definition.structured_identity,
    ]
    return hashlib.sha256(
        json.dumps(material, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


def canonical_identity_key(definition: CanonicalDefinition) -> str:
    return "cn:" + definition_signature(definition)


def is_canonical_identity(key: str) -> bool:
    """Shape check for read projections only. A key alone never authorizes a write."""
    return re.fullmatch(r"cn2?:[0-9a-f]{64}", key) is not None


def education_signature(scope_key: str, semantic_key: str) -> str:
    if not re.fullmatch(r"public|family:[0-9a-f]{64}", scope_key):
        raise ValueError("invalid definition scope")
    if not re.fullmatch(r"[0-9a-f]{64}", semantic_key):
        raise ValueError("invalid semantic key")
    material = json.dumps(["edu-def-2", scope_key, semantic_key], separators=(",", ":"))
    return hashlib.sha256(material.encode()).hexdigest()


def education_identity_key(scope_key: str, semantic_key: str) -> str:
    return "cn2:" + education_signature(scope_key, semantic_key)


def family_catalog_scope(family_id: str) -> str:
    return "family:" + hashlib.sha256(family_id.encode()).hexdigest()


def _point(code: str, name: str, rule: str) -> PointDefinition:
    return PointDefinition(code=code, name=name, rule=rule)


def _definition(
    scope: KnowledgeScope, target: IdentityTarget
) -> tuple[CanonicalDefinition, tuple[PointDefinition, ...]] | None:
    evidence = "\n".join(e.detail for e in target.evidence)
    identity = target.structured_identity
    kind = target.kind
    points: list[PointDefinition] = []
    if kind == "hanzi" and scope.subject_name == "语文":
        char = unicodedata.normalize("NFC", identity.get("character", ""))
        if len(char) != 1 or not ("\u3400" <= char <= "\u9fff") or char not in evidence:
            return None
        identity = {"character": char}
        code, name = "hanzi-" + format(ord(char), "x"), char
        if any(w in evidence for w in ("认读", "识读", "识字", "认字", "认识")):
            points.append(_point("recognize", "认读", "认读这个汉字"))
        if any(w in evidence for w in ("书写", "写字", "描红", "笔顺", "练写")):
            points.append(_point("write", "书写", "按直接材料中的要求书写这个汉字"))
        if "听写" in evidence:
            points.append(_point("dictate", "听写", "听写这个汉字"))
    elif kind == "word" and scope.subject_name == "英语":
        lemma, sense = identity.get("lemma", ""), identity.get("sense", "")
        entry = _WORDS.get(lemma)
        if (
            entry is None
            or sense != entry[0]
            or not re.search(r"(?<![A-Za-z])" + re.escape(lemma) + r"(?![A-Za-z])", evidence)
        ):
            return None
        identity = {"lemma": lemma, "sense": sense}
        code, name = "word-" + lemma + "-" + sense, lemma
        if any(w in evidence for w in ("词义", "意思", entry[1])):
            points.append(_point("meaning", "词义", entry[1]))
        if any(w in evidence for w in ("拼写", "听写")):
            points.append(_point("spell", "拼写", "拼写这个词条"))
        if any(w in evidence for w in ("发音", "朗读", "读音")):
            points.append(_point("pronounce", "发音", "按这个词条发音"))
    elif kind == "sentence" and scope.subject_name == "英语":
        code = identity.get("frame_code", "")
        frame = _FRAMES.get(code)
        if frame is None or re.search(frame[0], evidence) is None:
            return None
        identity = {"frame_code": code, "slot_type": "verb-phrase"}
        name = frame[1]
        points.append(_point("use-frame", "句式运用", frame[2]))
    elif kind == "math" and scope.subject_name == "数学":
        code = identity.get("method_code", "")
        if code in {"integer-comparison", "decimal-place", "directional-ordinal"}:
            registered = resolve_math_method(code, evidence)
            if (
                registered is None
                or identity != registered[0].structured_identity
                or any(resolve_math_method(code, part.detail) is None for part in target.evidence)
            ):
                return None
            return registered[0], (registered[1],)
        if code == "number-parts":
            if any(w in evidence for w in _MATH_EXCLUSIONS) or not _NUMBER_PARTS.search(evidence):
                return None
            identity = {"method_code": code, "number_domain": "integer-1-10"}
            name = "数的分与合"
            points.append(
                _point(
                    "split", "把一个数分成两部分", "将1至10的整数分成两部分，实际数字以本次来源为准"
                )
            )
            if any(w in evidence for w in ("分与合", "分合", "组成")):
                points.append(
                    _point(
                        "combine",
                        "由两部分合成一个数",
                        "由两部分合成1至10的整数，实际数字以本次来源为准",
                    )
                )
        elif code in {"meeting", "catch-up"}:
            marker = "相遇" if code == "meeting" else "追及"
            if marker not in evidence or ("追及" if code == "meeting" else "相遇") in evidence:
                return None
            identity = {"method_code": code}
            name = marker + "问题"
            points.append(
                _point(code, marker + "数量关系", "使用材料明确考查的" + marker + "数量关系")
            )
        else:
            return None
    else:
        return None
    definition = CanonicalDefinition(
        scope_key="public",
        subject_name=scope.subject_name,
        kind=kind,
        code=code,
        name=name,
        structured_identity=identity,
        source_kind="controlled_rule",
        source_reference="CANONICAL-KNOWLEDGE-SPEC-01 §4 approved object and method rules",
        revision=CATALOG_REVISION,
    )
    return definition, tuple(points)


def resolve_targets(scope: KnowledgeScope, targets: tuple[IdentityTarget, ...]) -> ResolutionBatch:
    if len(targets) > 400:
        raise ValueError("一次最多核对400个候选对象")
    ready: list[ResolvedTarget] = []
    unresolved: list[UnresolvedTarget] = []
    remaining = 0
    for target in targets:
        if len(ready) >= 20:
            remaining += 1
            continue
        result = _definition(scope, target)
        if result is None:
            if len(unresolved) < 20:
                unresolved.append(
                    UnresolvedTarget(
                        source_index=target.source_index, reason="unregistered_identity"
                    )
                )
            else:
                remaining += 1
            continue
        definition, points = result
        key = canonical_identity_key(definition)
        ready.append(
            ResolvedTarget(
                source_index=target.source_index,
                target_slot=key,
                identity_key=key,
                definition=definition,
                points=points,
                evidence=target.evidence,
            )
        )
    return ResolutionBatch(
        ready=tuple(ready), unresolved=tuple(unresolved), remaining_count=remaining
    )


def registered_point_order(scope: KnowledgeScope, target: ResolvedTarget) -> ResolvedTarget:
    """Restore catalogue order without adding or dropping a single observation."""
    if target.definition.scope_key != "public" or len(target.points) < 2:
        return target
    verified = _definition(
        scope,
        IdentityTarget(
            kind=target.definition.kind,
            structured_identity=target.definition.structured_identity,
            source_index=target.source_index,
            evidence=target.evidence,
        ),
    )
    if (
        verified
        and len(verified[1]) == len(target.points)
        and set(verified[1]) == set(target.points)
    ):
        return target.model_copy(update={"points": verified[1]})
    # The normal commit verifier rejects unsupported or changed content.
    return target


def confirmed_scope(target: ResolvedTarget, index: int) -> ResolvedTarget:
    """Express a parent's confirmed scope independently of the original question and media.

    Retain the literal number or sentence pattern required to verify the same scope.
    The normal commit still checks the identity and the exact set of points again.
    """
    definition = target.definition
    terms = [definition.name]
    original = "\n".join(f.detail for f in target.evidence)
    if definition.kind == "math" and definition.code == "number-parts":
        # The general label itself implies "combine", even for a split-only task.
        terms = list(dict.fromkeys(m.group() for m in _NUMBER_PARTS.finditer(original)))
        if any(p.code == "combine" for p in target.points):
            terms.append(definition.name)
    elif definition.kind == "sentence" and definition.code in _FRAMES:
        match = re.search(_FRAMES[definition.code][0], original)
        if match:
            terms = [match.group()]
    detail = " · ".join([*terms, *(p.name for p in target.points)])
    if not detail or len(detail) > 200:
        raise ValueError("请分次确认学习内容")
    fragment = EvidenceFragment(
        key="text:" + hashlib.sha256(detail.encode()).hexdigest(),
        source="parent_text",
        detail=detail,
    )
    return target.model_copy(update={"source_index": index, "evidence": (fragment,)})
