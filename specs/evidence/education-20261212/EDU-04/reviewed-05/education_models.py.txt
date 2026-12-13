"""Scoped proposal membership, edit overlays and formal learning links (EDU §9)."""

from datetime import datetime

from sqlalchemy import (
    CHAR,
    Boolean,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from push_kids.persistence.models import Base, new_id
from push_kids.persistence.types import UTCDateTime
from push_kids.platform.time import utcnow

_SCOPE = ("family_id", "child_id")


def _link(column: str, table: str) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        [*_SCOPE, column], [f"edu_{table}.{k}" for k in (*_SCOPE, "id")], ondelete="RESTRICT"
    )


class _LearningRow:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    family_id: Mapped[str] = mapped_column(String(80))
    child_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("children.id", ondelete="RESTRICT"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class AggregateRow(_LearningRow, Base):
    __tablename__ = "edu_aggregates"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_aggregates_scope"),
        UniqueConstraint(
            *_SCOPE, "input_id", "proposal_revision", "first_order", name="uq_edu_aggregates_order"
        ),
        Index(
            "ix_edu_aggregates_subject_order",
            *_SCOPE,
            "input_id",
            "proposal_revision",
            "subject_id",
            "first_order",
            "id",
        ),
        Index(
            "ix_edu_aggregates_order", *_SCOPE, "input_id", "proposal_revision", "first_order", "id"
        ),
        Index("ix_edu_aggregates_subject", *_SCOPE, "subject_id"),
        Index("ix_edu_aggregates_concept", *_SCOPE, "concept_id"),
        _link("input_id", "inputs"),
    )
    input_id: Mapped[str] = mapped_column(String(36))
    proposal_revision: Mapped[int] = mapped_column(Integer)
    first_order: Mapped[int] = mapped_column(Integer)
    subject_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("subjects.id", ondelete="RESTRICT"), index=True
    )
    semantic_key: Mapped[str | None] = mapped_column(CHAR(64))
    concept_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("knowledge_concept_definitions.id", ondelete="RESTRICT"), index=True
    )
    state: Mapped[str] = mapped_column(String(24))
    summary: Mapped[str] = mapped_column(Text)


class AggregateMember(_LearningRow, Base):
    __tablename__ = "edu_members"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_members_scope"),
        UniqueConstraint(*_SCOPE, "target_id", "proposal_revision", name="uq_edu_members_version"),
        Index("ix_edu_members_target", *_SCOPE, "aggregate_id", "target_id", "id"),
        _link("aggregate_id", "aggregates"),
        _link("target_id", "targets"),
    )
    aggregate_id: Mapped[str] = mapped_column(String(36))
    target_id: Mapped[str] = mapped_column(String(36))
    proposal_revision: Mapped[int] = mapped_column(Integer)


class AggregateEdit(_LearningRow, Base):
    __tablename__ = "edu_edits"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_edits_scope"),
        UniqueConstraint(*_SCOPE, "aggregate_id", name="uq_edu_edits_aggregate"),
        _link("aggregate_id", "aggregates"),
    )
    aggregate_id: Mapped[str] = mapped_column(String(36))
    revision: Mapped[int] = mapped_column(Integer)
    actor_id: Mapped[str] = mapped_column(String(36))
    expected_input: Mapped[int] = mapped_column(Integer)
    expected_proposal: Mapped[int] = mapped_column(Integer)
    patch: Mapped[str | None] = mapped_column(Text)
    state: Mapped[str] = mapped_column(String(16))
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class SaveLineRow(_LearningRow, Base):
    __tablename__ = "edu_save_lines"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_save_lines_scope"),
        UniqueConstraint(*_SCOPE, "operation_row_id", "ordinal", name="uq_edu_save_lines_order"),
        Index("ix_edu_save_lines_chunk", *_SCOPE, "operation_row_id", "chunk", "ordinal", "id"),
        Index("ix_edu_save_lines_commit", *_SCOPE, "commit_id", "id"),
        *(
            Index(f"ix_edu_save_lines_scope_{field}", *_SCOPE, field)
            for field in (
                "aggregate_id",
                "candidate_id",
                "record_id",
                "knowledge_id",
                "occurrence_id",
                "review_id",
            )
        ),
        _link("operation_row_id", "operations"),
        _link("aggregate_id", "aggregates"),
        _link("candidate_id", "candidates"),
    )
    operation_row_id: Mapped[str] = mapped_column(String(36))
    ordinal: Mapped[int] = mapped_column(Integer)
    chunk: Mapped[int] = mapped_column(Integer)
    aggregate_id: Mapped[str | None] = mapped_column(String(36))
    candidate_id: Mapped[str | None] = mapped_column(String(36))
    state: Mapped[str] = mapped_column(String(24))
    issue: Mapped[str | None] = mapped_column(String(40))
    commit_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("learning_commit_receipts.id", ondelete="RESTRICT"), index=True
    )
    record_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("learning_records.id", ondelete="RESTRICT"), index=True
    )
    knowledge_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("knowledge_items.id", ondelete="RESTRICT"), index=True
    )
    occurrence_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("knowledge_occurrences.id", ondelete="RESTRICT"), index=True
    )
    review_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("review_items.id", ondelete="RESTRICT"), index=True
    )


class LearningEvent(_LearningRow, Base):
    __tablename__ = "edu_events"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_events_scope"),
        UniqueConstraint(
            *_SCOPE, "subject_id", "event_digest", "identity_key", name="uq_edu_events_identity"
        ),
        UniqueConstraint(*_SCOPE, "occurrence_id", name="uq_edu_events_occurrence"),
        Index(
            "ix_edu_events_coverage",
            *_SCOPE,
            "subject_id",
            "semantic_key",
            "active",
            "covered",
            "id",
        ),
        Index("ix_edu_events_submission", *_SCOPE, "submission_id"),
        Index("ix_edu_events_commit", *_SCOPE, "commit_id"),
    )
    submission_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("learning_submissions.id", ondelete="RESTRICT"), index=True
    )
    subject_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("subjects.id", ondelete="RESTRICT"), index=True
    )
    event_digest: Mapped[str] = mapped_column(CHAR(64))
    identity_key: Mapped[str] = mapped_column(String(120))
    occurrence_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("knowledge_occurrences.id", ondelete="RESTRICT"), index=True
    )
    commit_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("learning_commit_receipts.id", ondelete="RESTRICT"), index=True
    )
    origin: Mapped[str] = mapped_column(String(32))
    covered: Mapped[bool] = mapped_column(Boolean)
    semantic_key: Mapped[str | None] = mapped_column(CHAR(64))
    active: Mapped[bool] = mapped_column(Boolean)


class OccurrenceSource(_LearningRow, Base):
    __tablename__ = "edu_occurrence_sources"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_occurrence_sources_scope"),
        UniqueConstraint(*_SCOPE, "occurrence_id", "support_id", name="uq_edu_occurrence_support"),
        Index("ix_edu_occurrence_sources_page", *_SCOPE, "occurrence_id", "id"),
        Index("ix_edu_occurrence_sources_point", *_SCOPE, "point_id"),
        Index("ix_edu_occurrence_sources_support", *_SCOPE, "support_id"),
        Index("ix_edu_occurrence_sources_content", *_SCOPE, "content_id"),
        _link("support_id", "support"),
        _link("content_id", "contents"),
    )
    occurrence_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("knowledge_occurrences.id", ondelete="RESTRICT"), index=True
    )
    support_id: Mapped[str] = mapped_column(String(36))
    point_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("knowledge_exam_point_definitions.id", ondelete="RESTRICT"),
        index=True,
    )
    content_id: Mapped[str] = mapped_column(String(36))


class CoverageClock(_LearningRow, Base):
    __tablename__ = "edu_coverage_clock"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_coverage_clock_scope"),
        UniqueConstraint(*_SCOPE, "subject_id", name="uq_edu_coverage_clock_subject"),
    )
    subject_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("subjects.id", ondelete="RESTRICT"), index=True
    )
    revision: Mapped[int] = mapped_column(Integer)
    reconciled: Mapped[bool] = mapped_column(Boolean)
