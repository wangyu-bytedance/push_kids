"""Textbook progress policy. Only complete public evidence can enable a choice."""

import hashlib
import json
from collections.abc import Iterable, Sequence

from push_kids.curriculum_progress.contracts import Progress, ProgressChange
from push_kids.knowledge.curriculum_directory_contracts import (
    BookSnapshot,
    DirectoryEntry,
    DirectoryPage,
    DirectoryProof,
    ResolveRequest,
    ResolveResult,
)
from push_kids.platform.errors import ConflictError, NotFoundError

MAX_ENTRIES = 2000
MAX_PAGES = 40


class StaleRevision(ConflictError):
    code = "stale_revision"


class SelectionConflict(ConflictError):
    code = "selection_conflict"


def digest(value: object) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


class DirectoryFailure(ValueError):
    """A public directory cannot safely be used for progress."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


def verify_directory(
    book: BookSnapshot, pages: Iterable[DirectoryPage]
) -> tuple[DirectoryProof, tuple[DirectoryEntry, ...]]:
    rows: list[DirectoryEntry] = []
    seen: set[str] = set()
    cursors: set[str] = set()
    chapters: dict[str, tuple[int, str]] = {}
    identities: dict[str, tuple[str, str]] = {}
    source = ""
    total = page_count = 0
    complete = False
    for page_count, page in enumerate(pages, 1):
        if complete or page_count > MAX_PAGES:
            raise DirectoryFailure("invalid_evidence")
        if page.status != "ok":
            raise DirectoryFailure(page.status)
        if page.scope != book.book:
            raise DirectoryFailure("wrong_edition")
        if not page.items or not page.total:
            raise DirectoryFailure("incomplete_pages")
        if page_count == 1:
            source, total = page.source_revision, page.total
        if page.source_revision != source or page.total != total:
            raise DirectoryFailure("source_changed")
        for row in page.items:
            if row.entry_id in seen or not row.semantic_key or not row.kind or not row.canonical_id:
                raise DirectoryFailure("invalid_evidence")
            seen.add(row.entry_id)
            identity = (row.canonical_id, row.kind)
            if identities.setdefault(row.semantic_key, identity) != identity:
                raise DirectoryFailure("ambiguous")
            chapter = (row.chapter_order, row.chapter_name)
            new_chapter = row.chapter_id not in chapters
            if chapters.setdefault(row.chapter_id, chapter) != chapter or (
                row.chapter_order != len(chapters)
                or row.entry_order != (1 if new_chapter else rows[-1].entry_order + 1)
            ):
                raise DirectoryFailure("chapter_missing")
            rows.append(row)
        complete = page.next_cursor is None
        if len(rows) > total or complete != (len(rows) == total):
            raise DirectoryFailure("incomplete_pages")
        if page.next_cursor:
            if page.next_cursor in cursors:
                raise DirectoryFailure("invalid_evidence")
            cursors.add(page.next_cursor)
            if page_count == MAX_PAGES:
                raise DirectoryFailure("lookup_budget_exhausted")
    if not complete:
        raise DirectoryFailure("incomplete_pages")
    revision = digest([book.book.model_dump(), source, [r.model_dump() for r in rows]])
    if revision != book.directory_revision:
        raise DirectoryFailure("source_changed")
    proof = DirectoryProof(
        scope=book.book,
        source_revision=source,
        directory_revision=revision,
        page_count=page_count,
        total=total,
        chapter_count=len(chapters),
        complete=True,
    )
    return proof, tuple(rows)


def propose(
    progress_id: str,
    book: BookSnapshot,
    rows: Sequence[DirectoryEntry],
    request: ResolveRequest,
    result: ResolveResult,
    coverage_revision: int,
) -> Progress:
    """Use only verified citations belonging to this input, subject and actual target."""
    if request.book != book or (request.batch_id, request.revision) != (
        result.batch_id,
        result.revision,
    ):
        raise StaleRevision("材料或教材版本已更新")
    targets = {t.target_id: t for t in request.targets}
    if (
        len(targets) != len(request.targets)
        or len(result.items) != len(targets)
        or {r.target_id for r in result.items} != set(targets)
    ):
        raise DirectoryFailure("invalid_evidence")
    entries = {e.entry_id: e for e in rows}
    farthest: DirectoryEntry | None = None
    scope_conflict = False
    target_id = None
    for item in result.items:
        target = targets[item.target_id]
        if (target.batch_id, target.revision) != (request.batch_id, request.revision) or (
            set(target.question_ids) != set(item.question_ids)
        ):
            raise DirectoryFailure("invalid_evidence")
        if item.origin.reason_code == "scope_conflict":
            scope_conflict |= target.subject_id == book.subject_id
            continue
        if (
            target.subject_id != book.subject_id
            or not item.coverage_eligible
            or item.origin.kind != "textbook_verified"
            or item.origin.lookup != "verified"
            or item.identity_state not in {"equivalent", "new"}
        ):
            continue
        for ref in item.origin.citations:
            row = entries.get(ref.entry_id or "")
            if (
                not row
                or ref.directory_revision != book.directory_revision
                or row.kind != target.kind
                or row.canonical_id != item.canonical_id
                or row.reference_id != ref.reference_id
                or row.objective != ref.objective
                or ref.quote not in row.quote
            ):
                raise DirectoryFailure("invalid_evidence")
            if not farthest or row.chapter_order > farthest.chapter_order:
                farthest, target_id = row, item.target_id
    blocked = scope_conflict and farthest is None
    return Progress(
        progress_id=progress_id,
        revision=1,
        book=book,
        subject_id=book.subject_id,
        status="proposed" if farthest else "ambiguous",
        proposed_chapter_id=farthest.chapter_id if farthest else None,
        confirmed_chapter_id=None,
        source_target_id=target_id,
        complete=not blocked,
        issue="scope_conflict" if blocked else None if farthest else "ambiguous",
        coverage_revision=coverage_revision,
    )


def decide(current: Progress, change: ProgressChange, chapters: set[str]) -> Progress:
    if (
        current.revision != change.expected_revision
        or current.status == "stale"
        or (current.status == "withdrawn" and change.change.action != "confirm")
    ):
        raise StaleRevision("进度已变更，请刷新")
    chapter = None
    if change.change.action == "confirm":
        if (
            not current.book
            or not current.complete
            or current.status not in {"proposed", "confirmed", "ambiguous", "withdrawn"}
        ):
            raise SelectionConflict("缺少完整教材目录")
        chapter = change.change.chapter_id
        if chapter not in chapters:
            raise NotFoundError("未找到对应章节")
    return Progress.model_validate(
        {
            **current.model_dump(),
            "revision": current.revision + 1,
            "confirmed_chapter_id": chapter,
            "status": "confirmed" if chapter else "withdrawn",
            "issue": None,
        }
    )
