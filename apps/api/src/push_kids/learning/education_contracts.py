"""Learning proposals, decisions, chunk commands and explicit receipts. EDU-CONTRACTS-02."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Annotated, Literal, Self, TypeAlias

from pydantic import (
    AfterValidator,
    BeforeValidator,
    Field,
    model_validator,
)

from push_kids.knowledge.content_contracts import Content, Kind, Point
from push_kids.knowledge.curriculum_directory_contracts import (
    BookSnapshot,
    Candidate,
    Citation,
    Resolution,
)
from push_kids.material_analysis.contracts import (
    ActorScope,
    Cursor,
    Digest,
    EducationValue,
    Id,
    InputBinding,
    Instant,
    Issue,
    Operation,
    strict_number,
    strict_true,
    unique_items,
)


class LearningStart(EducationValue):
    occurred_at: Instant
    input_text: Annotated[str, Field(max_length=4000, min_length=1, pattern="\\S")] | None
    expected_media_count: Annotated[int, Field(ge=0, le=9)]
    save_mode: Literal["manual_confirm", "auto"]
    save_intent: bool
    input_revision: Annotated[Literal[1], BeforeValidator(strict_number)]
    record_another_event: bool

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if (self.save_mode == "auto") != self.save_intent:
            raise ValueError("explicit automatic-saving consent required")
        if not self.expected_media_count and not self.input_text:
            raise ValueError("empty submission")
        return self


class Aggregate(EducationValue):
    aggregate_id: Id
    subject_id: Id
    kind: Kind
    name: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    canonical_id: Id | None
    resolution: Literal[
        "existing_equivalent",
        "verified_new",
        "needs_definition_confirmation",
        "ambiguous",
        "missing_material",
        "lookup_unavailable",
        "no_reference_match",
        "unsupported_scope",
        "lookup_budget_exhausted",
    ]
    origin: Literal["textbook_verified", "standard_only", "ai_personal", "parent_manual"]
    lookup: Literal[
        "verified",
        "not_requested",
        "ambiguous",
        "missing_material",
        "lookup_unavailable",
        "lookup_budget_exhausted",
        "no_reference_match",
        "unsupported_scope",
        "partial",
    ]
    member_count: Annotated[int, Field(ge=1, le=400)]
    source_count: Annotated[int, Field(ge=0, le=2000)]
    question_count: Annotated[int, Field(ge=1, le=100)]
    focus_count: Annotated[int, Field(ge=0, le=8000)]
    draft_revision: Annotated[int, Field(ge=0, le=2147483647)]
    state: Literal["proposed", "edited", "excluded", "accepted", "stale", "needs_confirmation"]


class AggregatePage(EducationValue):
    snapshot: Digest
    items: Annotated[list[Aggregate], Field(max_length=50)]
    next_cursor: Cursor | None


class AggregateDetail(EducationValue):
    aggregate_id: Id
    subject_id: Id
    kind: Kind
    name: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    canonical_id: Id | None
    resolution: Literal[
        "existing_equivalent",
        "verified_new",
        "needs_definition_confirmation",
        "ambiguous",
        "missing_material",
        "lookup_unavailable",
        "no_reference_match",
        "unsupported_scope",
        "lookup_budget_exhausted",
    ]
    origin: Literal["textbook_verified", "standard_only", "ai_personal", "parent_manual"]
    lookup: Literal[
        "verified",
        "not_requested",
        "ambiguous",
        "missing_material",
        "lookup_unavailable",
        "lookup_budget_exhausted",
        "no_reference_match",
        "unsupported_scope",
        "partial",
    ]
    member_count: Annotated[int, Field(ge=1, le=400)]
    source_count: Annotated[int, Field(ge=0, le=2000)]
    question_count: Annotated[int, Field(ge=1, le=100)]
    focus_count: Annotated[int, Field(ge=0, le=8000)]
    draft_revision: Annotated[int, Field(ge=0, le=2147483647)]
    state: Literal["proposed", "edited", "excluded", "accepted", "stale", "needs_confirmation"]
    goal: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    boundary: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    content_id: Id
    candidates: Annotated[list[Candidate], Field(max_length=20)]
    editable_fields: Annotated[
        list[Literal["name", "goal", "boundary", "content", "focus", "subject_id"]],
        Field(max_length=6),
        AfterValidator(unique_items),
    ]
    difference: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")] | None
    content_revision: Annotated[int, Field(ge=1, le=2147483647)]


class Member(EducationValue):
    target_id: Id
    question_id: Id
    source_id: Id
    reading_order: Annotated[int, Field(ge=1, le=100)]
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    point_code: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    support_group: Id | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if (self.point_code is None) != (self.support_group is None):
            raise ValueError("incomplete point evidence edge")
        return self


class MemberPage(EducationValue):
    snapshot: Digest
    items: Annotated[list[Member], Field(max_length=50)]
    next_cursor: Cursor | None


class PointPage(EducationValue):
    snapshot: Digest
    items: Annotated[list[Point], Field(max_length=50)]
    next_cursor: Cursor | None


class ResolutionPage(EducationValue):
    snapshot: Digest
    items: Annotated[list[Resolution], Field(max_length=50)]
    next_cursor: Cursor | None


class ExcludeDraft(EducationValue):
    action: Literal["exclude"]


class RestoreDraft(EducationValue):
    action: Literal["restore"]


class SplitDraft(EducationValue):
    action: Literal["split"]
    target_ids: Annotated[
        list[Id], Field(max_length=399, min_length=1), AfterValidator(unique_items)
    ]


class MergeDraft(EducationValue):
    action: Literal["merge"]
    aggregate_ids: Annotated[
        list[Id], Field(max_length=19, min_length=1), AfterValidator(unique_items)
    ]


class ChooseDraft(EducationValue):
    action: Literal["choose"]
    candidate_id: Id


class EditDraft(EducationValue):
    action: Literal["edit"]
    name: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    goal: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    boundary: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    subject_id: Id
    content: Content
    focus: Annotated[list[Point], Field(max_length=20)]


DraftEdit: TypeAlias = (
    ExcludeDraft | RestoreDraft | SplitDraft | MergeDraft | ChooseDraft | EditDraft
)


class DraftChange(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    expected_draft_revision: Annotated[int, Field(ge=0, le=2147483647)]
    edit: DraftEdit
    expected_proposal_revision: Annotated[int, Field(ge=1, le=2147483647)]
    expected_content_revision: Annotated[int, Field(ge=1, le=2147483647)] | None


class Reuse(EducationValue):
    action: Literal["reuse"]
    candidate_id: Id


class ConfirmNew(EducationValue):
    action: Literal["confirm_new"]
    confirmed: Annotated[Literal[True], BeforeValidator(strict_true)]
    independent_from: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")] | None


class Choice(EducationValue):
    aggregate_id: Id
    expected_draft_revision: Annotated[int, Field(ge=0, le=2147483647)]
    definition_decision: Reuse | ConfirmNew


class LearningConfirm(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    confirmed_learned: Annotated[Literal[True], BeforeValidator(strict_true)]
    selections: Annotated[
        list[Choice], Field(max_length=100, min_length=1), AfterValidator(unique_items)
    ]
    expected_proposal_revision: Annotated[int, Field(ge=1, le=2147483647)]

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if len({choice.aggregate_id for choice in self.selections}) != len(self.selections):
            raise ValueError("duplicate aggregate decision")
        return self

    def rejected_choices(
        self,
        *,
        actor: ActorScope,
        issued_to: ActorScope,
        current: InputBinding,
        batch_id: str,
        offered: Mapping[str, AggregateDetail],
    ) -> frozenset[str]:
        """Compare with an actor-specific server menu. This does not grant write access."""
        if (
            actor != issued_to
            or (actor.family_id, actor.child_id)
            != (current.actor.family_id, current.actor.child_id)
            or current.kind != "learning"
            or batch_id != current.batch_id
            or self.expected_revision != current.revision
            or self.expected_proposal_revision != current.proposal_revision
        ):
            return frozenset(choice.aggregate_id for choice in self.selections)
        rejected = set()
        for choice in self.selections:
            entry = offered.get(choice.aggregate_id)
            decision = choice.definition_decision
            if (
                entry is None
                or entry.aggregate_id != choice.aggregate_id
                or entry.draft_revision != choice.expected_draft_revision
                or entry.state in ("excluded", "accepted", "stale")
                or (
                    isinstance(decision, Reuse)
                    and sum(c.candidate_id == decision.candidate_id for c in entry.candidates) != 1
                )
            ):
                rejected.add(choice.aggregate_id)
        return frozenset(rejected)


class SaveLine(EducationValue):
    item_id: Id
    state: Literal["accepted", "needs_confirmation", "rejected", "stale", "pending", "reversed"]
    issue: Issue | None
    commit_id: Id | None
    record_id: Id | None
    occurrence_id: Id | None
    knowledge_id: Id | None
    review_id: Id | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        ids = (self.commit_id, self.record_id, self.occurrence_id, self.knowledge_id)
        if self.state == "accepted" and None in ids:
            raise ValueError("accepted item missing formal references")
        if self.state not in ("accepted", "reversed") and any((*ids, self.review_id)):
            raise ValueError("uncommitted item cannot advertise formal references")
        return self


class SelectionReceipt(EducationValue):
    selection_token: Annotated[
        str, Field(max_length=43, min_length=43, pattern="^[A-Za-z0-9_-]{43}$", repr=False)
    ]
    range_digest: Digest
    expires_at: Instant
    count: Annotated[int, Field(ge=1, le=2000)]
    next_count: Annotated[int, Field(ge=1, le=100)]
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    coverage_revision: Annotated[int, Field(ge=0, le=2147483647)]
    progress_revision: Annotated[int, Field(ge=1, le=2147483647)]

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.next_count != min(100, self.count):
            raise ValueError("inconsistent next slice")
        return self


ReceiptState: TypeAlias = Literal[
    "processing", "partial", "committed", "failed", "cancelled", "reversed"
]


class ReceiptRef(EducationValue):
    operation_id: Operation
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    state: ReceiptState
    created_at: Instant


class ReceiptRefPage(EducationValue):
    items: Annotated[list[ReceiptRef], Field(max_length=50)]
    next_cursor: Cursor | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if len({item.operation_id for item in self.items}) != len(self.items):
            raise ValueError("a root receipt may appear only once")
        if not self.items and self.next_cursor is not None:
            raise ValueError("empty receipt page cannot continue")
        return self


class SaveReceipt(EducationValue):
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    operation_id: Operation
    payload_digest: Digest
    state: ReceiptState
    items: Annotated[list[SaveLine], Field(max_length=100, min_length=1)]
    remaining: Annotated[int, Field(ge=0, le=2147483647)]
    next_selection: SelectionReceipt | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if len({line.item_id for line in self.items}) != len(self.items):
            raise ValueError("duplicate receipt item")
        if self.next_selection and self.next_selection.count != self.remaining:
            raise ValueError("continuation does not match the remaining selection")
        return self


class ContinueSave(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    prior_operation_id: Operation
    action: Literal["resume", "cancel_remaining"]


class CoverageRequest(EducationValue):
    subject_id: Id
    directory_revision: Digest
    semantic_keys: Annotated[
        list[Digest], Field(max_length=100, min_length=1), AfterValidator(unique_items)
    ]
    scope_key: Digest


class CoverageItem(EducationValue):
    semantic_key: Digest
    state: Literal["covered", "missing", "legacy_unknown"]


class CoverageResult(EducationValue):
    coverage_revision: Annotated[int, Field(ge=0, le=2147483647)]
    items: Annotated[list[CoverageItem], Field(max_length=100, min_length=1)]


class BackfillEntry(EducationValue):
    candidate_id: Id
    canonical_id: Id
    semantic_key: Digest
    reference: Citation


class BackfillChunk(EducationValue):
    operation_id: Operation
    subject_id: Id
    coverage_revision: Annotated[int, Field(ge=0, le=2147483647)]
    selection_id: Id
    range_digest: Digest
    chunk: Annotated[int, Field(ge=1, le=5)]
    occurred_at: Instant
    review_opt_in: bool
    confirmed_learned: Annotated[Literal[True], BeforeValidator(strict_true)]
    entries: Annotated[
        list[BackfillEntry], Field(max_length=20, min_length=1), AfterValidator(unique_items)
    ]
    progress_id: Id
    progress_revision: Annotated[int, Field(ge=1, le=2147483647)]
    book: BookSnapshot
    snapshot: Digest

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.book.subject_id != self.subject_id:
            raise ValueError("backfill subject does not match book")
        if len({entry.semantic_key for entry in self.entries}) != len(self.entries) or len(
            {entry.candidate_id for entry in self.entries}
        ) != len(self.entries):
            raise ValueError("duplicate backfill identity or candidate")
        return self


class ChunkResult(EducationValue):
    coverage_revision: Annotated[int, Field(ge=0, le=2147483647)]
    items: Annotated[list[SaveLine], Field(max_length=20, min_length=1)]


class LearnedEvidence(EducationValue):
    batch_id: Id
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    question_id: Id
    source_id: Id
    occurrence_id: Id
    point_id: Id | None
    support_group: Id | None


class LearnedEvidencePage(EducationValue):
    snapshot: Digest
    items: Annotated[list[LearnedEvidence], Field(max_length=50)]
    next_cursor: Cursor | None


class CompensateChunk(EducationValue):
    operation_id: Operation
    commit_id: Id
    progress_id: Id
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    confirmed: Annotated[Literal[True], BeforeValidator(strict_true)]


class DraftView(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    expected_draft_revision: Annotated[int, Field(ge=0, le=2147483647)]
    expected_proposal_revision: Annotated[int, Field(ge=1, le=2147483647)]
    current: DraftEdit | None
    stale: bool


class CoveragePageRequest(EducationValue):
    subject_id: Id
    directory_revision: Digest
    expected_coverage_revision: Annotated[int, Field(ge=0, le=2147483647)]
    chapter_before: Annotated[int, Field(ge=1, le=2147483647)]
    chapter_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")] | None
    limit: Annotated[int, Field(ge=1, le=50)]
    cursor: Cursor | None
