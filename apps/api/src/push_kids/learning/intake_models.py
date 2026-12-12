"""Server-owned learning intent, decision slots and immutable segment receipts."""

from sqlalchemy import Column, ForeignKey, Index, Integer, String, Text, UniqueConstraint

from push_kids.persistence.models import Base, new_id
from push_kids.persistence.types import UTCDateTime
from push_kids.platform.time import utcnow


class EditedDraft(Base):
    """Only the most recent version. Removing a submission also removes its private edits."""

    __tablename__ = "learning_edited_drafts"
    __table_args__ = (
        UniqueConstraint("family_id", "child_id", "submission_id", name="uq_edited_draft_scope"),
    )
    submission_id = Column(
        String(36), ForeignKey("learning_submissions.id", ondelete="CASCADE"), primary_key=True
    )
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), nullable=False)
    actor_id = Column(String(36), nullable=False)
    source_version = Column(String(64), nullable=False)
    revision = Column(Integer, nullable=False)
    content_json = Column(Text, nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class LearningIntent(Base):
    __tablename__ = "learning_intents"
    __table_args__ = (
        UniqueConstraint("family_id", "child_id", "material_key", name="uq_intake_material"),
        Index("ix_intake_child_created", "family_id", "child_id", "created_at", "submission_id"),
    )
    submission_id = Column(
        String(36), ForeignKey("learning_submissions.id", ondelete="CASCADE"), primary_key=True
    )
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), nullable=False)
    actor_id = Column(String(36), nullable=False)
    save_mode = Column(String(20), nullable=False)
    input_revision = Column(Integer, nullable=False, default=1)
    input_digest = Column(String(64), nullable=False)
    material_key = Column(String(64), nullable=False)
    context_json = Column(Text, nullable=False)
    media_count = Column(Integer, nullable=False, default=0)
    event_nonce = Column(String(36))
    resolution_id = Column(String(36), nullable=False, default=new_id)
    expires_at = Column(UTCDateTime(), nullable=False)
    phase = Column(String(24), nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class LearningIntakeRequest(Base):
    """Several retry keys may resolve to the same already submitted material."""

    __tablename__ = "learning_intake_requests"
    __table_args__ = (
        UniqueConstraint("family_id", "command", "request_key", name="uq_intake_request"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    submission_id = Column(
        String(36),
        ForeignKey("learning_submissions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    command = Column(String(32), nullable=False)
    request_key = Column(String(100), nullable=False)
    fingerprint = Column(String(64), nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class ResolutionSlot(Base):
    __tablename__ = "learning_resolution_slots"
    __table_args__ = (
        UniqueConstraint(
            "family_id", "submission_id", "input_revision", "slot_key", name="uq_intake_slot"
        ),
        Index("ix_intake_slot_page", "family_id", "submission_id", "state", "ordinal"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    submission_id = Column(
        String(36), ForeignKey("learning_submissions.id", ondelete="CASCADE"), nullable=False
    )
    input_revision = Column(Integer, nullable=False)
    slot_key = Column(String(64), nullable=False)
    ordinal = Column(Integer, nullable=False)
    subject_id = Column(String(36))
    source_index = Column(Integer, nullable=False)
    state = Column(String(24), nullable=False)
    decision_json = Column(Text, nullable=False)
    commit_id = Column(String(36))


class LearningCommitReceipt(Base):
    __tablename__ = "learning_commit_receipts"
    __table_args__ = (
        UniqueConstraint(
            "family_id",
            "child_id",
            "submission_id",
            "input_revision",
            "segment_key",
            name="uq_learning_segment",
        ),
        Index("ix_learning_receipt_page", "family_id", "submission_id", "created_at", "id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), nullable=False)
    submission_id = Column(
        String(36), ForeignKey("learning_submissions.id", ondelete="CASCADE"), nullable=False
    )
    input_revision = Column(Integer, nullable=False)
    segment_key = Column(String(64), nullable=False)
    payload_digest = Column(String(64), nullable=False)
    actor_id = Column(String(36), nullable=False)
    save_mode = Column(String(20), nullable=False)
    new_count = Column(Integer, nullable=False)
    reused_count = Column(Integer, nullable=False)
    result_json = Column(Text, nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
