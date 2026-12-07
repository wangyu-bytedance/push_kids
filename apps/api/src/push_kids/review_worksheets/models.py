from sqlalchemy import Column, Date, ForeignKey, Index, Integer, String, UniqueConstraint

from push_kids.persistence.models import Base, new_id
from push_kids.persistence.types import UTCDateTime
from push_kids.platform.time import utcnow


class ReviewWorksheet(Base):
    __tablename__ = "review_worksheets"
    __table_args__ = (
        UniqueConstraint("family_id", "child_id", "plan_date", name="uq_worksheet_scope_day"),
        Index("ix_worksheet_claim", "state", "available_at", "id"),
        Index("ix_worksheet_lease", "state", "lease_until", "id"),
        Index("ix_worksheet_expiry", "plan_date", "id"),
    )

    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id"), nullable=False)
    plan_id = Column(String(36), ForeignKey("daily_review_plans.id"), nullable=False)
    plan_date = Column(Date, nullable=False)
    state = Column(String(20), nullable=False, default="queued")
    attempts = Column(Integer, nullable=False, default=0)
    explicit_retries = Column(Integer, nullable=False, default=0)
    failed_attempt = Column(Integer, nullable=True)
    lease_token = Column(String(36), nullable=True)
    lease_until = Column(UTCDateTime(), nullable=True)
    available_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    search_status = Column(String(20), nullable=False, default="not_requested")
    safe_error_code = Column(String(40), nullable=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    updated_at = Column(UTCDateTime(), nullable=False, default=utcnow, onupdate=utcnow)


class ReviewWorksheetQuestion(Base):
    __tablename__ = "review_worksheet_questions"
    __table_args__ = (
        UniqueConstraint("worksheet_id", "ordinal", name="uq_worksheet_question_ordinal"),
        UniqueConstraint("worksheet_id", "plan_item_id", name="uq_worksheet_plan_item"),
        Index("ix_worksheet_questions_scope", "family_id", "child_id", "worksheet_id", "ordinal"),
    )

    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), nullable=False)
    worksheet_id = Column(
        String(36), ForeignKey("review_worksheets.id", ondelete="CASCADE"), nullable=False
    )
    plan_item_id = Column(
        String(36), ForeignKey("daily_review_plan_items.id", ondelete="CASCADE"), nullable=False
    )
    ordinal = Column(Integer, nullable=False)
    kind = Column(String(20), nullable=True)
    prompt = Column(String(240), nullable=True)
    answer = Column(String(120), nullable=True)
    explanation = Column(String(240), nullable=True)
    source_title = Column(String(120), nullable=True)
    source_domain = Column(String(253), nullable=True)
    source_url = Column(String(2048), nullable=True)


class BankWorksheetPick(Base):
    __tablename__ = "review_worksheet_bank_picks"
    __table_args__ = (
        UniqueConstraint(
            "family_id", "child_id", "plan_date", "knowledge_id", name="uq_bank_day_topic"
        ),
        Index("ix_bank_picks_history", "family_id", "child_id", "knowledge_id", "plan_date", "id"),
        Index("ix_bank_picks_expiry", "plan_date", "id"),
    )

    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    plan_id = Column(
        String(36), ForeignKey("daily_review_plans.id", ondelete="CASCADE"), nullable=False
    )
    plan_item_id = Column(
        String(36), ForeignKey("daily_review_plan_items.id", ondelete="CASCADE"), nullable=False
    )
    knowledge_id = Column(
        String(36), ForeignKey("knowledge_items.id", ondelete="CASCADE"), nullable=False
    )
    question_id = Column(
        String(36), ForeignKey("knowledge_review_questions.id", ondelete="CASCADE"), nullable=False
    )
    plan_date = Column(Date, nullable=False)
    ordinal = Column(Integer, nullable=False)
