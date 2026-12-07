"""Bind server-owned curriculum notes to the learning actually confirmed this time."""

import json
from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import ValidationError

from push_kids.agent_processing.contracts import (
    AnalysisProposal,
    KnowledgeProposal,
    TodoCandidate,
    infer_display_kind,
)
from push_kids.agent_processing.curriculum_contracts import (
    CURRICULUM_KEY,
    CURRICULUM_MAX_BYTES,
    CURRICULUM_MAX_NOTES,
    CurriculumNote,
    curriculum_note_bytes,
)
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.learning.schemas import CurriculumEdit, CurriculumRemoval


def stored_curriculum(payload: Mapping[str, Any]) -> list[CurriculumNote]:
    raw = payload.get(CURRICULUM_KEY, ())
    if not isinstance(raw, list) or len(raw) > CURRICULUM_MAX_NOTES:
        return []
    try:
        notes = [CurriculumNote.model_validate(item) for item in raw]
    except ValidationError:
        return []
    if (
        len({note.id for note in notes}) != len(notes)
        or curriculum_note_bytes(notes) > CURRICULUM_MAX_BYTES
    ):
        return []
    return notes


def confirmed_curriculum(payload: str | None) -> list[CurriculumNote]:
    if not payload:
        return []
    try:
        proposal = json.loads(payload)
    except (ValueError, RecursionError):
        return []
    return stored_curriculum(proposal) if isinstance(proposal, dict) else []


def apply_curriculum_changes(
    notes: list[CurriculumNote], changes: Sequence[CurriculumEdit | CurriculumRemoval]
) -> list[CurriculumNote]:
    by_id = {note.id: note for note in notes}
    if len({change.id for change in changes}) != len(changes):
        raise ValueError("重复提交了同一条知识点说明")
    for change in changes:
        original = by_id.get(change.id)
        if original is None or original.status == "unverified":
            raise ValueError("知识点说明与当前草稿不一致，请刷新后重试")
        if isinstance(change, CurriculumRemoval) or not (
            change.summary or change.extension or change.prompt
        ):
            del by_id[change.id]
            continue
        by_id[change.id] = original.model_copy(
            update={
                "summary": change.summary,
                "extension": change.extension,
                "prompt": change.prompt,
                "edited": True,
            }
        )
    return list(by_id.values())


def _point_key(
    point: KnowledgeProposal, subject: str
) -> tuple[str, str, str, str | None, str | None]:
    return (
        subject,
        normalize_knowledge_name(point.name),
        point.category.strip(),
        point.display_kind or infer_display_kind(point.name, point.category),
        point.existing_knowledge_id,
    )


def bind_confirmed_curriculum(
    notes: list[CurriculumNote],
    original: AnalysisProposal,
    occurrences: list[tuple[KnowledgeProposal, str, str]],
    reviews: Mapping[tuple[str | None, str | None], tuple[TodoCandidate, str, str]],
) -> list[CurriculumNote]:
    """Retain only snapshot associations made by the confirmation transaction."""
    points = {
        _point_key(point, point.subject_name or original.subject_name): (
            record_id,
            knowledge_id,
            point,
        )
        for point, record_id, knowledge_id in occurrences
    }
    saved = []
    for note in notes:
        if note.status == "unverified":
            continue
        if note.knowledge_index is not None:
            if note.knowledge_index >= len(original.knowledge_points):
                continue
            point = original.knowledge_points[note.knowledge_index]
            occurrence = points.get(_point_key(point, point.subject_name or original.subject_name))
            if occurrence is None:
                continue
            record_id, knowledge_id, confirmed_point = occurrence
            saved.append(
                note.model_copy(
                    update={
                        "knowledge_index": None,
                        "record_id": record_id,
                        "knowledge_id": knowledge_id,
                        "name": confirmed_point.name,
                    }
                )
            )
        elif reviewed := reviews.get((note.review_id, note.knowledge_id)):
            match, review_id, knowledge_id = reviewed
            saved.append(
                note.model_copy(
                    update={
                        "review_id": review_id,
                        "knowledge_id": knowledge_id,
                        "name": match.knowledge_name,
                    }
                )
            )
    if curriculum_note_bytes(saved) > CURRICULUM_MAX_BYTES:
        raise ValueError("知识点说明超过本次记录容量，请精简说明后重试")
    return saved
