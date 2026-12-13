"""Immutable material, question and stage exchange shapes. EDU-CONTRACTS-02."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from typing import Annotated, Literal, Never, Self, TypeAlias, TypeVar

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class EducationValue(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, allow_inf_nan=False, hide_input_in_errors=True
    )

    @field_validator("*")
    @classmethod
    def safe_text(cls, value: object) -> object:
        for item in value if isinstance(value, list) else (value,):
            if isinstance(item, str) and re.search(r"[\x00-\x09\x0b-\x1f\x7f-\x9f]", item):
                raise ValueError("control characters are not permitted")
        return value


_Request = TypeVar("_Request", bound=BaseModel)
MAX_BODY_BYTES = 65536


def _distinct_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("invalid_input")
    return data


def _nonfinite(_: str) -> Never:
    raise ValueError("invalid_input")


def decode_request(model: type[_Request], raw: bytes) -> _Request:
    """Validate the original JSON bytes, before any framework coercion."""
    if len(raw) > MAX_BODY_BYTES:
        raise ValueError("needs_split")
    try:
        payload = json.loads(
            raw.decode("utf-8"), object_pairs_hook=_distinct_fields, parse_constant=_nonfinite
        )
    except (ValueError, RecursionError):
        raise ValueError("invalid_input") from None
    return model.model_validate(payload, strict=True)


def encode_success(data: BaseModel) -> bytes:
    """Serialize the complete success envelope, including cursors and escapes."""
    encoded = json.dumps(
        {"schema_version": "edu.2", "data": data.model_dump(mode="json")},
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    ).encode()
    if len(encoded) > MAX_BODY_BYTES:
        raise ValueError("needs_split")
    return encoded


def strict_number(value: object) -> int:
    if type(value) is not int:
        raise ValueError("integer required")
    return value


def strict_true(value: object) -> bool:
    if value is not True:
        raise ValueError("explicit confirmation required")
    return True


_Item = TypeVar("_Item")


def unique_items(items: list[_Item]) -> list[_Item]:
    seen: set[object] = set()
    for item in items:
        key = item.model_dump_json() if isinstance(item, BaseModel) else item
        if key in seen:
            raise ValueError("duplicate item")
        seen.add(key)
    return items


def ordered_box(value: list[int]) -> list[int]:
    if value[0] >= value[2] or value[1] >= value[3]:
        raise ValueError("empty or reversed image region")
    return value


def parse_instant(value: object) -> datetime:
    if isinstance(value, datetime):
        result = value
    elif (
        isinstance(value, str)
        and len(value) <= 35
        and re.fullmatch(
            r"\d{4}-\d\d-\d\d[Tt]\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", value
        )
    ):
        try:
            result = datetime.fromisoformat(value)
        except ValueError:
            raise ValueError("invalid_input") from None
    else:
        raise ValueError("RFC 3339 instant required")
    if result.utcoffset() is None:
        raise ValueError("timezone required")
    try:
        result.astimezone(UTC)
    except (OverflowError, ValueError):
        raise ValueError("invalid_input") from None
    return result


Id: TypeAlias = Annotated[str, Field(max_length=36, min_length=1, pattern="^[A-Za-z0-9._:-]+$")]

Operation: TypeAlias = Annotated[
    str, Field(max_length=100, min_length=8, pattern="^[A-Za-z0-9._:-]+$")
]

Instant: TypeAlias = Annotated[datetime, BeforeValidator(parse_instant)]

Digest: TypeAlias = Annotated[str, Field(pattern="^[a-f0-9]{64}$")]

Cursor: TypeAlias = Annotated[str, Field(max_length=1500, min_length=1, pattern="\\S")]

Issue: TypeAlias = Literal[
    "missing_material",
    "unreadable",
    "no_learning_target",
    "needs_split",
    "subject_ambiguous",
    "lookup_unavailable",
    "lookup_budget_exhausted",
    "no_reference_match",
    "invalid_evidence",
    "ambiguous",
    "unsupported_scope",
    "provider_timeout",
    "invalid_result",
    "budget_exhausted",
    "stale_revision",
    "selection_conflict",
    "consent_required",
    "duplicate_event",
    "capability_unavailable",
    "wrong_edition",
    "scope_conflict",
    "incomplete_pages",
    "source_changed",
    "chapter_missing",
    "conflicting_marks",
    "answer_uncertain",
    "process_conflict",
    "legacy_unknown",
    "unmatched",
    "not_checked",
    "incorrect",
    "verified_correct",
    "parent_decision",
    "missing_subject",
    "unanswered",
    "uncertain",
    "multiple_answers",
    "unreadable_content",
    "teacher_conflict",
    "unmarked",
    "service_failure",
    "needs_selection",
]

Box: TypeAlias = Annotated[
    list[Annotated[int, Field(ge=0, le=1000)]],
    Field(max_length=4, min_length=4),
    AfterValidator(ordered_box),
]


class Capabilities(EducationValue):
    learning: bool
    mistake: bool
    progress: bool
    assisted: bool
    auto_save: bool
    writable: bool
    content_versions: Annotated[
        list[Annotated[str, Field(max_length=32, min_length=1, pattern="\\S")]],
        Field(max_length=6),
        AfterValidator(unique_items),
    ]


class Capabilities03(Capabilities):
    contract_revision: Literal["EDU-CONTRACTS-03"]


class ErrorBody(EducationValue):
    code: Literal[
        "unauthenticated",
        "forbidden",
        "not_found",
        "stale_revision",
        "selection_conflict",
        "idempotency_conflict",
        "client_upgrade_required",
        "capability_unavailable",
        "consent_required",
        "in_use",
        "gone",
        "needs_split",
        "invalid_input",
        "invalid_cursor",
        "invalid_evidence",
        "rate_limited",
        "lookup_unavailable",
        "dependency_failed",
        "internal_error",
        "job_busy",
    ]
    message: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    retryable: bool
    request_id: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]


class Error(EducationValue):
    error: ErrorBody


class PageImage(EducationValue):
    media_id: Id
    page_ordinal: Annotated[int, Field(ge=1, le=9)]
    width: Annotated[int, Field(ge=1, le=16000000)]
    height: Annotated[int, Field(ge=1, le=16000000)]
    transform_version: Annotated[int, Field(ge=1, le=2147483647)]
    page_revision: Annotated[int, Field(ge=1, le=2147483647)]

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.width * self.height > 16_000_000:
            raise ValueError("image exceeds decoded pixel limit")
        return self


class Continuation(EducationValue):
    last_reading_order: Annotated[int, Field(ge=0, le=100)]
    page_ordinal: Annotated[int, Field(ge=1, le=9)] | None
    after_source_id: Id | None
    reason: Literal["needs_split", "budget_exhausted", "lookup_budget_exhausted"]
    action: Literal["retry_pending", "split_material", "narrow_scope"]
    remaining_unknown: bool


class Batch(EducationValue):
    batch_id: Id
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    intake_kind: Literal["learning", "mistake"]
    occurred_at: Instant
    created_at: Instant
    phase: Literal[
        "uploading",
        "queued",
        "processing",
        "ready",
        "partial",
        "failed",
        "cancelled",
        "stale",
        "committed",
    ]
    pages: Annotated[list[PageImage], Field(max_length=9)]
    has_text: bool
    question_count: Annotated[int, Field(ge=0, le=100)]
    target_count: Annotated[int, Field(ge=0, le=400)]
    remaining: Annotated[int, Field(ge=0, le=400)]
    issue: Issue | None
    continuation: Continuation | None
    proposal_revision: Annotated[int, Field(ge=0, le=2147483647)]
    decision_revision: Annotated[int, Field(ge=0, le=2147483647)]
    processed_units: Annotated[int, Field(ge=0, le=100)]
    shared_parent_count: Annotated[int, Field(ge=0, le=100)]

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if len({page.media_id for page in self.pages}) != len(self.pages):
            raise ValueError("duplicate media reference")
        if any(page.page_ordinal != i for i, page in enumerate(self.pages, 1)):
            raise ValueError("noncontiguous submitted page ordinals")
        if self.shared_parent_count + self.processed_units > self.question_count:
            raise ValueError("unit counts exceed available question nodes")
        if self.issue == "needs_split" and self.continuation is None:
            raise ValueError("split requires an explicit boundary")
        if self.phase == "committed" and (self.remaining or self.continuation):
            raise ValueError("unfinished work cannot be committed")
        return self


class Version(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]


class BatchSnapshot(Batch):
    """Negotiated readBatch response. Mutation responses still use Batch."""

    cancel_revision: Annotated[int, Field(ge=0, le=2147483647)]


class CancelPending(Version):
    expected_proposal_revision: Annotated[int, Field(ge=0, le=2147483647)]
    expected_decision_revision: Annotated[int, Field(ge=0, le=2147483647)]
    expected_cancel_revision: Annotated[int, Field(ge=0, le=2147483647)]

    def matches(self, snapshot: BatchSnapshot) -> bool:
        """Compare the original client view with the currently locked snapshot."""
        return (
            self.expected_revision == snapshot.revision
            and self.expected_proposal_revision == snapshot.proposal_revision
            and self.expected_decision_revision == snapshot.decision_revision
            and self.expected_cancel_revision == snapshot.cancel_revision
        )


class Retry(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    question_ids: Annotated[list[Id], Field(max_length=20), AfterValidator(unique_items)]


class ImageRef(EducationValue):
    source_id: Id
    question_id: Id
    role: Literal[
        "stem",
        "diagram",
        "answer",
        "working",
        "annotation",
        "correction",
        "reference",
        "instruction",
    ]
    quote: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")] | None
    media_id: Id
    page_ordinal: Annotated[int, Field(ge=1, le=9)]
    coordinate_space: Literal["uploaded_1000"]
    region: Box
    transform_version: Annotated[int, Field(ge=1, le=2147483647)]


class TextRef(EducationValue):
    source_id: Id
    question_id: Id
    role: Literal[
        "stem",
        "diagram",
        "answer",
        "working",
        "annotation",
        "correction",
        "reference",
        "instruction",
    ]
    quote: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    media_id: Literal[None]
    text_key: Literal["text-1"]
    page_ordinal: Literal[None]
    coordinate_space: Literal["text"]
    region: Annotated[list[Id], Field(max_length=0)]
    transform_version: Literal[None]
    start: Annotated[int, Field(ge=0, le=3999)]
    end: Annotated[int, Field(ge=1, le=4000)]

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.end - self.start != len(self.quote):
            raise ValueError("invalid text interval")
        return self


class ParentRef(EducationValue):
    source_id: Id
    question_id: Id
    role: Literal["parent_edit"]
    coordinate_space: Literal["parent_text"]
    quote: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    region: Annotated[list[Id], Field(max_length=0)]
    media_id: Literal[None]
    page_ordinal: Literal[None]
    transform_version: Literal[None]


SourceRef: TypeAlias = ImageRef | TextRef | ParentRef


class SourceRefPage(EducationValue):
    snapshot: Digest
    items: Annotated[list[SourceRef], Field(max_length=50)]
    next_cursor: Cursor | None


class Question(EducationValue):
    question_id: Id
    parent_question_id: Id | None
    display_locator: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    reading_order: Annotated[int, Field(ge=1, le=100)]
    subject_id: Id | None
    subject_resolution: Literal["resolved", "ambiguous", "unconfigured", "missing", "parent"]
    transcription_status: Literal[
        "readable", "partial", "missing_material", "unreadable", "no_learning_target"
    ]
    summary: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")] | None
    source_count: Annotated[int, Field(ge=0, le=20)]
    issue: Issue | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.parent_question_id == self.question_id:
            raise ValueError("question cannot be its own parent")
        if (self.subject_resolution in ("resolved", "parent")) != (self.subject_id is not None):
            raise ValueError("inconsistent subject binding")
        return self


class QuestionPage(EducationValue):
    snapshot: Digest
    items: Annotated[list[Question], Field(max_length=50)]
    next_cursor: Cursor | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if len({q.question_id for q in self.items}) != len(self.items):
            raise ValueError("duplicate question key")
        if len({q.reading_order for q in self.items}) != len(self.items):
            raise ValueError("duplicate reading order")
        return self


FieldRole: TypeAlias = Literal[
    "student_answer",
    "working",
    "teacher_annotation",
    "correction",
    "reference_answer",
    "diagram",
    "parent_note",
    "ai_reference",
]


class QuestionDetail(EducationValue):
    batch_id: Id
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    question_id: Id
    parent_question_id: Id | None
    display_locator: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    reading_order: Annotated[int, Field(ge=1, le=100)]
    subject_id: Id | None
    subject_resolution: Literal["resolved", "ambiguous", "unconfigured", "missing", "parent"]
    transcription_status: Literal[
        "readable", "partial", "missing_material", "unreadable", "no_learning_target"
    ]
    summary: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")] | None
    source_count: Annotated[int, Field(ge=0, le=20)]
    issue: Issue | None
    statement: Annotated[str, Field(max_length=8000, min_length=1, pattern="\\S")] | None
    shared_source_ids: Annotated[list[Id], Field(max_length=20), AfterValidator(unique_items)]
    field_roles: Annotated[list[FieldRole], Field(max_length=8), AfterValidator(unique_items)]
    proposal_revision: Annotated[int, Field(ge=0, le=2147483647)]

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.parent_question_id == self.question_id:
            raise ValueError("question cannot be its own parent")
        if (self.subject_resolution in ("resolved", "parent")) != (self.subject_id is not None):
            raise ValueError("inconsistent subject binding")
        return self


class Present(EducationValue):
    status: Literal["present"]
    text: Annotated[str, Field(max_length=4000, min_length=1, pattern="\\S")]


class NotPresent(EducationValue):
    status: Literal["not_present"]
    text: Literal[""]


class UnknownValue(EducationValue):
    status: Literal["uncertain", "legacy_unknown"]
    text: Literal[None]


class FieldValue(EducationValue):
    role: FieldRole
    value: Present | NotPresent | UnknownValue
    source_ids: Annotated[list[Id], Field(max_length=20), AfterValidator(unique_items)]
    author: Literal["material", "parent", "verified_reference", "unknown"]


class AssignSubject(EducationValue):
    action: Literal["assign_subject"]
    subject_id: Id


class CorrectStatement(EducationValue):
    action: Literal["correct_statement"]
    statement: Annotated[str, Field(max_length=8000, min_length=1, pattern="\\S")]


class CorrectField(EducationValue):
    action: Literal["correct_field"]
    field: FieldValue

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.field.author != "parent" or self.field.role == "ai_reference":
            raise ValueError("a correction must be attributed to the parent")
        return self


class Reparent(EducationValue):
    action: Literal["reparent"]
    parent_question_id: Id | None


class SplitParts(EducationValue):
    display_locator: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    statement: Annotated[str, Field(max_length=2000, min_length=1, pattern="\\S")]
    source_ids: Annotated[
        list[Id], Field(max_length=20, min_length=1), AfterValidator(unique_items)
    ]


class Split(EducationValue):
    action: Literal["split"]
    parts: Annotated[list[SplitParts], Field(max_length=20, min_length=2)]


class Join(EducationValue):
    action: Literal["join"]
    other_question_ids: Annotated[
        list[Id], Field(max_length=19, min_length=1), AfterValidator(unique_items)
    ]


class QuestionEdit(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    change: AssignSubject | CorrectStatement | CorrectField | Reparent | Split | Join


class CloudPreview(EducationValue):
    url: Annotated[str, Field(max_length=2048, min_length=1, pattern="^https://")]


class LocalPreview(EducationValue):
    download_path: Annotated[str, Field(max_length=512, min_length=1, pattern="^/[^/]")]


class PreviewLink(EducationValue):
    expires_in: Annotated[int, Field(ge=1, le=60)]
    location: CloudPreview | LocalPreview


class EvaluationRow(EducationValue):
    run_id: Id
    skill: Literal["identify-knowledge", "analyze-wrong-questions"]
    trial: Annotated[int, Field(ge=1, le=3)]
    arm: Literal["baseline", "candidate"]
    layer: Literal["fixed", "live"]
    asset_ids: Annotated[
        list[Annotated[str, Field(max_length=64, min_length=1, pattern="\\S")]],
        Field(max_length=9, min_length=1),
        AfterValidator(unique_items),
    ]
    family_alias: Annotated[str, Field(max_length=64, min_length=1, pattern="\\S")]
    source_sha: Digest
    gold_sha: Digest
    split_sha: Digest
    manifest_sha: Digest
    stage: Annotated[str, Field(max_length=40, min_length=1, pattern="\\S")]
    stratum: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]
    status: Literal["ok", "failed", "unsupported", "blocked", "not_run"]
    tp: Annotated[int, Field(ge=0, le=2147483647)]
    fp: Annotated[int, Field(ge=0, le=2147483647)]
    fn: Annotated[int, Field(ge=0, le=2147483647)]
    abstained: Annotated[int, Field(ge=0, le=2147483647)]
    violations: Annotated[int, Field(ge=0, le=2147483647)]
    attempts: Annotated[int, Field(ge=0, le=2147483647)]
    input_tokens: Annotated[int, Field(ge=0, le=2147483647)] | None
    output_tokens: Annotated[int, Field(ge=0, le=2147483647)] | None
    duration_ms: Annotated[int, Field(ge=0, le=2147483647)]
    cost_fen: Annotated[int, Field(ge=0, le=2147483647)] | None
    issue: Issue | None


class SourceSnapshot(EducationValue):
    batch_id: Id
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    page: PageImage
    content_digest: Digest
    decoded_digest: Digest
    rotation: Annotated[Literal[0, 90, 180, 270], BeforeValidator(strict_number)]
    crop: Box | None
    transform_origin: Literal["uploaded", "derived"]
    mirror_before_rotation: bool


class QuestionKey(EducationValue):
    batch_id: Id
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    question_id: Id
    item_key: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]
    source_ids: Annotated[list[Id], Field(max_length=20), AfterValidator(unique_items)]


class ActorScope(EducationValue):
    family_id: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]
    child_id: Id
    actor_id: Id


class StageBinding(EducationValue):
    skill: Literal["identify-knowledge", "analyze-wrong-questions"]
    stage: Annotated[str, Field(max_length=40, min_length=1, pattern="\\S")]
    schema_version: Literal["edu.2"]
    prompt_sha: Digest
    schema_sha: Digest
    shard: Annotated[int, Field(ge=1, le=400)]
    keys: Annotated[
        list[QuestionKey], Field(max_length=20, min_length=1), AfterValidator(unique_items)
    ]

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if len({key.item_key for key in self.keys}) != len(self.keys):
            raise ValueError("duplicate stage key")
        if len({(key.batch_id, key.revision) for key in self.keys}) != 1:
            raise ValueError("mixed input revisions")
        return self


class LocateBinding(EducationValue):
    batch_id: Id
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    skill: Literal["identify-knowledge", "analyze-wrong-questions"]
    stage: Literal["locate"]
    schema_version: Literal["edu.2"]
    prompt_sha: Digest
    schema_sha: Digest
    shard: Annotated[int, Field(ge=1, le=400)]
    page_keys: Annotated[
        list[Annotated[str, Field(pattern="^(image-[1-9]|text-1)$")]],
        Field(max_length=10, min_length=1),
        AfterValidator(unique_items),
    ]
    selection_digest: Digest


class InputBinding(EducationValue):
    batch_id: Id
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    actor: ActorScope
    proposal_revision: Annotated[int, Field(ge=0, le=2147483647)]
    occurred_at: Instant
    created_at: Instant
    kind: Literal["learning", "mistake"]
    authorization: Literal[
        "manual_confirm", "auto", "parent_designated", "teacher_marked", "assisted"
    ]
    digest: Digest

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if (self.kind == "learning") != (self.authorization in ("manual_confirm", "auto")):
            raise ValueError("authorization does not cover this intake")
        return self
