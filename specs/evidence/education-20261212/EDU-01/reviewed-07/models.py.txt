"""Material snapshots and execution ledger. EDU-CONTRACTS-02 §9.1."""

from datetime import datetime

from sqlalchemy import (
    CHAR,
    Boolean,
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
class _MaterialRow:
    id: Mapped[str] = Column(String(36), primary_key=True, default=new_id)
    family_id: Mapped[str] = Column(String(80), nullable=False)
    child_id: Mapped[str] = Column(
        String(36), ForeignKey("children.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = Column(UTCDateTime(), default=utcnow, nullable=False)


def _link(column: str, table: str) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        [*_SCOPE, column], [f"edu_{table}.{k}" for k in (*_SCOPE, "id")], ondelete="RESTRICT"
    )


class MaterialInput(_MaterialRow, Base):
    __tablename__ = "edu_inputs"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_inputs_scope"),
        UniqueConstraint(*_SCOPE, "submission_id", "revision", name="uq_edu_inputs_version"),
        Index("ix_edu_inputs_active", *_SCOPE, "submission_id", "active", "revision"),
    )
    submission_id: Mapped[str] = Column(
        String(36),
        ForeignKey("learning_submissions.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    revision: Mapped[int] = Column(Integer, nullable=False)
    proposal_revision: Mapped[int] = Column(Integer, nullable=False)
    decision_revision: Mapped[int] = Column(Integer, nullable=False)
    cancel_revision: Mapped[int] = Column(Integer, nullable=False, default=0, server_default="0")
    actor_id: Mapped[str] = Column(String(36), nullable=False)
    authorization: Mapped[str] = Column(String(24), nullable=False)
    digest: Mapped[str] = Column(CHAR(64), nullable=False)
    phase: Mapped[str] = Column(String(24), nullable=False)
    text_snapshot = Column(String(4000))
    issue = Column(String(40))
    continuation = Column(Text)
    active: Mapped[bool] = Column(Boolean, nullable=False)


class MaterialBook(_MaterialRow, Base):
    __tablename__ = "edu_books"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_books_scope"),
        UniqueConstraint(*_SCOPE, "input_id", "subject_id", name="uq_edu_books_subject"),
        Index("ix_edu_books_subject", *_SCOPE, "subject_id"),
        _link("input_id", "inputs"),
    )
    input_id: Mapped[str] = Column(String(36), nullable=False)
    subject_id: Mapped[str] = Column(
        String(36), ForeignKey("subjects.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    snapshot = Column(Text)
    binding_digest: Mapped[str] = Column(CHAR(64), nullable=False)
    issue = Column(String(40))


class MaterialPage(_MaterialRow, Base):
    __tablename__ = "edu_pages"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_pages_scope"),
        UniqueConstraint(*_SCOPE, "input_id", "ordinal", name="uq_edu_pages_order"),
        UniqueConstraint(*_SCOPE, "input_id", "media_id", name="uq_edu_pages_media"),
        Index("ix_edu_pages_media", *_SCOPE, "media_id", "input_id"),
        _link("input_id", "inputs"),
    )
    input_id: Mapped[str] = Column(String(36), nullable=False)
    media_id: Mapped[str] = Column(
        String(36),
        ForeignKey("submission_media.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    ordinal: Mapped[int] = Column(Integer, nullable=False)
    snapshot: Mapped[str] = Column(Text, nullable=False)


class MaterialQuestion(_MaterialRow, Base):
    __tablename__ = "edu_questions"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_questions_scope"),
        UniqueConstraint(*_SCOPE, "input_id", "question_id", name="uq_edu_questions_identity"),
        UniqueConstraint(*_SCOPE, "input_id", "reading_order", name="uq_edu_questions_order"),
        Index(
            "ix_edu_questions_filtered", *_SCOPE, "input_id", "subject_id", "reading_order", "id"
        ),
        Index("ix_edu_questions_parent", *_SCOPE, "parent_id", "reading_order", "id"),
        Index("ix_edu_questions_subject", *_SCOPE, "subject_id"),
        _link("input_id", "inputs"),
        _link("parent_id", "questions"),
    )
    input_id: Mapped[str] = Column(String(36), nullable=False)
    question_id: Mapped[str] = Column(String(36), nullable=False)
    parent_id = Column(String(36))
    reading_order: Mapped[int] = Column(Integer, nullable=False)
    locator = Column(String(80))
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="RESTRICT"), index=True)
    subject_resolution: Mapped[str] = Column(String(24), nullable=False)
    transcription_status: Mapped[str] = Column(String(32), nullable=False)
    statement = Column(String(8000))
    issue = Column(String(40))


class MaterialSource(_MaterialRow, Base):
    __tablename__ = "edu_sources"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_sources_scope"),
        UniqueConstraint(*_SCOPE, "question_row_id", "ordinal", name="uq_edu_sources_order"),
        Index("ix_edu_sources_read", *_SCOPE, "question_row_id", "ordinal", "id"),
        Index("ix_edu_sources_page", *_SCOPE, "page_id"),
        _link("question_row_id", "questions"),
        _link("page_id", "pages"),
    )
    question_row_id: Mapped[str] = Column(String(36), nullable=False)
    page_id = Column(String(36))
    ordinal: Mapped[int] = Column(Integer, nullable=False)
    source_ref: Mapped[str] = Column(Text, nullable=False)


class MaterialField(_MaterialRow, Base):
    __tablename__ = "edu_fields"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_fields_scope"),
        UniqueConstraint(*_SCOPE, "question_row_id", "role", name="uq_edu_fields_role"),
        _link("question_row_id", "questions"),
    )
    question_row_id: Mapped[str] = Column(String(36), nullable=False)
    role: Mapped[str] = Column(String(24), nullable=False)
    value: Mapped[str] = Column(Text, nullable=False)


class MaterialRun(_MaterialRow, Base):
    __tablename__ = "edu_runs"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_runs_scope"),
        UniqueConstraint(
            *_SCOPE, "input_id", "stage", "shard", "fingerprint", name="uq_edu_runs_shard"
        ),
        Index("ix_edu_runs_job", *_SCOPE, "job_id", "state", "shard", "id"),
        _link("input_id", "inputs"),
    )
    input_id: Mapped[str] = Column(String(36), nullable=False)
    job_id: Mapped[str] = Column(
        String(36), ForeignKey("agent_jobs.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    stage: Mapped[str] = Column(String(40), nullable=False)
    shard: Mapped[int] = Column(Integer, nullable=False)
    fingerprint: Mapped[str] = Column(CHAR(64), nullable=False)
    state: Mapped[str] = Column(String(16), nullable=False)
    generation: Mapped[int] = Column(Integer, nullable=False)
    lease_until = Column(UTCDateTime())
    attempts: Mapped[int] = Column(Integer, nullable=False)
    issue = Column(String(40))
    input_tokens: Mapped[int] = Column(Integer, nullable=False)
    output_tokens: Mapped[int] = Column(Integer, nullable=False)
    cost_fen: Mapped[int] = Column(Integer, nullable=False)
    elapsed_ms: Mapped[int] = Column(Integer, nullable=False)
    model_calls: Mapped[int] = Column(Integer, nullable=False)
    lookup_calls: Mapped[int] = Column(Integer, nullable=False)
