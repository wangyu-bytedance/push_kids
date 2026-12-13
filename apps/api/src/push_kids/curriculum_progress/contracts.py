"""Progress proposals, children-scoped selections and backfill confirmations. EDU-CONTRACTS-02."""

from __future__ import annotations

from typing import Annotated, Literal, Self

from push_kids.knowledge.content_contracts import Kind
from push_kids.knowledge.curriculum_directory_contracts import BookSnapshot
from push_kids.material_analysis.contracts import (
    Cursor,
    Digest,
    EducationValue,
    Id,
    Instant,
    Issue,
    strict_true,
    unique_items,
)
from pydantic import (
    AfterValidator,
    BeforeValidator,
    Field,
    model_validator,
)


class Progress(EducationValue):
    progress_id: Id
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    book: BookSnapshot | None
    subject_id: Id
    status: Literal[
        "proposed",
        "confirmed",
        "withdrawn",
        "partial",
        "lookup_unavailable",
        "lookup_budget_exhausted",
        "no_reference_match",
        "ambiguous",
        "stale",
    ]
    proposed_chapter_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")] | None
    confirmed_chapter_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")] | None
    source_target_id: Id | None
    complete: bool
    issue: Issue | None
    coverage_revision: Annotated[int, Field(ge=0, le=2147483647)]


class ProgressPage(EducationValue):
    snapshot: Digest
    items: Annotated[list[Progress], Field(max_length=50)]
    next_cursor: Cursor | None


class Chapter(EducationValue):
    chapter_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]
    chapter_order: Annotated[int, Field(ge=1, le=2147483647)]
    chapter_name: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    missing_count: Annotated[int, Field(ge=0, le=2147483647)] | None


class ChapterPage(EducationValue):
    snapshot: Digest
    items: Annotated[list[Chapter], Field(max_length=50)]
    next_cursor: Cursor | None


class ConfirmProgress(EducationValue):
    action: Literal["confirm"]
    chapter_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]


class WithdrawProgress(EducationValue):
    action: Literal["withdraw"]


class ProgressChange(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    change: ConfirmProgress | WithdrawProgress


class BackfillCandidate(EducationValue):
    candidate_id: Id
    chapter_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]
    chapter_order: Annotated[int, Field(ge=1, le=2147483647)]
    entry_order: Annotated[int, Field(ge=1, le=2147483647)]
    canonical_id: Id
    kind: Kind
    name: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    objective: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    coverage: Literal["missing", "legacy_unknown"]
    semantic_key: Digest


class BackfillCandidatePage(EducationValue):
    snapshot: Digest
    items: Annotated[list[BackfillCandidate], Field(max_length=50)]
    next_cursor: Cursor | None
    complete: bool
    eligible_count: Annotated[int, Field(ge=0, le=2147483647)] | None
    coverage_revision: Annotated[int, Field(ge=0, le=2147483647)]
    issue: Issue | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if not self.complete and self.eligible_count is not None:
            raise ValueError("unknown candidate set has no confirmed total")
        return self


class SelectItems(EducationValue):
    mode: Literal["items"]
    candidate_ids: Annotated[
        list[Id], Field(max_length=100, min_length=1), AfterValidator(unique_items)
    ]


class SelectChapter(EducationValue):
    mode: Literal["chapter"]
    chapter_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]


class SelectAll(EducationValue):
    mode: Literal["all"]


class Select(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    snapshot: Digest
    scope: SelectItems | SelectChapter | SelectAll


class SelectAllExcept(EducationValue):
    mode: Literal["all_except"]
    excluded_candidate_ids: Annotated[
        list[Id], Field(max_length=100, min_length=1), AfterValidator(unique_items)
    ]


class SelectChapterExcept(EducationValue):
    mode: Literal["chapter_except"]
    chapter_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]
    excluded_candidate_ids: Annotated[
        list[Id], Field(max_length=100, min_length=1), AfterValidator(unique_items)
    ]


class Select03(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    snapshot: Digest
    scope: SelectItems | SelectChapter | SelectAll | SelectAllExcept | SelectChapterExcept


class BackfillConfirm(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    selection_token: Annotated[
        str, Field(max_length=43, min_length=43, pattern="^[A-Za-z0-9_-]{43}$", repr=False)
    ]
    range_digest: Digest
    confirmed_learned: Annotated[Literal[True], BeforeValidator(strict_true)]
    occurred_at: Instant
    review_opt_in: bool = False
    expected_progress_revision: Annotated[int, Field(ge=1, le=2147483647)]


class UndoBackfill(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    commit_id: Id
    confirmed: Annotated[Literal[True], BeforeValidator(strict_true)]


class CurrentSelection(EducationValue):
    expected_revision: Annotated[int, Field(ge=1, le=2147483647)]
    selection_token: Annotated[
        str, Field(max_length=43, min_length=43, pattern="^[A-Za-z0-9_-]{43}$", repr=False)
    ]


class CancelledSelection(EducationValue):
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    cancelled: Annotated[Literal[True], BeforeValidator(strict_true)]
