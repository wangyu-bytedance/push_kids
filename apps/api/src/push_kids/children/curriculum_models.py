from sqlalchemy import Column, ForeignKey, Index, Integer, String, Text, UniqueConstraint

from push_kids.persistence.models import Base, new_id
from push_kids.persistence.types import UTCDateTime
from push_kids.platform.time import utcnow


class CurriculumPreference(Base):
    __tablename__ = "curriculum_preferences"
    __table_args__ = (
        UniqueConstraint("family_id", "child_id", "subject_id", name="uq_curriculum_scope_subject"),
        Index("ix_curriculum_scope_subject", "family_id", "child_id", "subject_id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    publisher = Column(String(80), nullable=True)
    edition = Column(String(80), nullable=True)
    starting_grade = Column(String(20), nullable=True)
    grade = Column(String(20), nullable=True)
    volume = Column(String(30), nullable=True)
    term = Column(String(50), nullable=True)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class CurriculumPreferenceRequest(Base):
    __tablename__ = "curriculum_preference_requests"
    __table_args__ = (
        UniqueConstraint("family_id", "child_id", "key_hash", name="uq_curriculum_request"),
        Index("ix_curriculum_request_scope", "family_id", "child_id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    key_hash = Column(String(64), nullable=False)
    payload_digest = Column(String(64), nullable=False)
    result_revision = Column(Integer, nullable=False)
    response_json = Column(Text, nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
