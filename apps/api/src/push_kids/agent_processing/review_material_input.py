import json

from sqlalchemy.orm import Session

from push_kids.agent_processing.contracts import (
    AnalysisProposal,
    KnowledgeProposal,
    TodoCandidate,
    review_candidate_key,
)
from push_kids.knowledge.math_concepts import is_number_decomposition
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.knowledge.review_material_contracts import MAX_RULES, MAX_SUBMISSION_MATERIALS
from push_kids.knowledge.review_materials import (
    adopt_material,
    enabled,
    new_material,
    retitle_material,
    rules_for,
    submission_materials,
)
from push_kids.knowledge.review_models import ReviewMaterial
from push_kids.persistence.models import LearningSubmission
from push_kids.platform.errors import ConflictError

_SOURCE_CAPACITY = (
    "数的分合来源文字较多，暂不能完整保存为复习资料，请缩小本次范围或分开提交；原草稿仍保留"
)
_COMPLETE_SOURCE = ":full-v1"


def _complete_rules(evidence: list[str]) -> list[str] | None:
    """Pack verbatim evidence into the existing card budget without summarizing or slicing."""
    rules = list(dict.fromkeys(text.strip() for text in evidence if text.strip()))
    if any(len(text) > 300 for text in rules):
        return None
    while len(rules) > MAX_RULES:
        for index in range(len(rules) - 1):
            joined = rules[index] + "\n" + rules[index + 1]
            if len(joined) <= 300:
                rules[index : index + 2] = [joined]
                break
        else:
            return None
    return rules


def _material_evidence(point: KnowledgeProposal, subject: str) -> list[str] | None:
    evidence = [entry.detail for entry in point.direct_evidence]
    return (
        _complete_rules(evidence)
        if is_number_decomposition(subject, point.name, point.category)
        else evidence
    )


def prepare_review_materials(
    db: Session, submission: LearningSubmission, proposal: AnalysisProposal
) -> None:
    if not enabled(db):
        return
    family_id, child_id, submission_id = (
        str(submission.family_id),
        str(submission.child_id),
        str(submission.id),
    )
    for index, point in enumerate(proposal.knowledge_points):
        subject = point.subject_name or proposal.subject_name
        evidence = _material_evidence(point, subject)
        complete = evidence is not None and is_number_decomposition(
            subject, point.name, point.category
        )
        if evidence is None:
            # Keep analysis successful and editable; confirmation refuses an incomplete card.
            stored = json.loads(submission.proposal_json or proposal.model_dump_json())
            stored["uncertainties"] = [
                _SOURCE_CAPACITY,
                *[text for text in stored.get("uncertainties", []) if text != _SOURCE_CAPACITY],
            ][:20]
            submission.proposal_json = json.dumps(stored, ensure_ascii=False)
            evidence = []
        new_material(
            db,
            family_id=family_id,
            child_id=child_id,
            submission_id=submission_id,
            source_key=f"s:{submission.id}:k:{index:02}" + (_COMPLETE_SOURCE if complete else ""),
            knowledge_index=index,
            name=point.name,
            subject_name=point.subject_name or proposal.subject_name,
            evidence=evidence,
        )
    for index, match in enumerate(proposal.todo_matches):
        new_material(
            db,
            family_id=family_id,
            child_id=child_id,
            submission_id=submission_id,
            source_key=f"s:{submission.id}:r:{index:02}",
            review_id=match.review_id,
            review_key=review_candidate_key(match),
            name=match.knowledge_name,
            subject_name=match.subject_name or proposal.subject_name,
            evidence=[match.evidence] if match.evidence else [],
        )


def _identity(point: KnowledgeProposal, subject: str) -> tuple[str, str, tuple]:
    return (
        normalize_knowledge_name(point.name),
        normalize_knowledge_name(point.subject_name or subject),
        _evidence(point),
    )


def _evidence(point: KnowledgeProposal) -> tuple:
    return tuple((e.source, e.image_index, e.detail) for e in point.direct_evidence)


def combine_decomposition_materials(
    db: Session, submission: LearningSubmission, points: list[KnowledgeProposal]
) -> None:
    """Validate each old source before removing its single-card reference for deduplication."""
    combined = [
        point
        for point in points
        if is_number_decomposition(point.subject_name, point.name, point.category)
    ]
    if not enabled(db) or len(combined) < 2:
        return
    references = any(
        point.review_material_id is not None or point.review_material_edit_version is not None
        for point in combined
    )
    stored = json.loads(submission.proposal_json or "{}")
    if not stored.get("knowledge_points"):
        if references:
            raise ConflictError("复习资料与当前草稿不一致，请刷新后再确认")
        return
    original = AnalysisProposal.model_validate(stored)
    materials = submission_materials(db, str(submission.family_id), str(submission.id), lock=True)
    by_id = {material.id: material for material in materials}
    used: set[str] = set()
    for point in combined:
        if point.review_material_id is None:
            if point.review_material_edit_version is not None:
                raise ConflictError("复习资料与当前草稿不一致，请刷新后再确认")
            matches = [
                source
                for source in materials
                if source.knowledge_index is not None
                and 0 <= source.knowledge_index < len(original.knowledge_points)
                and _identity(
                    original.knowledge_points[source.knowledge_index], original.subject_name
                )
                == _identity(point, original.subject_name)
            ]
            if len(matches) > 1 or (matches and str(matches[0].id) in used):
                raise ConflictError(
                    "原草稿有重复来源，暂不能明确关联，请缩小本次范围或分开提交；原草稿仍保留"
                )
            if matches:
                used.add(str(matches[0].id))
            continue
        material = by_id.get(point.review_material_id)
        index = material.knowledge_index if material is not None else None
        if (
            material is None
            or str(material.id) in used
            or index is None
            or not 0 <= index < len(original.knowledge_points)
            or _evidence(original.knowledge_points[index]) != _evidence(point)
        ):
            raise ConflictError("复习资料与当前草稿不一致，请刷新后再确认")
        if (
            point.review_material_edit_version is not None
            and point.review_material_edit_version != material.edit_version
        ):
            raise ConflictError("复习资料已修改，请刷新草稿后再确认")
        used.add(str(material.id))
    for point in combined:
        point.review_material_id = None
        point.review_material_edit_version = None
    db.info.setdefault("decomposition_material_selection", {})[
        (str(submission.id), combined[0].subject_name)
    ] = used


def bind_review_materials(
    db: Session,
    submission: LearningSubmission,
    original: AnalysisProposal | None,
    confirmed: list[tuple[KnowledgeProposal, str]],
    observed: dict[tuple[str | None, str | None], tuple[TodoCandidate, str, str]],
) -> None:
    if not enabled(db):
        return
    previous = (
        {
            _identity(point, original.subject_name): index
            for index, point in enumerate(original.knowledge_points)
        }
        if original
        else {}
    )
    materials = submission_materials(db, str(submission.family_id), str(submission.id), lock=True)
    by_source = {material.source_key: material for material in materials}

    def source_card(key: str) -> ReviewMaterial | None:
        return by_source.get(key + _COMPLETE_SOURCE) or by_source.get(key)

    by_id = {material.id: material for material in materials}
    used: set[str] = set()
    created = 0

    def append_source(
        point: KnowledgeProposal, subject: str, knowledge_id: str, index: int, evidence: list[str]
    ) -> None:
        nonlocal created
        packed = _complete_rules(evidence)
        if packed is None or len(used) + created >= MAX_SUBMISSION_MATERIALS:
            raise ConflictError(_SOURCE_CAPACITY)
        new_material(
            db,
            family_id=str(submission.family_id),
            child_id=str(submission.child_id),
            submission_id=str(submission.id),
            source_key=f"s:{submission.id}:c:{index:02}",
            knowledge_index=index,
            knowledge_id=knowledge_id,
            name=point.name,
            subject_name=subject,
            evidence=packed,
        )
        created += 1

    def covered_sources(
        source: ReviewMaterial, prior: KnowledgeProposal
    ) -> set[tuple[str, int | None, str]]:
        # An explicit parent edit owns the old scope, including deletions. An untouched old
        # card must prove it saved each source; older preparation silently stopped at rule 12.
        represented = ["\n" + rule.text.strip() + "\n" for rule in rules_for(source)]
        if (
            int(source.edit_version or 1) > 1
            and len(prior.direct_evidence) > MAX_RULES
            and not str(source.source_key).endswith(_COMPLETE_SOURCE)
            and any(
                not any("\n" + evidence.detail.strip() + "\n" in text for text in represented)
                for evidence in prior.direct_evidence
            )
        ):
            raise ConflictError(_SOURCE_CAPACITY)
        covered = {
            evidence
            for evidence in _evidence(prior)
            if int(source.edit_version or 1) > 1
            or any("\n" + evidence[2].strip() + "\n" in text for text in represented)
        }
        if int(source.edit_version or 1) > 1 and not prior.direct_evidence:
            covered.add(("parent_text", None, prior.name))
        return covered

    for index, (point, knowledge_id) in enumerate(confirmed):
        subject = point.subject_name or (original.subject_name if original else "")
        draft_index = previous.get(_identity(point, subject))
        material = (
            source_card(f"s:{submission.id}:k:{draft_index:02}")
            if (draft_index is not None)
            else None
        )
        if point.review_material_id:
            material = by_id.get(point.review_material_id)
            draft_index = material.knowledge_index if material is not None else None
            if (
                material is None
                or material.id in used
                or original is None
                or draft_index is None
                or not 0 <= draft_index < len(original.knowledge_points)
                or _evidence(original.knowledge_points[draft_index]) != _evidence(point)
            ):
                raise ConflictError("复习资料与当前草稿不一致，请刷新后再确认")
        if point.review_material_edit_version is not None and (
            material is None or point.review_material_edit_version != material.edit_version
        ):
            raise ConflictError("复习资料已修改，请刷新草稿后再确认")
        if (
            material is None
            and original
            and is_number_decomposition(subject, point.name, point.category)
        ):
            # Old drafts may contain one item per number. Preserve each prepared material
            # when confirmation combines them, including its parent-edited rules/questions.
            sources = [
                (source_card(f"s:{submission.id}:k:{i:02}"), prior)
                for i, prior in enumerate(original.knowledge_points)
                if is_number_decomposition(
                    prior.subject_name or original.subject_name, prior.name, prior.category
                )
                and (prior.subject_name or original.subject_name) == subject
                and set(_evidence(prior)) <= set(_evidence(point))
            ]
            selected = db.info.get("decomposition_material_selection", {}).get(
                (str(submission.id), subject)
            )
            matching_sources = [
                (source, prior)
                for source, prior in sources
                if source is not None
                and str(source.id) not in used
                and (selected is None or str(source.id) in selected)
            ]
            if matching_sources:
                covered = set()
                for source, prior in matching_sources:
                    used.add(str(source.id))
                    adopt_material(db, source, knowledge_id)
                    source.knowledge_index = index
                    covered.update(covered_sources(source, prior))
                remaining = [
                    e.detail
                    for e in point.direct_evidence
                    if (e.source, e.image_index, e.detail) not in covered
                ]
                if remaining:
                    append_source(point, subject, knowledge_id, index, remaining)
                continue
        if material is None:
            evidence = _material_evidence(point, subject)
            if evidence is None:
                raise ConflictError(_SOURCE_CAPACITY)
            if (
                not original
                and len(confirmed) == 1
                and submission.input_text
                and not is_number_decomposition(subject, point.name, point.category)
            ):
                evidence = [str(submission.input_text)]
            new_material(
                db,
                family_id=str(submission.family_id),
                child_id=str(submission.child_id),
                submission_id=str(submission.id),
                source_key=f"s:{submission.id}:c:{index:02}",
                knowledge_index=index,
                knowledge_id=knowledge_id,
                name=point.name,
                subject_name=subject,
                evidence=evidence,
            )
            created += 1
        else:
            used.add(str(material.id))
            retitle_material(db, material, point.name, subject)
            adopt_material(db, material, knowledge_id)
            material.knowledge_index = index
            if original and is_number_decomposition(subject, point.name, point.category):
                assert draft_index is not None
                covered = covered_sources(material, original.knowledge_points[draft_index])
                remaining = [
                    e.detail
                    for e in point.direct_evidence
                    if (e.source, e.image_index, e.detail) not in covered
                ]
                if remaining:
                    append_source(point, subject, knowledge_id, index, remaining)
    if original:
        for index, match in enumerate(original.todo_matches):
            result = observed.get((match.review_id, match.knowledge_id))
            material = by_source.get(f"s:{submission.id}:r:{index:02}")
            if material is not None and result:
                expected = result[0].review_material_edit_version
                if expected is not None and expected != material.edit_version:
                    raise ConflictError("复习资料已修改，请刷新草稿后再确认")
                used.add(str(material.id))
                material.review_id = result[1]
                adopt_material(db, material, result[2])
    if len(used) + created > MAX_SUBMISSION_MATERIALS:
        raise ConflictError(_SOURCE_CAPACITY)
    for material in materials:
        if material.id not in used:
            db.delete(material)
