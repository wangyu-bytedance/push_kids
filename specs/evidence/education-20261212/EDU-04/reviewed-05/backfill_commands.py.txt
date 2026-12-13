"""Coverage reads and parent-confirmed, atomic textbook backfill. No model invocation."""

from typing import Protocol

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session

from push_kids.knowledge.catalog_contracts import KnowledgeScope
from push_kids.knowledge.catalog_repository import reviewed_identities
from push_kids.learning.commit import commit_textbook_entries
from push_kids.learning.education_contracts import (
    BackfillChunk,
    ChunkResult,
    CoverageItem,
    CoverageRequest,
    CoverageResult,
    SaveReceipt,
    SelectionReceipt,
)
from push_kids.learning.education_models import CoverageClock, LearningEvent
from push_kids.learning.education_service import (
    Operations,
    SelectionConflict,
    StaleRevision,
    authorize,
    line_rows,
    read_receipt,
    subject_scope,
)
from push_kids.learning.intake import digest
from push_kids.learning.intake_models import LearningCommitReceipt
from push_kids.material_analysis.contracts import ActorScope
from push_kids.persistence.models import (
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
)
from push_kids.platform.time import utcnow


class Selection(Protocol):
    path: str
    payload: dict
    remaining: int
    next_selection: SelectionReceipt | None

    def lock(self, db: Session, actor: ActorScope, chunk: BackfillChunk) -> None: ...
    def validate(self, db: Session, actor: ActorScope, chunk: BackfillChunk) -> None: ...
    def advance(
        self,
        db: Session,
        actor: ActorScope,
        chunk: BackfillChunk,
        result: ChunkResult,
        *,
        operation_row_id: str,
    ) -> None: ...


def _clock(db: Session, scope: KnowledgeScope, *, lock: bool = False) -> CoverageClock | None:
    query = (
        select(CoverageClock)
        .where(
            CoverageClock.family_id == scope.family_id,
            CoverageClock.child_id == scope.child_id,
            CoverageClock.subject_id == scope.subject_id,
        )
        .execution_options(populate_existing=True)
    )
    clock = db.scalar(query.with_for_update() if lock else query)
    if clock and (clock.family_id, clock.child_id, clock.subject_id) != (
        scope.family_id,
        scope.child_id,
        scope.subject_id,
    ):
        raise StaleRevision("学习范围已变化")
    return clock


def _covered(
    db: Session, scope: KnowledgeScope, bindings: dict[str, tuple[str, str, str, str]]
) -> set[str]:
    if not bindings:
        return set()
    family, child, subject = scope.family_id, scope.child_id, scope.subject_id
    event, occ, item = LearningEvent, KnowledgeOccurrence, KnowledgeItem
    record, receipt, sub = LearningRecord, LearningCommitReceipt, LearningSubmission
    pairs = [(semantic, value[1]) for semantic, value in bindings.items()]
    query = (
        select(event.semantic_key)
        .select_from(event)
        .join(occ, occ.id == event.occurrence_id)
        .join(item, item.id == occ.knowledge_item_id)
        .join(record, record.id == occ.learning_record_id)
        .join(receipt, receipt.id == event.commit_id)
        .join(sub, sub.id == event.submission_id)
        .where(
            event.family_id == family,
            event.child_id == child,
            event.subject_id == subject,
            event.semantic_key.in_(bindings.keys()),
            event.active.is_(True),
            event.covered.is_(True),
            tuple_(event.semantic_key, event.identity_key).in_(pairs),
            occ.family_id == family,
            item.family_id == family,
            item.child_id == child,
            item.subject_id == subject,
            item.identity_key == event.identity_key,
            record.family_id == family,
            record.child_id == child,
            record.subject_id == subject,
            record.submission_id == event.submission_id,
            receipt.family_id == family,
            receipt.child_id == child,
            receipt.submission_id == event.submission_id,
            sub.family_id == family,
            sub.child_id == child,
        )
        .distinct()
        .limit(len(bindings))
    )
    return {key for key in db.scalars(query) if key in bindings}


class BackfillCommands:
    def __init__(self, db: Session, *, operations: Operations, selection: Selection | None = None):
        self.db = db
        self.operations = operations
        self.selection = selection

    def coverage(self, actor: ActorScope, request: CoverageRequest) -> CoverageResult:
        db = self.db
        authorize(db, actor, write=False)
        scope = subject_scope(db, actor, request.subject_id)
        if request.scope_key != digest(
            [actor.family_id, actor.child_id, request.subject_id, request.directory_revision]
        ):
            raise StaleRevision("教材范围已变化")
        clock = _clock(db, scope)
        bindings = (
            reviewed_identities(db, scope, request.semantic_keys)
            if clock and clock.reconciled
            else {}
        )
        covered = _covered(db, scope, bindings)
        return CoverageResult(
            coverage_revision=clock.revision if clock else 0,
            items=[
                CoverageItem(
                    semantic_key=key,
                    state=(
                        "covered"
                        if key in covered
                        else "missing"
                        if key in bindings
                        else "legacy_unknown"
                    ),
                )
                for key in request.semantic_keys
            ],
        )

    def receipt(self, actor: ActorScope, operation_id: str) -> SaveReceipt:
        return read_receipt(self.db, self.operations, actor, operation_id)

    def commit_backfill(self, actor: ActorScope, chunk: BackfillChunk) -> ChunkResult:
        try:
            result = self._commit(actor, chunk)
            self.db.commit()
            return result
        except Exception:
            self.db.rollback()
            raise

    def _commit(self, actor: ActorScope, chunk: BackfillChunk) -> ChunkResult:
        db, selection = self.db, self.selection
        if selection is None:
            raise SelectionConflict("请先选择教材内容")
        authorize(db, actor, write=True)
        scope = subject_scope(db, actor, chunk.subject_id, lock=True)
        selection.lock(db, actor, chunk)
        op = self.operations.claim(
            db,
            **actor.model_dump(),
            operation_id=chunk.operation_id,
            command="confirmBackfill",
            resource_id=chunk.progress_id,
            method="POST",
            path=selection.path,
            payload=selection.payload,
        )
        if chunk.chunk < op.next_chunk:
            return self._replay(actor, chunk, op.row_id)
        if chunk.chunk != op.next_chunk or op.state not in {"partial", "processing"}:
            raise SelectionConflict("补录顺序不一致")
        selection.validate(db, actor, chunk)
        if (
            not chunk.confirmed_learned
            or chunk.occurred_at > utcnow()
            or chunk.book.subject_id != scope.subject_id
            or chunk.book.book.subject != scope.subject_name
            or any(
                not e.reference.entry_id
                or e.reference.directory_revision != chunk.book.directory_revision
                for e in chunk.entries
            )
        ):
            raise SelectionConflict("请核对补录范围和时间")
        clock = _clock(db, scope, lock=True)
        if not clock or not clock.reconciled or clock.revision != chunk.coverage_revision:
            raise StaleRevision("已学内容已变化")
        bindings = reviewed_identities(
            db, scope, [e.semantic_key for e in chunk.entries], lock=True
        )
        if any(
            e.semantic_key not in bindings or bindings[e.semantic_key][0] != e.canonical_id
            for e in chunk.entries
        ) or _covered(db, scope, bindings):
            raise StaleRevision("教材内容已变化或已学习")
        lines = commit_textbook_entries(db, actor, chunk, bindings, operation_row_id=op.row_id)
        clock.revision += 1
        result = ChunkResult(coverage_revision=clock.revision, items=lines)
        selection.advance(db, actor, chunk, result, operation_row_id=op.row_id)
        remaining = (
            selection.next_selection.count if selection.next_selection else selection.remaining
        )
        db.flush()
        receipt = SaveReceipt(
            operation_id=chunk.operation_id,
            revision=op.revision + 1,
            payload_digest=op.digest,
            state="partial" if selection.remaining else "committed",
            remaining=remaining,
            items=line_rows(db, actor, op.row_id),
            next_selection=None,
        )
        self.operations.advance(
            db, op, state=receipt.state, response=receipt.model_dump(mode="json")
        )
        return result

    def _replay(
        self, actor: ActorScope, chunk: BackfillChunk, operation_row_id: str
    ) -> ChunkResult:
        lines = line_rows(self.db, actor, operation_row_id, chunk=chunk.chunk)
        commit = lines[0].commit_id
        original = self.db.scalar(
            select(LearningCommitReceipt.payload_digest).where(
                LearningCommitReceipt.family_id == actor.family_id,
                LearningCommitReceipt.child_id == actor.child_id,
                LearningCommitReceipt.actor_id == actor.actor_id,
                LearningCommitReceipt.id == commit,
            )
        )
        if (
            original != digest(chunk.model_dump(mode="json"))
            or any(line.commit_id != commit or line.state != "accepted" for line in lines)
            or [line.item_id for line in lines] != [e.candidate_id for e in chunk.entries]
        ):
            raise SelectionConflict("原始补录片不匹配")
        return ChunkResult(coverage_revision=chunk.coverage_revision + 1, items=lines)
