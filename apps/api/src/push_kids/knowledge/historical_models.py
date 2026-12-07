"""Transactional recovery journal for a single approved historical batch."""

from sqlalchemy import Column, ForeignKey, Index, String, Text
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped

from push_kids.persistence.models import Base


class HistoricalReviewBatch(Base):
    __tablename__ = "historical_review_batches"
    __table_args__ = (Index("ix_historical_review_batch_scope", "family_id", "child_id", "id"),)

    id = Column(String(64), primary_key=True)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    state = Column(String(20), nullable=False)
    rollback_json: Mapped[str] = Column(
        Text().with_variant(mysql.MEDIUMTEXT(), "mysql"), nullable=False
    )
