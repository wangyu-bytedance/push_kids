"""Per-question outcomes and immutable attempt provenance, EDU-CONTRACTS-02 §9.3."""

from datetime import datetime

from sqlalchemy import (
    CHAR,
    Column,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, declarative_mixin

from push_kids.persistence.models import Base, new_id
from push_kids.persistence.types import UTCDateTime
from push_kids.platform.time import utcnow

_SCOPE = ("family_id", "child_id")


@declarative_mixin
class _ScopedRow:
    id: Mapped[str] = Column(String(36), primary_key=True, default=new_id)
    family_id: Mapped[str] = Column(String(80), nullable=False)
    child_id: Mapped[str] = Column(
        String(36), ForeignKey("children.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = Column(UTCDateTime(), default=utcnow, nullable=False)


def _link(column: str, table: str) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        [*_SCOPE, column], [f"{table}.{name}" for name in (*_SCOPE, "id")], ondelete="RESTRICT"
    )


class EducationMistakeEntry(_ScopedRow, Base):
    __tablename__ = "edu_mistake_entries"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_mistake_entries_scope"),
        UniqueConstraint(*_SCOPE, "input_id", "question_row_id", name="uq_edu_mistake_entry"),
        Index("ix_edu_me_outcome", *_SCOPE, "input_id", "outcome", "reading_order", "id"),
        Index("ix_edu_me_order", *_SCOPE, "input_id", "reading_order", "id"),
        Index("ix_edu_me_filtered", *_SCOPE, "input_id", "subject_id", "reading_order", "id"),
        Index("ix_edu_me_question", *_SCOPE, "question_row_id"),
        Index("ix_edu_me_subject", *_SCOPE, "subject_id"),
        Index("ix_edu_me_attempt", *_SCOPE, "attempt_id"),
        _link("input_id", "edu_inputs"),
        _link("question_row_id", "edu_questions"),
    )
    input_id: Mapped[str] = Column(String(36), nullable=False)
    question_row_id: Mapped[str] = Column(String(36), nullable=False)
    reading_order: Mapped[int] = Column(Integer, nullable=False)
    subject_id = Column(
        String(36), ForeignKey("subjects.id", ondelete="RESTRICT"), index=True, nullable=True
    )
    outcome: Mapped[str] = Column(String(24), nullable=False)
    decision_revision: Mapped[int] = Column(Integer, nullable=False)
    attempt_id = Column(
        String(36),
        ForeignKey("mistake_attempts.id", ondelete="RESTRICT"),
        index=True,
        nullable=True,
    )
    observation: Mapped[str] = Column(Text, nullable=False)


class EducationAttemptDetail(_ScopedRow, Base):
    __tablename__ = "edu_attempt_details"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_attempt_details_scope"),
        UniqueConstraint(*_SCOPE, "attempt_id", name="uq_edu_attempt_detail"),
        UniqueConstraint(*_SCOPE, "event_id", "entry_id", name="uq_edu_attempt_event"),
        Index("ix_edu_ad_entry", *_SCOPE, "entry_id"),
        Index("ix_edu_ad_evidence", *_SCOPE, "subject_id", "evidence_digest", "id"),
        _link("entry_id", "edu_mistake_entries"),
    )
    attempt_id: Mapped[str] = Column(
        String(36),
        ForeignKey("mistake_attempts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    entry_id: Mapped[str] = Column(String(36), nullable=False)
    event_id: Mapped[str] = Column(String(36), nullable=False)
    evidence_digest: Mapped[str] = Column(CHAR(64), nullable=False)
    subject_id: Mapped[str] = Column(
        String(36), ForeignKey("subjects.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    revision: Mapped[int] = Column(Integer, nullable=False)
    corrected_at = Column(UTCDateTime())
    snapshot: Mapped[str] = Column(Text, nullable=False)


class EducationAttemptSource(_ScopedRow, Base):
    __tablename__ = "edu_attempt_sources"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_attempt_sources_scope"),
        UniqueConstraint(*_SCOPE, "attempt_id", "source_id", name="uq_edu_attempt_source"),
        Index("ix_edu_as_read", *_SCOPE, "attempt_id", "ordinal", "id"),
        Index("ix_edu_as_source", *_SCOPE, "source_id", "attempt_id"),
        _link("source_id", "edu_sources"),
    )
    attempt_id: Mapped[str] = Column(
        String(36),
        ForeignKey("mistake_attempts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    source_id: Mapped[str] = Column(String(36), nullable=False)
    ordinal: Mapped[int] = Column(Integer, nullable=False)
