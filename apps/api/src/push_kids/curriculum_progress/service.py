"""Server-owned progress snapshots. Caller holds the request transaction and owns rollback."""

from __future__ import annotations

import hashlib
import hmac
from collections.abc import Callable, Iterator, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from push_kids.children.curriculum_options import subject_scope
from push_kids.children.service import ChildrenService
from push_kids.curriculum_progress import domain
from push_kids.curriculum_progress.contracts import (
    BackfillCandidate,
    BackfillCandidatePage,
    BackfillConfirm,
    CancelledSelection,
    Chapter,
    ChapterPage,
    CurrentSelection,
    Progress,
    ProgressChange,
    ProgressPage,
    Select,
    Select03,
    SelectAllExcept,
    SelectChapter,
    SelectChapterExcept,
    SelectItems,
)
from push_kids.curriculum_progress.models import (
    Candidate,
    Directory,
    Entry,
    ProgressRow,
    Selection,
    SelectionItem,
)
from push_kids.knowledge.curriculum_directory_contracts import (
    BookSnapshot,
    Citation,
    DirectoryEntry,
    DirectoryPage,
    DirectoryProof,
    DirectoryRequest,
    PublicDirectory,
    ResolveRequest,
    ResolveResult,
)
from push_kids.learning.backfill_commands import BackfillCommands
from push_kids.learning.education_contracts import (
    BackfillChunk,
    BackfillEntry,
    ChunkResult,
    CoverageRequest,
    CoverageResult,
    SaveReceipt,
    SelectionReceipt,
)
from push_kids.learning.education_service import Operations
from push_kids.material_analysis.contracts import ActorScope, encode_success
from push_kids.persistence.models import Child, Family, new_id
from push_kids.platform.context import RequestContext, revalidate_write_context
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import AppError, DependencyError, GoneError, NotFoundError
from push_kids.platform.pagination import decode_cursor, encode_cursor
from push_kids.platform.time import utcnow
from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import Session, aliased


class OperationRegistry(Operations, Protocol):
    def selection_scope(
        self,
        db: Session,
        *,
        family_id: str,
        child_id: str,
        actor_id: str,
        resource_id: str,
        operation_row_id: str,
        selection_id: str,
    ) -> dict: ...


class Signer(Protocol):
    @property
    def active_version(self) -> str: ...

    def sign(
        self,
        *,
        key_version: str,
        selection_id: str,
        family_id: str,
        child_id: str,
        actor_id: str,
        progress_revision: int,
        coverage_revision: int,
        selection_revision: int,
        range_digest: str,
        expires_at: datetime,
        now: datetime,
    ) -> str: ...


class InvalidCursor(AppError):
    status_code = 422
    code = "invalid_cursor"


class InvalidRequest(AppError):
    status_code = 422
    code = "invalid_input"


def read_directory(
    port: PublicDirectory, book: BookSnapshot
) -> tuple[DirectoryProof, tuple[DirectoryEntry, ...]]:
    """Run outside a write transaction. The port never receives any private scope."""

    def pages() -> Iterator[DirectoryPage]:
        cursor = None
        for _ in range(domain.MAX_PAGES):
            page = port.read(DirectoryRequest(scope=book.book, cursor=cursor, limit=50))
            yield page
            cursor = page.next_cursor
            if not cursor:
                break

    return domain.verify_directory(book, pages())


def _scope(model: Any, actor: ActorScope):
    return and_(model.family_id == actor.family_id, model.child_id == actor.child_id)


def _tenant(actor: ActorScope) -> dict[str, str]:
    return {"family_id": actor.family_id, "child_id": actor.child_id}


def _stale() -> domain.StaleRevision:
    return domain.StaleRevision("教材、进度或已学记录已变更，请刷新")


def _conflict() -> domain.SelectionConflict:
    return domain.SelectionConflict("选择已变更，请重新核对")


def _missing() -> NotFoundError:
    return NotFoundError("未找到该次教材进度或选择")


def _fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def _mode(body: Select | Select03) -> str | dict:
    scope = body.scope
    if isinstance(scope, (SelectAllExcept, SelectChapterExcept)):
        return {
            "mode": scope.mode,
            "chapter_id": scope.chapter_id if isinstance(scope, SelectChapterExcept) else None,
            "excluded_candidate_ids": sorted(scope.excluded_candidate_ids),
        }
    return scope.mode


class ProgressService:
    """One authorized actor. Dependencies are supplied by the host, never by request fields."""

    def __init__(
        self,
        db: Session,
        context: RequestContext,
        child_id: str,
        *,
        current: Callable[[Session, ActorScope, str], tuple[BookSnapshot, str, int] | None],
        coverage: Callable[[ActorScope, CoverageRequest], CoverageResult],
        names: Callable[[ActorScope, str, list[str]], Mapping[str, str]],
        operations: OperationRegistry,
        signer: Signer,
    ):
        self.db = db
        self.context = context
        self.actor = ActorScope(
            family_id=context.family_id, child_id=child_id, actor_id=context.member_id or "local"
        )
        self.current = current
        self.coverage = coverage
        self.names = names
        self.operations = operations
        self.signer = signer

    def _authorize(self, write: bool) -> None:
        actor = self.actor
        if (actor.family_id, actor.actor_id) != (
            self.context.family_id,
            self.context.member_id or "local",
        ):
            raise _missing()
        if write:
            revalidate_write_context(self.db, self.context)
            child = ChildrenService.lock_existing_data_scope(
                self.db, actor.family_id, actor.child_id
            )
        else:
            child = ChildrenService.get_child(self.db, actor.family_id, actor.child_id)
        if (child.family_id, child.id) != (actor.family_id, actor.child_id):
            raise _missing()
        if not child.active or child.deleting:
            raise _stale()

    def _progress(self, progress_id: str, *, lock: bool) -> tuple[ProgressRow, DirectoryProof]:
        self._authorize(lock)
        stmt = (
            select(ProgressRow, Directory)
            .join(
                Directory,
                and_(
                    Directory.id == ProgressRow.directory_id,
                    Directory.subject_id == ProgressRow.subject_id,
                    _scope(Directory, self.actor),
                ),
            )
            .where(
                _scope(ProgressRow, self.actor),
                ProgressRow.id == progress_id,
            )
            .execution_options(populate_existing=True)
        )
        found = self.db.execute(stmt.with_for_update() if lock else stmt).one_or_none()
        if not found:
            raise _missing()
        row, directory = found
        if (row.family_id, row.child_id, row.id) != (
            self.actor.family_id,
            self.actor.child_id,
            progress_id,
        ):
            raise _missing()
        if (directory.family_id, directory.child_id, directory.id, directory.subject_id) != (
            row.family_id,
            row.child_id,
            row.directory_id,
            row.subject_id,
        ):
            raise _missing()
        return row, self._proof(directory)

    @staticmethod
    def _proof(directory: Directory) -> DirectoryProof:
        if directory.status != "ok" or not directory.proof:
            raise _stale()
        try:
            proof = DirectoryProof.model_validate_json(directory.proof)
            book = BookSnapshot.model_validate_json(directory.book)
        except ValueError:
            raise _stale() from None
        if (
            not proof.complete
            or proof.scope != book.book
            or proof.directory_revision != directory.directory_revision
            or book.directory_revision != directory.directory_revision
            or book.subject_id != directory.subject_id
        ):
            raise _stale()
        return proof

    def _authority(self, subject_id: str) -> tuple[BookSnapshot, str, int]:
        actor = self.actor
        subject = subject_scope(self.db, actor.family_id, actor.child_id, subject_id)
        if (subject.family_id, subject.child_id, subject.id) != (
            actor.family_id,
            actor.child_id,
            subject_id,
        ):
            raise _missing()
        current = self.current(self.db, actor, subject_id)
        if current is None:
            raise _stale()
        book, binding, revision = current
        if (
            not isinstance(book, BookSnapshot)
            or book.subject_id != subject_id
            or subject.name != book.book.subject
            or not binding
            or type(revision) is not int
            or not 0 <= revision <= 2147483647
        ):
            raise _stale()
        return book, binding, revision

    def _fresh(
        self, progress: ProgressRow, proof: DirectoryProof, expected: int
    ) -> tuple[BookSnapshot, str, int]:
        book, binding, revision = self._authority(progress.subject_id)
        if (
            progress.revision != expected
            or book.book != proof.scope
            or book.directory_revision != proof.directory_revision
            or progress.book_digest != domain.digest(book.model_dump())
            or not progress.directory_id
            or progress.status == "stale"
        ):
            raise _stale()
        return book, binding, revision

    def publish(
        self,
        request: ResolveRequest,
        result: ResolveResult,
        pages: Sequence[DirectoryPage],
    ) -> Progress:
        """Publish a fully verified batch from the host, never from an HTTP body."""
        self._authorize(True)
        if not request.book:
            raise domain.DirectoryFailure("missing_material")
        actor = self.actor
        book, binding, revision = self._authority(request.book.subject_id)
        proof, rows = domain.verify_directory(book, pages)
        proposal = domain.propose(new_id(), book, rows, request, result, revision)
        if proposal.issue == "scope_conflict":
            raise domain.DirectoryFailure("scope_conflict")
        book_digest = domain.digest(book.model_dump())
        old = self.db.scalar(
            select(ProgressRow)
            .where(
                _scope(ProgressRow, actor),
                ProgressRow.subject_id == book.subject_id,
                ProgressRow.book_digest == book_digest,
            )
            .with_for_update()
        )
        proposed = next(
            (r.chapter_order for r in rows if r.chapter_id == proposal.proposed_chapter_id), None
        )
        if old:
            if (old.family_id, old.child_id, old.subject_id) != (
                actor.family_id,
                actor.child_id,
                book.subject_id,
            ):
                raise _missing()
            old, existing_proof = self._progress(old.id, lock=True)
            if existing_proof != proof:
                raise _stale()
            if old.status == "confirmed" and not self._has_snapshot(
                old, self._snapshot(old, binding, revision)
            ):
                self._materialize(old, book, binding, revision)
            if old.status in {"proposed", "ambiguous"} and (
                old.proposed_order,
                old.source_target_id,
                old.status,
            ) != (proposed, proposal.source_target_id, proposal.status):
                old.proposed_order, old.source_target_id = proposed, proposal.source_target_id
                old.status, old.revision, old.updated_at = (
                    proposal.status,
                    old.revision + 1,
                    utcnow(),
                )
                self.db.flush()
            return self._view(old, book, revision)
        directory = self.db.scalar(
            select(Directory).where(
                _scope(Directory, actor),
                Directory.subject_id == book.subject_id,
                Directory.directory_revision == book.directory_revision,
            )
        )
        if not directory:
            directory = Directory()
            directory.family_id, directory.child_id = actor.family_id, actor.child_id
            directory.id, directory.subject_id = new_id(), book.subject_id
            directory.book, directory.proof = book.model_dump_json(), proof.model_dump_json()
            directory.directory_revision, directory.status = book.directory_revision, "ok"
            self.db.add(directory)
            self.db.flush()
            self.db.execute(
                Entry.__table__.insert(),
                [
                    dict(
                        **_tenant(actor),
                        id=new_id(),
                        directory_id=directory.id,
                        chapter_order=e.chapter_order,
                        entry_order=e.entry_order,
                        entry_digest=domain.digest(e.model_dump()),
                        semantic_key=e.semantic_key,
                        concept_id=e.canonical_id,
                        detail=e.model_dump_json(),
                    )
                    for e in rows
                ],
            )
        elif (directory.family_id, directory.child_id, directory.subject_id) != (
            actor.family_id,
            actor.child_id,
            book.subject_id,
        ) or self._proof(directory) != proof:
            raise _stale()
        self.db.execute(
            ProgressRow.__table__.insert().values(
                **_tenant(actor),
                id=proposal.progress_id,
                subject_id=book.subject_id,
                book_digest=book_digest,
                directory_id=directory.id,
                proposed_order=proposed,
                confirmed_order=None,
                source_target_id=proposal.source_target_id,
                status=proposal.status,
                revision=proposal.revision,
                updated_at=utcnow(),
            )
        )
        self.db.flush()
        return proposal

    def _chapters(self, progress: ProgressRow) -> dict[str, int]:
        details = self.db.scalars(
            select(Entry.detail)
            .where(
                _scope(Entry, self.actor),
                Entry.directory_id == progress.directory_id,
                Entry.entry_order == 1,
            )
            .order_by(Entry.chapter_order, Entry.id)
            .limit(domain.MAX_ENTRIES)
        )
        return {
            e.chapter_id: e.chapter_order
            for e in (DirectoryEntry.model_validate_json(raw) for raw in details)
        }

    def _view(self, row: ProgressRow, book: BookSnapshot, revision: int) -> Progress:
        chapters = {v: k for k, v in self._chapters(row).items()}
        return Progress.model_validate(
            dict(
                progress_id=row.id,
                revision=row.revision,
                book=book,
                subject_id=row.subject_id,
                status=row.status,
                proposed_chapter_id=chapters.get(row.proposed_order or 0),
                confirmed_chapter_id=chapters.get(row.confirmed_order or 0),
                source_target_id=row.source_target_id,
                complete=True,
                issue="ambiguous" if row.status == "ambiguous" else None,
                coverage_revision=revision,
            )
        )

    def _claim(self, pid: str, operation: str, command: str, suffix: str, payload: dict):
        return self.operations.claim(
            self.db,
            **self.actor.model_dump(),
            operation_id=operation,
            command=command,
            resource_id=pid,
            method="POST",
            payload=payload,
            path=f"/api/v1/children/{self.actor.child_id}/education/progress/{pid}/{suffix}",
        )

    def progress(
        self,
        books: Mapping[str, tuple[BookSnapshot, str, int]],
        *,
        subject_id: str | None = None,
        limit: int = 20,
        cursor: str | None = None,
    ) -> ProgressPage:
        """Only active, authorized books from one bounded host-side lookup (UI04 cap 20)."""
        self._authorize(False)
        if not 1 <= limit <= 50 or len(books) > 20:
            raise ValueError("进度范围无效")
        if subject_id is not None and subject_id not in books:
            raise _missing()
        current = {k: v for k, v in books.items() if not subject_id or k == subject_id}
        if any(subject != book.subject_id for subject, (book, _, _) in current.items()):
            raise _stale()
        filters = [
            and_(
                ProgressRow.subject_id == subject,
                ProgressRow.book_digest == domain.digest(book.model_dump()),
            )
            for subject, (book, _, _) in current.items()
        ]
        proposed, confirmed = aliased(Entry), aliased(Entry)

        def match(entry, order):
            return and_(
                _scope(entry, self.actor),
                entry.directory_id == ProgressRow.directory_id,
                entry.chapter_order == order,
                entry.entry_order == 1,
            )

        rows = (
            self.db.execute(
                select(ProgressRow, proposed.detail, confirmed.detail)
                .outerjoin(proposed, match(proposed, ProgressRow.proposed_order))
                .outerjoin(confirmed, match(confirmed, ProgressRow.confirmed_order))
                .where(_scope(ProgressRow, self.actor), or_(*filters))
                .order_by(ProgressRow.subject_id, ProgressRow.id)
                .limit(21)
            ).all()
            if filters
            else []
        )
        if len(rows) > 20:
            raise _stale()
        # Never advertise a complete current view until publication has caught up with
        # external coverage/input changes. Reads stay side-effect free and page-bounded.
        needed = {
            r.id: self._snapshot(r, current[r.subject_id][1], current[r.subject_id][2])
            for r, _, _ in rows
            if r.status == "confirmed" and r.confirmed_order != 1
        }
        stale = set(needed)
        if needed:
            present = self.db.scalars(
                select(Candidate.progress_id)
                .where(
                    _scope(Candidate, self.actor),
                    or_(
                        *(
                            and_(Candidate.progress_id == pid, Candidate.snapshot == digest)
                            for pid, digest in needed.items()
                        )
                    ),
                )
                .distinct()
                .limit(len(needed))
            )
            stale.difference_update(present)
        snapshot = domain.digest(
            [
                self.actor.model_dump(),
                self.context.role,
                subject_id,
                sorted(stale),
                [[r.id, r.revision, r.book_digest, *current[r.subject_id][1:]] for r, _, _ in rows],
            ]
        )
        scope = ["progress-2", snapshot]
        start = 0
        if cursor is not None:
            for i, (r, _, _) in enumerate(rows, 1):
                if encode_cursor(scope, {"subject": r.subject_id, "id": r.id}) == cursor:
                    start = i
                    break
            else:
                raise InvalidCursor("请刷新教材进度")
        items = []
        for r, p, c in rows[start : start + limit]:
            book, _, revision = current[r.subject_id]
            if (r.family_id, r.child_id) != (self.actor.family_id, self.actor.child_id):
                raise _missing()
            items.append(
                Progress.model_validate(
                    dict(
                        progress_id=r.id,
                        revision=r.revision,
                        book=book,
                        subject_id=r.subject_id,
                        status="stale" if r.id in stale else r.status,
                        complete=r.id not in stale,
                        coverage_revision=revision,
                        source_target_id=r.source_target_id,
                        proposed_chapter_id=DirectoryEntry.model_validate_json(p).chapter_id
                        if p
                        else None,
                        confirmed_chapter_id=DirectoryEntry.model_validate_json(c).chapter_id
                        if c
                        else None,
                        issue="stale_revision"
                        if r.id in stale
                        else "ambiguous"
                        if r.status == "ambiguous"
                        else None,
                    )
                )
            )
        while True:
            tail = items[-1] if items else None
            following = (
                encode_cursor(scope, {"subject": tail.subject_id, "id": tail.progress_id})
                if (tail and start + len(items) < len(rows))
                else None
            )
            page = ProgressPage(snapshot=snapshot, items=items, next_cursor=following)
            if _fits(page):
                return page
            items.pop()

    def chapters(
        self,
        pid: str,
        revision: int,
        *,
        limit: int = 20,
        cursor: str | None = None,
    ) -> ChapterPage:
        if not 1 <= limit <= 50:
            raise ValueError("无效页长")
        row, proof = self._progress(pid, lock=False)
        _, binding, version = self._fresh(row, proof, revision)
        snapshot = self._snapshot(row, binding, version)
        scope = ["chapters-2", self.actor.model_dump(), self.context.role, snapshot]
        filters = [
            _scope(Entry, self.actor),
            Entry.directory_id == row.directory_id,
            Entry.entry_order == 1,
        ]
        if cursor is not None:
            try:
                anchor = decode_cursor(cursor, scope)
                position = anchor.get("order")
                key = anchor.get("id")
                if (
                    set(anchor) != {"order", "id"}
                    or type(position) is not int
                    or not 1 <= position <= domain.MAX_ENTRIES
                    or not isinstance(key, str)
                    or encode_cursor(scope, anchor) != cursor
                    or self.db.scalar(
                        select(Entry.id).where(
                            *filters, Entry.chapter_order == position, Entry.id == key
                        )
                    )
                    != key
                ):
                    raise ValueError
            except ValueError as exc:
                raise InvalidCursor("请刷新章节") from exc
            filters.append(Entry.chapter_order > position)
        rows = self.db.execute(
            select(Entry.id, Entry.detail)
            .where(*filters)
            .order_by(Entry.chapter_order, Entry.id)
            .limit(limit + 1)
        ).all()
        details = [DirectoryEntry.model_validate_json(raw) for _, raw in rows[:limit]]
        if row.status == "confirmed":
            self._require_snapshot(row, snapshot)
        counts = dict(
            self.db.execute(
                select(Candidate.chapter_order, func.count(func.distinct(Candidate.semantic_key)))
                .where(
                    _scope(Candidate, self.actor),
                    Candidate.progress_id == row.id,
                    Candidate.snapshot == snapshot,
                    Candidate.coverage == "missing",
                    Candidate.chapter_order.in_([e.chapter_order for e in details]),
                )
                .group_by(Candidate.chapter_order)
            )
            .tuples()
            .all()
        )
        items = [
            Chapter(
                chapter_id=e.chapter_id,
                chapter_order=e.chapter_order,
                chapter_name=e.chapter_name,
                missing_count=counts.get(e.chapter_order, 0)
                if row.confirmed_order and e.chapter_order < row.confirmed_order
                else None,
            )
            for e in details
        ]
        while True:
            following = (
                encode_cursor(
                    scope, {"order": items[-1].chapter_order, "id": rows[len(items) - 1][0]}
                )
                if items and len(rows) > len(items)
                else None
            )
            page = ChapterPage(snapshot=snapshot, items=items, next_cursor=following)
            if _fits(page):
                return page
            items.pop()

    def decide(self, pid: str, operation: str, body: ProgressChange) -> Progress:
        row, proof = self._progress(pid, lock=True)
        receipt = self._claim(
            pid, operation, "decideProgress", "decisions", body.model_dump(mode="json")
        )
        if receipt.replayed:
            return Progress.model_validate(receipt.response)
        book, binding, revision = self._fresh(row, proof, body.expected_revision)
        chapters = self._chapters(row)
        view = domain.decide(self._view(row, book, revision), body, set(chapters))
        row.status, row.revision, row.updated_at = view.status, view.revision, utcnow()
        row.confirmed_order = chapters.get(view.confirmed_chapter_id or "")
        if row.confirmed_order:
            self._materialize(row, book, binding, revision)
        self.db.flush()
        self.operations.advance(
            self.db, receipt, state="committed", response=view.model_dump(mode="json")
        )
        return view

    def _snapshot(self, row: ProgressRow, binding: str, revision: int) -> str:
        return domain.digest(
            [
                self.actor.family_id,
                self.actor.child_id,
                row.subject_id,
                binding,
                row.book_digest,
                row.directory_id,
                row.id,
                row.revision,
                row.confirmed_order,
                revision,
                None,
            ]
        )

    def _materialize(self, row: ProgressRow, book: BookSnapshot, binding: str, revision: int):
        # Write stage only. Never walk the child's history or issue a per-entry query.
        assert row.confirmed_order
        entries = list(
            self.db.scalars(
                select(Entry)
                .where(
                    _scope(Entry, self.actor),
                    Entry.directory_id == row.directory_id,
                    Entry.chapter_order < row.confirmed_order,
                )
                .order_by(Entry.chapter_order, Entry.entry_order, Entry.id)
                .limit(domain.MAX_ENTRIES + 1)
            )
        )
        if len(entries) > domain.MAX_ENTRIES or any(not e.semantic_key for e in entries):
            raise _stale()
        keys = list(dict.fromkeys(str(e.semantic_key) for e in entries))
        scope_key = domain.digest(
            [self.actor.family_id, self.actor.child_id, row.subject_id, book.directory_revision]
        )
        states: dict[str, str] = {}
        for start in range(0, len(keys), 100):
            requested = keys[start : start + 100]
            result = self.coverage(
                self.actor,
                CoverageRequest(
                    subject_id=row.subject_id,
                    directory_revision=book.directory_revision,
                    semantic_keys=requested,
                    scope_key=scope_key,
                ),
            )
            if (
                result.coverage_revision != revision
                or len(result.items) != len(requested)
                or {i.semantic_key for i in result.items} != set(requested)
            ):
                raise _stale()
            states.update((i.semantic_key, i.state) for i in result.items)
        snapshot = self._snapshot(row, binding, revision)
        values = [
            dict(
                **_tenant(self.actor),
                id=new_id(),
                progress_id=row.id,
                progress_revision=row.revision,
                coverage_revision=revision,
                snapshot=snapshot,
                entry_id=e.id,
                semantic_key=e.semantic_key,
                chapter_order=e.chapter_order,
                entry_order=e.entry_order,
                coverage=states[str(e.semantic_key)],
            )
            for e in entries
        ]
        if values:
            self.db.execute(Candidate.__table__.insert(), values)

    def _has_snapshot(self, row: ProgressRow, snapshot: str) -> bool:
        # The first verified chapter has no predecessors. Otherwise even an all-covered
        # set must have a materialized witness matching the current binding and clock.
        if row.confirmed_order == 1:
            return True
        witness = self.db.scalar(
            select(Candidate.id)
            .where(
                _scope(Candidate, self.actor),
                Candidate.progress_id == row.id,
                Candidate.snapshot == snapshot,
                Candidate.progress_revision == row.revision,
            )
            .limit(1)
        )
        return witness is not None

    def _require_snapshot(self, row: ProgressRow, snapshot: str) -> None:
        if not self._has_snapshot(row, snapshot):
            raise _stale()

    def _advance_coverage(
        self, row: ProgressRow, binding: str, chunk: BackfillChunk, new_version: int
    ) -> None:
        """Project exactly the identities accepted by learning while its locks are held."""
        current = self._snapshot(row, binding, chunk.coverage_revision)
        following = self._snapshot(row, binding, new_version)
        covered = {entry.semantic_key for entry in chunk.entries}
        source = list(
            self.db.scalars(
                select(Candidate)
                .where(
                    _scope(Candidate, self.actor),
                    Candidate.progress_id == row.id,
                    Candidate.progress_revision == row.revision,
                    Candidate.snapshot == current,
                    Candidate.coverage_revision == chunk.coverage_revision,
                )
                .order_by(Candidate.chapter_order, Candidate.entry_order, Candidate.id)
                .limit(domain.MAX_ENTRIES + 1)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        )
        if len(source) > domain.MAX_ENTRIES or not covered.issubset(
            {c.semantic_key for c in source if c.coverage == "missing"}
        ):
            raise _stale()
        self.db.execute(
            Candidate.__table__.insert(),
            [
                dict(
                    **_tenant(self.actor),
                    id=new_id(),
                    progress_id=row.id,
                    progress_revision=row.revision,
                    coverage_revision=new_version,
                    snapshot=following,
                    entry_id=c.entry_id,
                    semantic_key=c.semantic_key,
                    chapter_order=c.chapter_order,
                    entry_order=c.entry_order,
                    coverage="covered" if c.semantic_key in covered else c.coverage,
                )
                for c in source
            ],
        )

    def _eligible_rows(
        self,
        row: ProgressRow,
        binding: str,
        revision: int,
        chapter_id: str | None,
    ):
        if row.status != "confirmed" or not row.confirmed_order:
            raise _conflict()
        snapshot = self._snapshot(row, binding, revision)
        actor = self.actor
        condition = (
            _scope(Candidate, actor),
            Candidate.progress_id == row.id,
            Candidate.progress_revision == row.revision,
        )
        self._require_snapshot(row, snapshot)
        earlier = aliased(Candidate)
        before = [
            _scope(earlier, actor),
            earlier.progress_id == row.id,
            earlier.snapshot == snapshot,
            earlier.semantic_key == Candidate.semantic_key,
            or_(
                earlier.chapter_order < Candidate.chapter_order,
                and_(
                    earlier.chapter_order == Candidate.chapter_order,
                    earlier.entry_order < Candidate.entry_order,
                ),
            ),
        ]
        filters = [
            *condition,
            Candidate.snapshot == snapshot,
            Candidate.coverage_revision == revision,
            Candidate.coverage.in_(("missing", "legacy_unknown")),
            Candidate.chapter_order < row.confirmed_order,
        ]
        if chapter_id is not None:
            extracted = func.json_extract(Entry.detail, "$.chapter_id")
            if self.db.get_bind().dialect.name == "mysql":
                extracted = func.json_unquote(extracted)
            raw = self.db.scalar(
                select(Entry.detail)
                .where(
                    _scope(Entry, actor),
                    Entry.directory_id == row.directory_id,
                    Entry.entry_order == 1,
                    extracted == chapter_id,
                )
                .limit(1)
            )
            detail = DirectoryEntry.model_validate_json(raw) if raw else None
            chapter = detail.chapter_order if detail and detail.chapter_id == chapter_id else None
            if not chapter or chapter >= row.confirmed_order:
                raise _missing()
            filters.append(Candidate.chapter_order == chapter)
            before.append(earlier.chapter_order == chapter)
        filters.append(~select(earlier.id).where(*before).exists())
        return (domain.digest([snapshot, chapter_id]) if chapter_id else snapshot), filters

    def candidates(
        self,
        pid: str,
        revision: int,
        *,
        chapter_id: str | None = None,
        limit: int = 20,
        cursor: str | None = None,
    ) -> BackfillCandidatePage:
        if type(limit) is not int or not 1 <= limit <= 50:
            raise ValueError("无效页长")
        row, proof = self._progress(pid, lock=False)
        _, binding, version = self._fresh(row, proof, revision)
        snapshot, filters = self._eligible_rows(row, binding, version, chapter_id)
        scope = [
            "backfill-2",
            self.actor.model_dump(),
            self.context.role,
            snapshot,
            "chapter_order,entry_order,id",
        ]
        eligible = self.db.scalar(
            select(func.count())
            .select_from(Candidate)
            .where(
                *filters,
                Candidate.coverage == "missing",
            )
        )
        if cursor is not None:
            try:
                anchor = decode_cursor(cursor, scope)
                if (
                    set(anchor) != {"chapter", "entry", "id"}
                    or encode_cursor(scope, anchor) != cursor
                ):
                    raise ValueError
                a, b, key = anchor["chapter"], anchor["entry"], anchor["id"]
                if (
                    type(a) is not int
                    or type(b) is not int
                    or not isinstance(key, str)
                    or (not 1 <= a <= domain.MAX_ENTRIES or not 1 <= b <= domain.MAX_ENTRIES)
                ):
                    raise ValueError
                if (
                    self.db.scalar(
                        select(Candidate.id).where(
                            *filters,
                            Candidate.id == key,
                            Candidate.chapter_order == a,
                            Candidate.entry_order == b,
                        )
                    )
                    != key
                ):
                    raise ValueError
            except ValueError as exc:
                raise InvalidCursor("请刷新候选页") from exc
            filters.append(
                or_(
                    Candidate.chapter_order > a,
                    and_(Candidate.chapter_order == a, Candidate.entry_order > b),
                    and_(
                        Candidate.chapter_order == a, Candidate.entry_order == b, Candidate.id > key
                    ),
                )
            )
        data = self.db.execute(
            select(Candidate, Entry)
            .join(Entry, Entry.id == Candidate.entry_id)
            .where(*filters, _scope(Entry, self.actor), Entry.directory_id == row.directory_id)
            .order_by(Candidate.chapter_order, Candidate.entry_order, Candidate.id)
            .limit(limit + 1)
        ).all()
        ids = [e.concept_id for _, e in data[:limit] if e.concept_id]
        names = self.names(self.actor, row.subject_id, ids) if ids else {}
        items: list[BackfillCandidate] = []
        for candidate, entry in data[:limit]:
            detail = _entry_detail(candidate, entry)
            if not detail.canonical_id or not detail.kind or detail.canonical_id not in names:
                raise _stale()
            items.append(
                BackfillCandidate.model_validate(
                    dict(
                        candidate_id=candidate.id,
                        chapter_id=detail.chapter_id,
                        chapter_order=detail.chapter_order,
                        entry_order=detail.entry_order,
                        canonical_id=detail.canonical_id,
                        kind=detail.kind,
                        name=names[detail.canonical_id],
                        objective=detail.objective,
                        coverage=candidate.coverage,
                        semantic_key=detail.semantic_key,
                    )
                )
            )
        while True:
            last = items[-1] if items else None
            following = (
                encode_cursor(
                    scope,
                    dict(chapter=last.chapter_order, entry=last.entry_order, id=last.candidate_id),
                )
                if last and len(data) > len(items)
                else None
            )
            page = BackfillCandidatePage(
                snapshot=snapshot,
                items=items,
                next_cursor=following,
                complete=True,
                eligible_count=eligible,
                coverage_revision=version,
                issue=None,
            )
            if _fits(page):
                return page
            items.pop()

    def select(self, pid: str, operation: str, body: Select | Select03) -> SelectionReceipt:
        row, proof = self._progress(pid, lock=True)
        payload = body.model_dump(mode="json")
        requested = body.scope
        excluded: list[str] = []
        if isinstance(requested, SelectItems):
            payload["scope"]["candidate_ids"].sort()
        elif isinstance(requested, (SelectAllExcept, SelectChapterExcept)):
            excluded = sorted(requested.excluded_candidate_ids)
            if not 1 <= len(excluded) <= 100 or len(set(excluded)) != len(excluded):
                raise InvalidRequest("排除项数量或内容无效")
            payload["scope"]["excluded_candidate_ids"] = excluded
        op = self._claim(pid, operation, "selectBackfill", "selections", payload)
        if op.replayed:
            selection = self.db.scalar(
                select(Selection)
                .where(
                    _scope(Selection, self.actor),
                    Selection.progress_id == pid,
                    Selection.actor_id == self.actor.actor_id,
                    Selection.id == op.response["selection_id"],
                )
                .with_for_update()
            )
            if not selection or (
                selection.family_id,
                selection.child_id,
                selection.actor_id,
                selection.progress_id,
                selection.id,
            ) != (
                self.actor.family_id,
                self.actor.child_id,
                self.actor.actor_id,
                pid,
                op.response["selection_id"],
            ):
                raise _missing()
            if selection.state != "active":
                raise GoneError("选择已失效，请刷新")
            return self._receipt(selection, op.response["count"])
        _, binding, version = self._fresh(row, proof, body.expected_revision)
        chapter = (
            requested.chapter_id
            if isinstance(requested, (SelectChapter, SelectChapterExcept))
            else None
        )
        if isinstance(requested, SelectItems) and body.snapshot != self._snapshot(
            row, binding, version
        ):
            # Explicit items can originate from a chapter-filtered page, including identities
            # whose earliest occurrence in the whole book belongs to a different chapter.
            chapter = next(
                (
                    name
                    for name in self._chapters(row)
                    if domain.digest([self._snapshot(row, binding, version), name]) == body.snapshot
                ),
                None,
            )
        snapshot, filters = self._eligible_rows(row, binding, version, chapter)
        if body.snapshot != snapshot:
            raise _stale()
        if isinstance(requested, SelectItems):
            filters.append(Candidate.id.in_(requested.candidate_ids))
        pairs = [
            (i, k)
            for i, k in self.db.execute(
                select(Candidate.id, Candidate.semantic_key)
                .where(*filters, Candidate.coverage == "missing")
                .order_by(Candidate.chapter_order, Candidate.entry_order, Candidate.id)
                .limit(domain.MAX_ENTRIES + 1)
            )
        ]
        if isinstance(requested, SelectItems) and {p[0] for p in pairs} != set(
            requested.candidate_ids
        ):
            raise _conflict()
        if excluded:
            rejected = set(excluded)
            if rejected - {cid for cid, _ in pairs}:
                owned = set(
                    self.db.scalars(
                        select(Candidate.id)
                        .where(
                            _scope(Candidate, self.actor),
                            Candidate.progress_id == pid,
                            Candidate.id.in_(excluded),
                        )
                        .limit(100)
                    )
                )
                if owned != rejected:
                    raise _missing()
                raise InvalidRequest("排除项超出可选范围")
            pairs = [(cid, key) for cid, key in pairs if cid not in rejected]
            if not pairs:
                raise InvalidRequest("请至少选择一项")
        selection, receipt = self._issue(
            row,
            version,
            snapshot,
            pairs,
            _mode(body),
            op.row_id,
            1,
        )
        self.operations.advance(
            self.db,
            op,
            state="committed",
            status=201,
            response={"selection_id": selection.id, "count": len(pairs)},
        )
        return receipt

    def _receipt(self, selection: Selection, count: int) -> SelectionReceipt:
        now = utcnow()
        if now >= selection.expires_at:
            raise GoneError("选择已过期，请重新选择")
        try:
            token = self.signer.sign(
                key_version=selection.key_version,
                selection_id=selection.id,
                family_id=selection.family_id,
                child_id=selection.child_id,
                actor_id=selection.actor_id,
                progress_revision=selection.progress_revision,
                coverage_revision=selection.coverage_revision,
                selection_revision=selection.revision,
                range_digest=selection.range_digest,
                expires_at=selection.expires_at,
                now=now,
            )
        except (RuntimeError, ValueError) as exc:
            raise DependencyError("选择凭据暂不可用") from exc
        if selection.token_digest and not hmac.compare_digest(
            selection.token_digest, _fingerprint(token)
        ):
            raise _conflict()
        return SelectionReceipt(
            selection_token=token,
            range_digest=selection.range_digest,
            count=count,
            next_count=min(100, count),
            expires_at=selection.expires_at,
            revision=selection.revision,
            coverage_revision=selection.coverage_revision,
            progress_revision=selection.progress_revision,
        )

    def _issue(
        self,
        row: ProgressRow,
        coverage: int,
        snapshot: str,
        pairs: Sequence[tuple[str, str]],
        mode: str | dict,
        operation_row_id: str,
        revision: int,
    ) -> tuple[Selection, SelectionReceipt]:
        if not 1 <= len(pairs) <= domain.MAX_ENTRIES or len({k for _, k in pairs}) != len(pairs):
            raise _conflict()
        try:
            version = self.signer.active_version
        except RuntimeError as exc:
            raise DependencyError("选择凭据暂不可用") from exc
        selection = Selection()
        selection.family_id, selection.child_id = self.actor.family_id, self.actor.child_id
        selection.id, selection.actor_id = new_id(), self.actor.actor_id
        selection.progress_id, selection.progress_revision = row.id, row.revision
        selection.coverage_revision, selection.snapshot = coverage, snapshot
        selection.range_digest = domain.digest([snapshot, mode, pairs])
        selection.key_version = version
        selection.expires_at = utcnow().replace(microsecond=0) + timedelta(minutes=15)
        selection.state, selection.revision, selection.next_ordinal = "active", revision, 1
        selection.operation_row_id = operation_row_id
        receipt = self._receipt(selection, len(pairs))
        selection.token_digest = _fingerprint(receipt.selection_token)
        self.db.add(selection)
        self.db.flush()
        self.db.execute(
            SelectionItem.__table__.insert(),
            [
                dict(
                    **_tenant(self.actor),
                    id=new_id(),
                    selection_id=selection.id,
                    candidate_id=cid,
                    semantic_key=key,
                    ordinal=i,
                )
                for i, (cid, key) in enumerate(pairs, 1)
            ],
        )
        return selection, receipt

    def _selection(self, pid: str, token: str, *, lock: bool = True) -> Selection:
        fingerprint = _fingerprint(token)
        stmt = (
            select(Selection)
            .where(
                _scope(Selection, self.actor),
                Selection.progress_id == pid,
                Selection.actor_id == self.actor.actor_id,
                Selection.token_digest == fingerprint,
            )
            .execution_options(populate_existing=True)
        )
        selection = self.db.scalar(stmt.with_for_update() if lock else stmt)
        if (
            not selection
            or (selection.family_id, selection.child_id, selection.actor_id, selection.progress_id)
            != (self.actor.family_id, self.actor.child_id, self.actor.actor_id, pid)
            or (not hmac.compare_digest(selection.token_digest, fingerprint))
        ):
            raise _missing()
        return selection

    def cancel(self, pid: str, operation: str, body: CurrentSelection) -> CancelledSelection:
        self._progress(pid, lock=True)
        selection = self._selection(pid, body.selection_token)
        op = self._claim(pid, operation, "cancelSelection", "selections/cancel", body.model_dump())
        if op.replayed:
            return CancelledSelection.model_validate(op.response)
        if (
            selection.state not in {"active", "claimed"}
            or selection.revision != body.expected_revision
        ):
            raise _conflict()
        self._receipt(selection, 1)
        selection.state = "cancelled"
        # Cancellation closes this signed revision without issuing a successor.
        result = CancelledSelection(cancelled=True, revision=selection.revision)
        self.db.flush()
        self.operations.advance(self.db, op, state="committed", response=result.model_dump())
        return result


def _fits(page: ChapterPage | ProgressPage | BackfillCandidatePage) -> bool:
    try:
        encode_success(page)
        return True
    except ValueError:
        return False


def _entry_detail(candidate: Candidate, entry: Entry) -> DirectoryEntry:
    detail = DirectoryEntry.model_validate_json(entry.detail)
    if (
        entry.id != candidate.entry_id
        or entry.entry_digest != domain.digest(detail.model_dump())
        or entry.concept_id != detail.canonical_id
        or candidate.semantic_key != detail.semantic_key
        or (candidate.chapter_order, candidate.entry_order)
        != (detail.chapter_order, detail.entry_order)
    ):
        raise _stale()
    return detail


class BackfillSelection:
    """One HTTP confirmation. Learning owns every transaction and the formal receipt."""

    def __init__(self, service: ProgressService, pid: str, operation: str, body: BackfillConfirm):
        self.service = service
        self.pid = pid
        self.operation = operation
        self.body = body
        self.path = f"/api/v1/children/{service.actor.child_id}/education/progress/{pid}/confirm"
        try:
            occurred_at = body.occurred_at.astimezone(UTC)
        except (OverflowError, ValueError):
            raise InvalidRequest("发生时间超出可用范围") from None
        self.payload = body.model_dump(mode="json")
        self.payload["occurred_at"] = occurred_at.isoformat().replace("+00:00", "Z")
        self.remaining = 0
        self.next_selection: SelectionReceipt | None = None

    def confirm(self) -> SaveReceipt:
        """Replay committed chunks and let learning atomically advance each new chunk."""
        svc = self.service
        commands = BackfillCommands(svc.db, operations=svc.operations, selection=self)
        begin_sqlite_write(svc.db)
        svc._authorize(True)
        prior = svc.operations.lookup(svc.db, **svc.actor.model_dump(), operation_id=self.operation)
        if prior and prior.state == "committed":
            # A completed operation is read-only. It never needs today's book, a fresh
            # selection or a usable signing key to return the original learning receipt.
            svc._selection(self.pid, self.body.selection_token)
            replay = svc._claim(
                self.pid, self.operation, "confirmBackfill", "confirm", self.payload
            )
            if not replay.replayed or replay.row_id != prior.row_id:
                raise _conflict()
            return self._saved(commands)
        for number in range(prior.next_chunk if prior else 1, 6):
            begin_sqlite_write(svc.db)
            chunk = self.chunk(number)
            last = self.remaining == len(chunk.entries)
            commands.commit_backfill(svc.actor, chunk)
            if last:
                break
        return self._saved(commands)

    def _saved(self, commands: BackfillCommands) -> SaveReceipt:
        svc = self.service
        receipt = commands.receipt(svc.actor, self.operation)
        if receipt.state != "committed" or not receipt.remaining:
            return receipt
        op = svc.operations.lookup(svc.db, **svc.actor.model_dump(), operation_id=self.operation)
        if not op:
            raise _missing()
        tail = svc.db.scalar(
            select(Selection)
            .where(
                _scope(Selection, svc.actor),
                Selection.progress_id == self.pid,
                Selection.actor_id == svc.actor.actor_id,
                Selection.operation_row_id == op.row_id,
                Selection.revision == self.body.expected_revision + 1,
                Selection.state == "active",
            )
            .execution_options(populate_existing=True)
        )
        if not tail or (
            tail.family_id,
            tail.child_id,
            tail.actor_id,
            tail.progress_id,
            tail.operation_row_id,
        ) != (svc.actor.family_id, svc.actor.child_id, svc.actor.actor_id, self.pid, op.row_id):
            return receipt
        if self._count(tail) != receipt.remaining:
            raise _conflict()
        try:
            continuation = svc._receipt(tail, receipt.remaining)
        except (GoneError, DependencyError):
            return receipt
        return receipt.model_copy(update={"next_selection": continuation})

    def _items(self, selection: Selection, number: int) -> list[tuple[Candidate, Entry]]:
        actor = self.service.actor
        start = (number - 1) * 20 + 1
        data = self.service.db.execute(
            select(Candidate, Entry, SelectionItem.ordinal, SelectionItem.semantic_key)
            .select_from(SelectionItem)
            .join(Candidate, Candidate.id == SelectionItem.candidate_id)
            .join(Entry, Entry.id == Candidate.entry_id)
            .where(
                _scope(SelectionItem, actor),
                _scope(Candidate, actor),
                _scope(Entry, actor),
                SelectionItem.selection_id == selection.id,
                Candidate.progress_id == self.pid,
                Candidate.progress_revision == selection.progress_revision,
                SelectionItem.ordinal.between(start, start + 19),
            )
            .order_by(SelectionItem.ordinal)
            .limit(20)
        ).all()
        if not data or any(
            ordinal != index or candidate.semantic_key != key or candidate.coverage != "missing"
            for index, (candidate, _, ordinal, key) in enumerate(data, start)
        ):
            raise _conflict()
        return [(c, e) for c, e, _, _ in data]

    def _count(self, selection: Selection) -> int:
        count = self.service.db.scalar(
            select(func.count(SelectionItem.id)).where(
                _scope(SelectionItem, self.service.actor),
                SelectionItem.selection_id == selection.id,
            )
        )
        if not count or count > domain.MAX_ENTRIES:
            raise _conflict()
        return count

    def _frozen_pairs(self, selection: Selection) -> list[tuple[str, str]]:
        """Recompute the signed ordered set under the selection lock, including future chunks."""
        svc = self.service
        if not selection.operation_row_id:
            raise _conflict()
        mode: str | dict = "items"  # A continuation is always the exact ordered tail.
        if selection.revision == 1:
            try:
                scope = svc.operations.selection_scope(
                    svc.db,
                    **svc.actor.model_dump(),
                    resource_id=self.pid,
                    operation_row_id=selection.operation_row_id,
                    selection_id=selection.id,
                )
                mode = _mode(
                    Select03.model_validate(
                        {
                            "expected_revision": selection.progress_revision,
                            "snapshot": selection.snapshot,
                            "scope": scope,
                        }
                    )
                )
            except (RuntimeError, ValueError, NotFoundError):
                raise _conflict() from None
        rows = svc.db.execute(
            select(SelectionItem.ordinal, SelectionItem.candidate_id, SelectionItem.semantic_key)
            .where(_scope(SelectionItem, svc.actor), SelectionItem.selection_id == selection.id)
            .order_by(SelectionItem.ordinal)
            .limit(domain.MAX_ENTRIES + 1)
            .with_for_update()
        ).all()
        if not 1 <= len(rows) <= domain.MAX_ENTRIES or any(
            ordinal != index for index, (ordinal, _, _) in enumerate(rows, 1)
        ):
            raise _conflict()
        pairs = [(cid, key) for _, cid, key in rows]
        actual = domain.digest([selection.snapshot, mode, pairs])
        if not hmac.compare_digest(actual, selection.range_digest):
            raise _conflict()
        return pairs

    def chunk(self, number: int) -> BackfillChunk:
        """Build a pending chunk from the current book and the original frozen range."""
        if type(number) is not int or not 1 <= number <= 5:
            raise _conflict()
        row, proof = self.service._progress(self.pid, lock=False)
        selection = self.service._selection(self.pid, self.body.selection_token, lock=False)
        book, binding, version = self.service._fresh(row, proof, selection.progress_revision)
        if (
            selection.state in {"active", "claimed"}
            and version != selection.coverage_revision + number - 1
        ):
            raise _stale()
        entries = []
        for candidate, entry in self._items(selection, number):
            if candidate.snapshot != self.service._snapshot(
                row, binding, candidate.coverage_revision
            ):
                raise _stale()
            detail = _entry_detail(candidate, entry)
            if not detail.canonical_id or entry.directory_id != row.directory_id:
                raise _conflict()
            entries.append(
                BackfillEntry(
                    candidate_id=candidate.id,
                    canonical_id=detail.canonical_id,
                    semantic_key=candidate.semantic_key,
                    reference=Citation(
                        entry_id=detail.entry_id,
                        reference_id=detail.reference_id,
                        quote=detail.quote,
                        objective=detail.objective,
                        directory_revision=book.directory_revision,
                    ),
                )
            )
        self.remaining = min(self._count(selection), 100) - (number - 1) * 20
        return BackfillChunk(
            operation_id=self.operation,
            subject_id=row.subject_id,
            coverage_revision=selection.coverage_revision + number - 1,
            selection_id=selection.id,
            range_digest=self.body.range_digest,
            chunk=number,
            occurred_at=self.body.occurred_at,
            review_opt_in=self.body.review_opt_in,
            confirmed_learned=self.body.confirmed_learned,
            entries=entries,
            progress_id=self.pid,
            progress_revision=self.body.expected_progress_revision,
            book=book,
            snapshot=selection.snapshot,
        )

    def lock(self, db: Session, actor: ActorScope, chunk: BackfillChunk) -> None:
        # Replays must prove ownership before looking up the operation. Freshness is checked
        # only for a new chunk, so a family's own successful write cannot invalidate its receipt.
        if (
            db is not self.service.db
            or actor != self.service.actor
            or chunk.progress_id != self.pid
            or chunk.operation_id != self.operation
        ):
            raise _missing()
        self._row, self._proof = self.service._progress(self.pid, lock=True)
        self._selection = self.service._selection(self.pid, self.body.selection_token)
        if self._selection.id != chunk.selection_id or self._row.subject_id != chunk.subject_id:
            raise _missing()

    def validate(self, db: Session, actor: ActorScope, chunk: BackfillChunk) -> None:
        selection = self._selection
        if (
            db is not self.service.db
            or actor != self.service.actor
            or chunk.selection_id != selection.id
        ):
            raise _missing()
        if (
            selection.state != ("active" if chunk.chunk == 1 else "claimed")
            or selection.revision != self.body.expected_revision
            or selection.progress_revision != self.body.expected_progress_revision
            or not hmac.compare_digest(selection.range_digest, self.body.range_digest)
            or selection.next_ordinal != (chunk.chunk - 1) * 20 + 1
        ):
            raise _conflict()
        if self.body.occurred_at > utcnow():
            raise InvalidRequest("发生时间不能在未来")
        self._validated_pairs = self._frozen_pairs(selection)
        self.service._receipt(selection, len(self._validated_pairs))
        book, binding, revision = self.service._fresh(
            self._row, self._proof, selection.progress_revision
        )
        if (
            book != chunk.book
            or revision != chunk.coverage_revision
            or self._row.status != "confirmed"
        ):
            raise _stale()
        candidate, _ = self._items(selection, chunk.chunk)[0]
        expected = self.service._snapshot(self._row, binding, candidate.coverage_revision)
        if candidate.snapshot != expected:
            raise _stale()
        if chunk != self.chunk(chunk.chunk) or len(chunk.entries) != min(self.remaining, 20):
            raise _conflict()
        self._validated_binding = binding

    def advance(
        self,
        db: Session,
        actor: ActorScope,
        chunk: BackfillChunk,
        result: ChunkResult,
        *,
        operation_row_id: str,
    ) -> None:
        selection = self._selection
        if (
            db is not self.service.db
            or actor != self.service.actor
            or selection.id != chunk.selection_id
            or selection.next_ordinal != (chunk.chunk - 1) * 20 + 1
            or result.coverage_revision != chunk.coverage_revision + 1
            or any(item.state != "accepted" for item in result.items)
            or [item.item_id for item in result.items] != [e.candidate_id for e in chunk.entries]
        ):
            raise _conflict()
        op = self.service.operations.lookup(db, **actor.model_dump(), operation_id=self.operation)
        if not op or op.row_id != operation_row_id:
            raise _conflict()
        count = len(self._validated_pairs)
        self.service._advance_coverage(
            self._row, self._validated_binding, chunk, result.coverage_revision
        )
        selection.next_ordinal += len(chunk.entries)
        self.remaining = min(100, count) - selection.next_ordinal + 1
        if self.remaining < 0:
            raise _conflict()
        selection.state = "claimed" if self.remaining else "consumed"
        # Preserve the issuance operation permanently. The confirmation owns its own ledger row.
        if not self.remaining and count > 100:
            tail = self._validated_pairs[100:]
            _, self.next_selection = self.service._issue(
                self._row,
                result.coverage_revision,
                selection.snapshot,
                tail,
                "items",
                operation_row_id,
                selection.revision + 1,
            )
        db.flush()


def purge_education(db: Session, family_id: str, child_id: str | None) -> None:
    """Participate only in the deletion worker's authorized, frozen transaction."""
    if db.info.get("education_schema_ready") is False:
        return
    if not family_id or child_id == "":
        raise _conflict()
    if child_id is None:
        frozen = (
            db.scalar(
                select(Family.id)
                .where(Family.id == family_id, Family.status == "deleting")
                .with_for_update()
            )
            == family_id
        )
    else:
        frozen = db.execute(
            select(Child.family_id, Child.id)
            .where(Child.family_id == family_id, Child.id == child_id, Child.deleting.is_(True))
            .with_for_update()
        ).first() == (family_id, child_id)
    if not frozen:
        raise domain.SelectionConflict("清理范围尚未冻结")

    for model in (SelectionItem, Selection, Candidate, ProgressRow, Entry, Directory):
        # Retain the tenant index predicate and require byte equality on legacy MySQL collations.
        stmt = delete(model).where(
            model.family_id == family_id,
            func.hex(model.family_id) == family_id.encode().hex().upper(),
        )
        if child_id is not None:
            stmt = stmt.where(
                model.child_id == child_id,
                func.hex(model.child_id) == child_id.encode().hex().upper(),
            )
        db.execute(stmt.execution_options(synchronize_session=False))
