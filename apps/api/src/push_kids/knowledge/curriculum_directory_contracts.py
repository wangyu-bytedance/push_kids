"""Public directory port, frozen book and per-target resolution. EDU-CONTRACTS-02."""

from __future__ import annotations

from typing import Annotated, Literal, Protocol, Self

from pydantic import (
    AfterValidator,
    BeforeValidator,
    Field,
    model_validator,
)

from push_kids.knowledge.content_contracts import (
    Cursor,
    Digest,
    Id,
    Kind,
    KnowledgeValue,
    TargetProposal,
    strict_true,
    unique_items,
)


class DirectoryScope(KnowledgeValue):
    subject: Literal["语文", "数学", "英语"]
    grade: Annotated[int, Field(ge=1, le=6)]
    edition_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]
    edition_revision: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    volume: Annotated[str, Field(max_length=30, min_length=1, pattern="\\S")]
    catalog_revision: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]
    publisher: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]
    edition_name: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")]
    starting_grade: Annotated[str, Field(max_length=20, min_length=1, pattern="\\S")] | None


class BookSnapshot(KnowledgeValue):
    subject_id: Id
    preference_revision: Annotated[int, Field(ge=0, le=2147483647)]
    academic_year: Annotated[int, Field(ge=1900, le=9999)]
    term: Annotated[str, Field(max_length=50, min_length=1, pattern="\\S")]
    option_id: Digest
    book: DirectoryScope
    directory_revision: Digest


class DirectoryRequest(KnowledgeValue):
    scope: DirectoryScope
    cursor: Cursor | None
    limit: Annotated[int, Field(ge=1, le=50)]


class DirectoryEntry(KnowledgeValue):
    entry_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]
    chapter_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]
    chapter_order: Annotated[int, Field(ge=1, le=2147483647)]
    chapter_name: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    entry_order: Annotated[int, Field(ge=1, le=2147483647)]
    objective: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    quote: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    reference_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]
    semantic_key: Digest | None
    kind: Kind | None
    canonical_id: Id | None


class DirectoryPage(KnowledgeValue):
    scope: DirectoryScope
    source_revision: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]
    status: Literal[
        "ok",
        "partial",
        "lookup_unavailable",
        "lookup_budget_exhausted",
        "unsupported_scope",
        "no_reference_match",
        "invalid_evidence",
        "source_changed",
    ]
    items: Annotated[list[DirectoryEntry], Field(max_length=50)]
    total: Annotated[int, Field(ge=0, le=2000)] | None
    next_cursor: Cursor | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.total is not None and self.total < len(self.items):
            raise ValueError("inconsistent directory total")
        if self.status == "no_reference_match" and (
            self.items or self.next_cursor or self.total != 0
        ):
            raise ValueError("no match requires an empty completed response")
        if len({entry.entry_id for entry in self.items}) != len(self.items):
            raise ValueError("duplicate directory entry")
        return self


class Citation(KnowledgeValue):
    reference_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]
    entry_id: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")] | None
    directory_revision: Digest | None
    quote: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]
    objective: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]


class Origin(KnowledgeValue):
    kind: Literal["textbook_verified", "standard_only", "ai_personal", "parent_manual"]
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
    citations: Annotated[list[Citation], Field(max_length=2)]
    reason: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")] | None
    difference: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")] | None
    reason_code: (
        Literal[
            "not_requested",
            "scope_conflict",
            "wrong_edition",
            "chapter_missing",
            "incomplete_pages",
            "source_changed",
            "invalid_evidence",
            "timeout",
            "unavailable",
            "budget",
            "no_match",
            "ambiguous",
            "missing_material",
            "unsupported_scope",
            "missing_grade",
            "parent_not_unique",
            "no_approved_source",
        ]
        | None
    )

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.kind in ("textbook_verified", "standard_only") and (
            not self.citations or self.lookup != "verified"
        ):
            raise ValueError("verified origin requires supporting citations")
        return self


class ResolveRequest(KnowledgeValue):
    batch_id: Id
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    targets: Annotated[list[TargetProposal], Field(max_length=20, min_length=1)]
    book: BookSnapshot | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if len({target.target_id for target in self.targets}) != len(self.targets):
            raise ValueError("duplicate target ID")
        for target in self.targets:
            if (target.batch_id, target.revision) != (self.batch_id, self.revision):
                raise ValueError("stale target")
            if self.book is not None and self.book.subject_id != target.subject_id:
                raise ValueError("book does not belong to this subject")
        return self


class Candidate(KnowledgeValue):
    candidate_id: Id
    name: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    difference: Annotated[str, Field(max_length=300, min_length=1, pattern="\\S")]


class Resolution(KnowledgeValue):
    target_id: Id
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
    canonical_id: Id | None
    candidates: Annotated[list[Candidate], Field(max_length=20)]
    origin: Origin
    identity_state: Literal["equivalent", "new", "needs_confirmation", "ambiguous", "blocked"]
    coverage_eligible: bool
    question_ids: Annotated[
        list[Id], Field(max_length=100, min_length=1), AfterValidator(unique_items)
    ]
    stage: Literal["directory", "indicator", "align", "lookup", "local"] | None

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if self.coverage_eligible and self.origin.kind != "textbook_verified":
            raise ValueError("only verified textbook evidence can qualify for coverage")
        if len({candidate.candidate_id for candidate in self.candidates}) != len(self.candidates):
            raise ValueError("duplicate candidate")
        return self


class ResolveResult(KnowledgeValue):
    batch_id: Id
    revision: Annotated[int, Field(ge=1, le=2147483647)]
    items: Annotated[list[Resolution], Field(max_length=20, min_length=1)]


class DirectoryProof(KnowledgeValue):
    scope: DirectoryScope
    source_revision: Annotated[str, Field(max_length=100, min_length=1, pattern="\\S")]
    directory_revision: Digest
    page_count: Annotated[int, Field(ge=1, le=40)]
    total: Annotated[int, Field(ge=1, le=2000)]
    chapter_count: Annotated[int, Field(ge=1, le=2000)]
    complete: Annotated[Literal[True], BeforeValidator(strict_true)]

    @model_validator(mode="after")
    def check_contract(self) -> Self:
        if (
            self.total > self.page_count * 50
            or self.page_count > self.total
            or self.chapter_count > self.total
        ):
            raise ValueError("directory proof cannot cover these counts")
        return self


class ListEntry(KnowledgeValue):
    canonical_id: Id
    content_id: Id
    name: Annotated[str, Field(max_length=120, min_length=1, pattern="\\S")]
    first_confirmed_order: Annotated[int, Field(ge=1, le=2147483647)]
    unit: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    theme: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    book: BookSnapshot


class ListEntryPage(KnowledgeValue):
    snapshot: Digest
    items: Annotated[list[ListEntry], Field(max_length=50)]
    next_cursor: Cursor | None


class ListSummary(KnowledgeValue):
    list_id: Id
    subject_id: Id
    kind: Literal["hanzi", "word"]
    unit: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    theme: Annotated[str, Field(max_length=80, min_length=1, pattern="\\S")] | None
    entry_count: Annotated[int, Field(ge=1, le=2147483647)]
    book: BookSnapshot


class ListSummaryPage(KnowledgeValue):
    snapshot: Digest
    items: Annotated[list[ListSummary], Field(max_length=50)]
    next_cursor: Cursor | None


class PublicDirectory(Protocol):
    """Read one bounded, public page without receiving a family or child identifier."""

    def read(self, request: DirectoryRequest) -> DirectoryPage: ...
