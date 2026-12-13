"""EDU-CONTRACTS-02 §9.3. No cross-domain ORM imports, no registration side effects elsewhere."""

from datetime import datetime

from push_kids.persistence.models import Base, new_id
from push_kids.persistence.types import UTCDateTime
from push_kids.platform.time import utcnow
from sqlalchemy import CHAR, ForeignKey, ForeignKeyConstraint, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column

_SCOPE = ("family_id", "child_id")
_HASH = CHAR(64).with_variant(mysql.CHAR(64, charset="ascii", collation="ascii_bin"), "mysql")


class _Scoped:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    family_id: Mapped[str] = mapped_column(String(80))
    child_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("children.id", ondelete="RESTRICT"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


def _scope_id(name: str) -> UniqueConstraint:
    return UniqueConstraint(*_SCOPE, "id", name=f"uq_edu_{name}_scope_id")


def _reference(field: str, parent: str, *, cascade: bool = False) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        [*_SCOPE, field],
        [f"edu_{parent}.{c}" for c in (*_SCOPE, "id")],
        ondelete="CASCADE" if cascade else "RESTRICT",
    )


class Directory(_Scoped, Base):
    __tablename__ = "edu_directories"
    __table_args__ = (
        _scope_id("directories"),
        UniqueConstraint(*_SCOPE, "subject_id", "directory_revision", name="uq_edu_directory"),
        Index("ix_edu_directory_status", *_SCOPE, "subject_id", "status", "id"),
    )
    subject_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("subjects.id", ondelete="RESTRICT"), index=True
    )
    book: Mapped[str] = mapped_column(Text)
    directory_revision: Mapped[str] = mapped_column(_HASH)
    proof: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32))


class Entry(_Scoped, Base):
    __tablename__ = "edu_entries"
    __table_args__ = (
        _scope_id("entries"),
        _reference("directory_id", "directories"),
        UniqueConstraint(*_SCOPE, "directory_id", "entry_digest", name="uq_edu_entry_digest"),
        UniqueConstraint(
            *_SCOPE, "directory_id", "chapter_order", "entry_order", name="uq_edu_entry_order"
        ),
        Index(
            "ix_edu_entry_identity",
            *_SCOPE,
            "directory_id",
            "semantic_key",
            "chapter_order",
            "entry_order",
            "id",
        ),
        Index("ix_edu_entry_scoped_concept", *_SCOPE, "concept_id"),
    )
    directory_id: Mapped[str] = mapped_column(String(36))
    entry_digest: Mapped[str] = mapped_column(_HASH)
    chapter_order: Mapped[int]
    entry_order: Mapped[int]
    semantic_key: Mapped[str | None] = mapped_column(_HASH)
    concept_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("knowledge_concept_definitions.id", ondelete="RESTRICT"), index=True
    )
    detail: Mapped[str] = mapped_column(Text)


class ProgressRow(_Scoped, Base):
    __tablename__ = "edu_progress"
    __table_args__ = (
        _scope_id("progress"),
        _reference("directory_id", "directories"),
        _reference("source_target_id", "targets"),
        UniqueConstraint(*_SCOPE, "subject_id", "book_digest", name="uq_edu_progress_book"),
        Index("ix_edu_progress_subject", *_SCOPE, "subject_id", "id"),
        Index("ix_edu_progress_directory", *_SCOPE, "directory_id"),
        Index("ix_edu_progress_target", *_SCOPE, "source_target_id"),
    )
    subject_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("subjects.id", ondelete="RESTRICT"), index=True
    )
    book_digest: Mapped[str] = mapped_column(_HASH)
    directory_id: Mapped[str | None] = mapped_column(String(36))
    source_target_id: Mapped[str | None] = mapped_column(String(36))
    proposed_order: Mapped[int | None]
    confirmed_order: Mapped[int | None]
    revision: Mapped[int]
    status: Mapped[str] = mapped_column(String(32))
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime())


class Candidate(_Scoped, Base):
    __tablename__ = "edu_candidates"
    __table_args__ = (
        _scope_id("candidates"),
        _reference("progress_id", "progress"),
        _reference("entry_id", "entries"),
        UniqueConstraint(*_SCOPE, "progress_id", "snapshot", "entry_id", name="uq_edu_candidate"),
        Index(
            "ix_edu_candidate_page",
            *_SCOPE,
            "progress_id",
            "snapshot",
            "chapter_order",
            "entry_order",
            "id",
        ),
        Index(
            "ix_edu_candidate_identity", *_SCOPE, "progress_id", "snapshot", "semantic_key", "id"
        ),
        Index("ix_edu_candidate_entry", *_SCOPE, "entry_id"),
    )
    progress_id: Mapped[str] = mapped_column(String(36))
    progress_revision: Mapped[int]
    coverage_revision: Mapped[int]
    snapshot: Mapped[str] = mapped_column(_HASH)
    entry_id: Mapped[str] = mapped_column(String(36))
    semantic_key: Mapped[str] = mapped_column(_HASH)
    chapter_order: Mapped[int]
    entry_order: Mapped[int]
    coverage: Mapped[str] = mapped_column(String(16))


class Selection(_Scoped, Base):
    __tablename__ = "edu_selections"
    __table_args__ = (
        _scope_id("selections"),
        _reference("progress_id", "progress"),
        _reference("operation_row_id", "operations"),
        UniqueConstraint(*_SCOPE, "token_digest", name="uq_edu_selection_token"),
        Index("ix_edu_selection_state", *_SCOPE, "progress_id", "state", "expires_at", "id"),
        Index("ix_edu_selection_operation", *_SCOPE, "operation_row_id"),
    )
    progress_id: Mapped[str] = mapped_column(String(36))
    actor_id: Mapped[str] = mapped_column(String(36))
    progress_revision: Mapped[int]
    coverage_revision: Mapped[int]
    snapshot: Mapped[str] = mapped_column(_HASH)
    range_digest: Mapped[str] = mapped_column(_HASH)
    key_version: Mapped[str] = mapped_column(String(36))
    token_digest: Mapped[str] = mapped_column(_HASH)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime())
    state: Mapped[str] = mapped_column(String(16))
    revision: Mapped[int]
    next_ordinal: Mapped[int]
    operation_row_id: Mapped[str | None] = mapped_column(String(36))


class SelectionItem(_Scoped, Base):
    __tablename__ = "edu_selection_items"
    __table_args__ = (
        _scope_id("selection_items"),
        _reference("selection_id", "selections", cascade=True),
        _reference("candidate_id", "candidates"),
        UniqueConstraint(
            *_SCOPE, "selection_id", "semantic_key", name="uq_edu_selection_item_identity"
        ),
        UniqueConstraint(*_SCOPE, "selection_id", "ordinal", name="uq_edu_selection_item_order"),
        Index("ix_edu_selection_item_order", *_SCOPE, "selection_id", "ordinal", "id"),
        Index("ix_edu_selection_item_candidate", *_SCOPE, "candidate_id"),
    )
    selection_id: Mapped[str] = mapped_column(String(36))
    candidate_id: Mapped[str] = mapped_column(String(36))
    semantic_key: Mapped[str] = mapped_column(_HASH)
    ordinal: Mapped[int]
