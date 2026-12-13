"""Mistake observation, independent attempts and correction commands. EDU-CONTRACTS-02."""

from __future__ import annotations

from typing import Annotated, Literal, Self, TypeAlias

from pydantic import (
    AfterValidator,
    BeforeValidator,
    Field,
    model_validator,
)

from push_kids.material_analysis.contracts import (
    Box,
    Cursor,
    Digest,
    EducationValue,
    FieldRole,
    Id,
    Instant,
    Issue,
    Operation,
    strict_true,
    unique_items,
)

ReviewState: TypeAlias = Literal["recorded", "pending_review"]


class MistakeStart(EducationValue):
    occurred_at: Instant
    subject_hint_id: Id | None
    expected_media_count: Annotated[int, Field(ge=1, le=9)]


class RegionSelection(EducationValue):
    media_id: Id
    region: Box
    transform_version: Annotated[int, Field(ge=1, le=2147483647)]


class NumberSelection(EducationValue):
    media_id: Id
    number: Annotated[str, Field(max_length=16, min_length=1, pattern="\\S")]


class Recognize(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    mode: Literal["marked", "regions", "numbers", "all", "assisted"]
    regions: Annotated[list[RegionSelection], Field(max_length=20)]
    numbers: Annotated[list[NumberSelection], Field(max_length=20), AfterValidator(unique_items)]
    confirmed_all: bool
    record_another_event: bool

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if (self.mode == "regions") != bool(self.regions) or (self.mode == "numbers") != bool(
            self.numbers
        ):
            raise ValueError("selection does not match mode")
        if (self.mode == "all") != self.confirmed_all:
            raise ValueError("explicit all-question designation required")
        return self


Outcome: TypeAlias = Literal["saved", "needs_review", "missing_material", "excluded"]

Verdict: TypeAlias = Literal[
    "correct", "incorrect", "uncertain", "not_present", "not_checked", "legacy_unknown"
]


class FirstError(EducationValue):
    question_id: Id
    source_id: Id
    quote: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    rule: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]


class MistakeEntry(EducationValue):
    subject_id: Id | None
    subject_resolution: Literal["resolved", "ambiguous", "unconfigured", "missing", "parent"]
    question_id: Id
    item_id: Id
    display_locator: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    outcome: Outcome
    issue: Issue | None
    mistake_id: Id | None
    attempt_id: Id | None
    attempt_revision: Annotated[int, Field(ge=1, le=2147483647)] | None
    review_state: ReviewState | None
    scope_deferred: bool
    decision_revision: Annotated[int, Field(ge=1, le=2147483647)]
    question_revision: Annotated[int, Field(ge=1, le=2147483647)]

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        refs = (self.mistake_id, self.attempt_id, self.attempt_revision)
        if self.outcome == "saved":
            if None in refs or self.subject_id is None:
                raise ValueError("saved item requires a subject, question and attempt")
        elif any(refs):
            raise ValueError("unsaved item cannot advertise an attempt")
        return self


class OutcomeCounts(EducationValue):
    saved: Annotated[int, Field(ge=0, le=100)]
    needs_review: Annotated[int, Field(ge=0, le=100)]
    missing_material: Annotated[int, Field(ge=0, le=100)]
    excluded: Annotated[int, Field(ge=0, le=100)]


class MistakeEntryPage(EducationValue):
    snapshot: Digest
    items: Annotated[list[MistakeEntry], Field(max_length=50)]
    next_cursor: Cursor | None
    counts: OutcomeCounts
    revision: Annotated[int, Field(ge=1, le=2147483647)]


class Observation(EducationValue):
    subject_id: Id | None
    subject_resolution: Literal["resolved", "ambiguous", "unconfigured", "missing", "parent"]
    question_id: Id | None
    item_id: Id | None
    display_locator: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    outcome: Outcome
    issue: Issue | None
    mistake_id: Id | None
    attempt_id: Id | None
    attempt_revision: Annotated[int, Field(ge=1, le=2147483647)] | None
    review_state: ReviewState | None
    scope_deferred: bool
    source_mode: Literal["parent_designated", "teacher_marked", "assisted", "legacy_unknown"]
    answer_verdict: Verdict
    process_verdict: Verdict
    first_error: FirstError | None
    inherited_from: Id | None
    error_kind: Literal[
        "unknown", "calculation", "condition", "method", "transcription", "other", "legacy_unknown"
    ]
    field_roles: Annotated[list[FieldRole], Field(max_length=8), AfterValidator(unique_items)]
    content_ids: Annotated[list[Id], Field(max_length=20), AfterValidator(unique_items)]
    corrected_at: Instant | None
    batch_id: Id | None
    revision: Annotated[int, Field(ge=1, le=2147483647)] | None
    decision_revision: Annotated[int, Field(ge=1, le=2147483647)] | None
    question_revision: Annotated[int, Field(ge=1, le=2147483647)] | None
    legacy: bool

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.outcome != "saved" and any(
            (self.mistake_id, self.attempt_id, self.attempt_revision)
        ):
            raise ValueError("unsaved observation cannot advertise an attempt")
        if not self.legacy and None in (
            self.question_id,
            self.item_id,
            self.revision,
            self.batch_id,
            self.question_revision,
            self.decision_revision,
        ):
            raise ValueError("current observation requires versioned material keys")
        if self.first_error is not None and (
            self.first_error.question_id != self.question_id or self.inherited_from is not None
        ):
            raise ValueError("first error requires evidence on this question")
        if self.inherited_from is not None and self.inherited_from == self.question_id:
            raise ValueError("a question cannot inherit its own error")
        return self


class Decide(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    question_id: Id
    decision: Literal["wrong", "correct"]
    subject_id: Id | None
    expected_input_revision: Annotated[int, Field(ge=1, le=2147483647)]


class AttemptAction(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    action: Literal["mark_corrected", "clear_correction", "withdraw"]
    confirmed: Annotated[Literal[True], BeforeValidator(strict_true)]


class ActionReceipt(EducationValue):
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    operation_id: Operation
    attempt_id: Id
    withdrawn: bool
    corrected_at: Instant | None


class MistakeCard(EducationValue):
    mistake_id: Id
    attempt_id: Id
    subject_id: Id
    summary: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    occurred_at: Instant
    review_state: ReviewState
    corrected: bool
    group_id: Id | None
    group_name: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")] | None
    group_count: Annotated[int, Field(ge=1, le=2147483647)]
    attempt_revision: Annotated[int, Field(ge=1, le=2147483647)]
    question_revision: Annotated[int, Field(ge=1, le=2147483647)]


class MistakeCardPage(EducationValue):
    snapshot: Digest
    items: Annotated[list[MistakeCard], Field(max_length=50)]
    next_cursor: Cursor | None
    total_questions: Annotated[int, Field(ge=0, le=2147483647)]


class StudyReference(EducationValue):
    concept_id: Id
    point_id: Id | None
    content_id: Id | None
    name: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    point_name: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")] | None


class StudyReferencePage(EducationValue):
    snapshot: Digest
    items: Annotated[list[StudyReference], Field(max_length=50)]
    next_cursor: Cursor | None


class MistakeIdentity(EducationValue):
    attempt_id: Id
    question_id: Id
    mistake_id: Id
    input_revision: Annotated[int, Field(ge=1, le=2147483647)]
    evidence_digest: Digest
    event_id: Id


class AttemptPageItem(EducationValue):
    attempt_id: Id
    occurred_at: Instant
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    corrected_at: Instant | None


class AttemptPageItemPage(EducationValue):
    snapshot: Digest
    items: Annotated[list[AttemptPageItem], Field(max_length=50)]
    next_cursor: Cursor | None


class Eligibility(EducationValue):
    subject_id: Id
    content_id: Id | None
    can_confirm_learning: bool
    concept_ids: Annotated[list[Id], Field(max_length=20), AfterValidator(unique_items)]
    revision: Annotated[int, Field(ge=1, le=2147483647)]
