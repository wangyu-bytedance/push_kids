"""Ownership checks shared by extraction, publication and parent corrections."""

from collections.abc import Mapping, Sequence
from typing import TypeAlias

from pydantic import TypeAdapter

from push_kids.material_analysis.contracts import (
    FieldValue,
    ImageRef,
    ParentRef,
    QuestionDetail,
    SourceRef,
    SourceSnapshot,
    TextRef,
)

QuestionEvidence: TypeAlias = tuple[QuestionDetail, list[SourceRef], list[FieldValue]]
source_adapter: TypeAdapter[SourceRef] = TypeAdapter(SourceRef)
SHARED_ROLES = frozenset({"stem", "diagram"})
_FIELD_SOURCE = {
    "student_answer": "answer",
    "teacher_annotation": "annotation",
    "working": "working",
    "correction": "correction",
    "reference_answer": "reference",
    "diagram": "diagram",
}


def validate_source(
    ref: SourceRef,
    question: QuestionDetail,
    pages: Mapping[str, SourceSnapshot],
    text: str | None,
    *,
    parent_edits: bool = False,
) -> None:
    if ref.question_id != question.question_id:
        raise ValueError("invalid_evidence")
    if isinstance(ref, TextRef):
        if text is None or ref.end > len(text) or text[ref.start : ref.end] != ref.quote:
            raise ValueError("invalid_evidence")
    elif isinstance(ref, ImageRef):
        snapshot = pages.get(ref.media_id)
        if (
            snapshot is None
            or snapshot.batch_id != question.batch_id
            or snapshot.revision != question.revision
            or snapshot.page.media_id != ref.media_id
            or snapshot.page.page_ordinal != ref.page_ordinal
            or snapshot.page.transform_version != ref.transform_version
            or (
                ref.quote is None
                and ref.role not in _FIELD_SOURCE.values()
                and question.transcription_status
                not in ("unreadable", "partial", "missing_material")
            )
        ):
            raise ValueError("invalid_evidence")
    elif not parent_edits or not isinstance(ref, ParentRef):
        raise ValueError("invalid_evidence")


def validate_fields(
    fields: Sequence[FieldValue], sources: Mapping[str, SourceRef], *, parent_edits: bool = False
) -> None:
    if len({f.role for f in fields}) != len(fields):
        raise ValueError("invalid_evidence")
    for field in fields:
        if not sources.keys() >= set(field.source_ids):
            raise ValueError("invalid_evidence")
        if parent_edits and field.author == "parent" and field.role != "ai_reference":
            if any(sources[s].role != "parent_edit" for s in field.source_ids):
                raise ValueError("invalid_evidence")
            continue
        if field.author not in ("material", "unknown") or field.role not in _FIELD_SOURCE:
            raise ValueError("invalid_evidence")
        refs = [sources[k] for k in field.source_ids]
        if any(r.role != _FIELD_SOURCE[field.role] for r in refs):
            raise ValueError("invalid_evidence")
        if field.value.status == "present":
            if field.author != "material" or not refs:
                raise ValueError("invalid_evidence")
            if field.role != "diagram" and "".join(r.quote or "" for r in refs) != field.value.text:
                raise ValueError("invalid_evidence")
        if field.value.status == "not_present":
            observed = {sid for sid, r in sources.items() if r.role == _FIELD_SOURCE[field.role]}
            if (
                field.author != "material"
                or observed != set(field.source_ids)
                or any(not isinstance(r, ImageRef) or r.quote is not None for r in refs)
            ):
                raise ValueError("invalid_evidence")


def validate_evidence(
    node: QuestionEvidence,
    pages: Mapping[str, SourceSnapshot],
    text: str | None,
    *,
    parent_edits: bool = False,
) -> None:
    question, refs, fields = node
    sources = {r.source_id: r for r in refs}
    if (
        len(sources) != len(refs)
        or len(refs) != question.source_count
        or set(question.field_roles) != {field.role for field in fields}
        or (question.transcription_status == "readable" and not refs)
        or (question.subject_resolution == "parent" and not parent_edits)
        or (
            question.subject_id is not None
            and not any(r.role in {"stem", "diagram", "instruction", "parent_edit"} for r in refs)
            and not question.shared_source_ids
        )
    ):
        raise ValueError("invalid_evidence")
    for ref in refs:
        validate_source(ref, question, pages, text, parent_edits=parent_edits)
    validate_fields(fields, sources, parent_edits=parent_edits)


def parent_sources(parent: QuestionEvidence | None) -> list[str]:
    if parent is None:
        return []
    return [r.source_id for r in parent[1] if r.role in SHARED_ROLES]
