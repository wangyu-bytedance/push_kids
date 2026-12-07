from sqlalchemy import Boolean, Column, ForeignKey, Index, Integer, String, Text, UniqueConstraint

from push_kids.persistence.models import Base, new_id
from push_kids.persistence.types import UTCDateTime
from push_kids.platform.time import utcnow


class ReviewMaterial(Base):
    __tablename__ = "knowledge_review_materials"
    __table_args__ = (
        UniqueConstraint("family_id", "child_id", "source_key", name="uq_kreview_source"),
        Index("ix_kreview_submission", "family_id", "submission_id", "source_key"),
        Index("ix_kreview_knowledge", "family_id", "child_id", "knowledge_id", "created_at", "id"),
        Index("ix_kreview_claim", "status", "available_at", "id"),
        Index("ix_kreview_lease", "status", "lease_until", "id"),
    )

    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    submission_id = Column(String(36), ForeignKey("learning_submissions.id", ondelete="CASCADE"))
    knowledge_id = Column(String(36), ForeignKey("knowledge_items.id", ondelete="CASCADE"))
    source_key = Column(String(180), nullable=False)
    knowledge_index = Column(Integer)
    review_id = Column(String(36))
    review_key = Column(String(48))
    name = Column(String(120), nullable=False)
    subject_name = Column(String(40), nullable=False)
    rules_json = Column(Text, nullable=False, default="[]")
    exam_points_json = Column(Text, nullable=False, default="[]")
    checked_points_json = Column(Text, nullable=False, default="[]")
    points_prepared = Column(Boolean, nullable=False, default=False)
    revision = Column(Integer, nullable=False, default=1)
    edit_version = Column(Integer, nullable=False, default=1)
    status = Column(String(24), nullable=False, default="queued")
    attempts = Column(Integer, nullable=False, default=0)
    explicit_retries = Column(Integer, nullable=False, default=0)
    lease_token = Column(String(36))
    lease_until = Column(UTCDateTime())
    available_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    error_code = Column(String(40))
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class ReviewQuestion(Base):
    __tablename__ = "knowledge_review_questions"
    __table_args__ = (
        UniqueConstraint("material_id", "exam_point_id", "ordinal", name="uq_kquestion_ordinal"),
        Index("ix_kquestion_material", "family_id", "child_id", "material_id", "id"),
        Index("ix_kquestion_point", "family_id", "child_id", "exam_point_key", "material_id"),
        Index("ix_kquestion_topic", "family_id", "child_id", "knowledge_id", "id"),
        Index(
            "ix_kquestion_topic_label",
            "family_id",
            "child_id",
            "knowledge_id",
            "exam_point_label",
            "id",
        ),
    )

    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), nullable=False)
    material_id = Column(
        String(36), ForeignKey("knowledge_review_materials.id", ondelete="CASCADE"), nullable=False
    )
    knowledge_id = Column(String(36), ForeignKey("knowledge_items.id", ondelete="CASCADE"))
    exam_point_id = Column(String(36), nullable=False)
    exam_point_key = Column(String(64), nullable=False)
    exam_point_label = Column(String(100), nullable=False)
    ordinal = Column(Integer, nullable=False)
    prompt = Column(String(240), nullable=False)
    answer = Column(String(120), nullable=False)
    explanation = Column(String(240), nullable=False)
