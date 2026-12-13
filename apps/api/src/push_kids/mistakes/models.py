"""A question can have several independently sourced attempts."""

from sqlalchemy import (
    Column,
    FetchedValue,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import deferred

from push_kids.persistence.models import Base, new_id
from push_kids.persistence.types import UTCDateTime
from push_kids.platform.time import utcnow


class ChildOwned:
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class MistakeInventory(ChildOwned, Base):
    __tablename__ = "mistake_inventories"
    __table_args__ = (UniqueConstraint("family_id", "child_id", name="uq_mistake_inventory"),)
    id = Column(String(36), primary_key=True, default=new_id)
    version = Column(Integer, nullable=False, default=1)


class MistakeQuestion(ChildOwned, Base):
    __tablename__ = "mistake_questions"
    __table_args__ = (
        UniqueConstraint("family_id", "child_id", "question_key", name="uq_mistake_key"),
        Index("ix_mistake_day", "family_id", "child_id", "occurred_at", "id"),
        Index("ix_mistake_subject", "family_id", "child_id", "subject_id", "occurred_at", "id"),
        Index("ix_mistake_state", "family_id", "child_id", "state", "occurred_at", "id"),
        Index("ix_mistake_similar", "family_id", "child_id", "subject_id", "stem_hash", "id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    question_key = Column(String(36), nullable=False, default=new_id)
    subject_id = Column(String(36), nullable=False)
    subject_name = Column(String(40), nullable=False)
    stem_hash = Column(String(64), nullable=False)
    question = Column(Text, nullable=False)
    question_type = Column(String(120))
    diagram = Column(Text)
    note = Column(Text)
    state = Column(String(20), nullable=False, default="unclassified")
    revision = Column(Integer, nullable=False, default=1)
    attempt_count = Column(Integer, nullable=False, default=0)
    latest_id = Column(String(36), nullable=False)
    occurred_at = Column(UTCDateTime(), nullable=False)


class MistakeAttempt(ChildOwned, Base):
    __tablename__ = "mistake_attempts"
    __table_args__ = (
        UniqueConstraint(
            "family_id",
            "child_id",
            "input_id",
            "input_revision",
            "source_item_key",
            name="uq_mistake_occurrence",
        ),
        Index(
            "ix_mistake_attempt_page", "family_id", "child_id", "question_id", "occurred_at", "id"
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    question_id = Column(
        String(36), ForeignKey("mistake_questions.id", ondelete="CASCADE"), nullable=False
    )
    input_id = Column(String(36), nullable=False)
    input_revision = Column(Integer, nullable=False)
    source_item_key = Column(String(64), nullable=False)
    occurred_at = Column(UTCDateTime(), nullable=False)
    answer = Column(Text)
    reference_answer = Column(Text)
    reason = Column(Text)
    basis = Column(String(24), nullable=False)
    mark = Column(String(120))


class MistakeKnowledgeLink(ChildOwned, Base):
    __tablename__ = "mistake_knowledge_links"
    __table_args__ = (
        UniqueConstraint("question_id", "concept_id", "point_id", name="uq_mistake_point"),
        Index("ix_mistake_concept", "family_id", "child_id", "concept_id", "question_id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    question_id = Column(
        String(36), ForeignKey("mistake_questions.id", ondelete="CASCADE"), nullable=False
    )
    concept_id = Column(String(36), nullable=False)
    point_id = Column(String(36), nullable=False, default="")
    name = Column(String(120), nullable=False)
    point_name = Column(String(120))
    target_json = Column(Text, nullable=False)


class MistakeSource(ChildOwned, Base):
    __tablename__ = "mistake_sources"
    __table_args__ = (
        UniqueConstraint("attempt_id", "media_id", "fragment_key", name="uq_mistake_fragment"),
        Index("ix_mistake_source", "family_id", "child_id", "attempt_id", "ordinal"),
        Index("ix_mistake_references", "family_id", "child_id", "submission_id", "media_id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    attempt_id = Column(
        String(36), ForeignKey("mistake_attempts.id", ondelete="CASCADE"), nullable=False
    )
    media_id = Column(String(36), nullable=False)
    submission_id = Column(String(36), nullable=False)
    fragment_key = Column(String(64), nullable=False)
    ordinal = Column(Integer, nullable=False)
    region_json = Column(String(400))


class MistakeSaveReceipt(ChildOwned, Base):
    __tablename__ = "mistake_save_receipts"
    __table_args__ = (
        UniqueConstraint("family_id", "child_id", "commit_key", name="uq_mistake_commit"),
        Index("ix_mistake_receipt_input", "family_id", "child_id", "input_id", "input_revision"),
        Index("ix_mistake_receipt_question", "family_id", "child_id", "question_id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    input_id = Column(String(36), nullable=False)
    input_revision = Column(Integer, nullable=False, default=1)
    actor_id = Column(String(36), nullable=False)
    commit_key = Column(String(64), nullable=False)
    payload_digest = Column(String(64), nullable=False)
    save_mode = Column(String(24), nullable=False)
    question_id = Column(String(36))
    result_json = Column(Text, nullable=False)


class MistakeLearningLink(ChildOwned, Base):
    __tablename__ = "mistake_learning_links"
    __table_args__ = (
        UniqueConstraint("attempt_id", "learning_commit_id", name="uq_mistake_learning"),
        UniqueConstraint(
            "family_id", "child_id", "attempt_id", "event_key", name="uq_mistake_learning_event"
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    attempt_id = Column(
        String(36), ForeignKey("mistake_attempts.id", ondelete="CASCADE"), nullable=False
    )
    learning_commit_id = Column(String(36), nullable=False)
    event_key = Column(String(64), nullable=False)


class MistakeInput(ChildOwned, Base):
    __tablename__ = "mistake_inputs"
    # Old installations have no version column. Legacy INSERT must not RETURNING it.
    __mapper_args__ = {"eager_defaults": False}
    __table_args__ = (
        Index("ix_mistake_input_scope", "family_id", "child_id", "phase", "created_at", "id"),
    )
    id = Column(
        String(36), ForeignKey("learning_submissions.id", ondelete="CASCADE"), primary_key=True
    )
    subject_id = Column(String(36), nullable=True)
    contract_version = deferred(Column(String(12), nullable=True, server_default=FetchedValue()))
    actor_id = Column(String(36), nullable=False)
    expected_count = Column(Integer, nullable=False)
    revision = Column(Integer, nullable=False, default=1)
    phase = Column(String(24), nullable=False, default="uploading")
    selection_json = Column(Text, nullable=False, default="{}")
    result_json = Column(Text, nullable=False, default="{}")
