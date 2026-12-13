"""Immutable content revisions and ordered indexes owned by knowledge."""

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
class _ScopedRow:
    id: Mapped[str] = Column(String(36), primary_key=True, default=new_id)
    family_id: Mapped[str] = Column(String(80), nullable=False)
    child_id: Mapped[str] = Column(
        String(36), ForeignKey("children.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = Column(UTCDateTime(), nullable=False, default=utcnow)


def _reference(key: str, table: str, *, delete: str = "RESTRICT") -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        [*_SCOPE, key], [f"{table}.{column}" for column in (*_SCOPE, "id")], ondelete=delete
    )


class ContentRevision(_ScopedRow, Base):
    __tablename__ = "edu_contents"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_contents_scope"),
        Index("ix_edu_contents_kind", *_SCOPE, "kind", "revision", "id"),
    )
    revision: Mapped[int] = Column(Integer, nullable=False)
    kind: Mapped[str] = Column(String(16), nullable=False)
    template_version: Mapped[int] = Column(Integer, nullable=False)
    digest: Mapped[str] = Column(CHAR(64), nullable=False)
    part_count: Mapped[int] = Column(Integer, nullable=False)


class ContentPart(_ScopedRow, Base):
    __tablename__ = "edu_content_parts"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_content_parts_scope"),
        _reference("content_id", "edu_contents", delete="CASCADE"),
        UniqueConstraint(*_SCOPE, "content_id", "part", name="uq_edu_content_parts_number"),
    )
    content_id: Mapped[str] = Column(String(36), nullable=False)
    part: Mapped[int] = Column(Integer, nullable=False)
    value: Mapped[str] = Column(Text, nullable=False)


class KnowledgeList(_ScopedRow, Base):
    __tablename__ = "edu_lists"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_lists_scope"),
        UniqueConstraint(*_SCOPE, "subject_id", "group_digest", name="uq_edu_lists_group"),
        Index("ix_edu_lists_subject", *_SCOPE, "subject_id", "id"),
    )
    subject_id: Mapped[str] = Column(
        String(36), ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    group_digest: Mapped[str] = Column(CHAR(64), nullable=False)
    book: Mapped[str] = Column(Text, nullable=False)
    kind: Mapped[str] = Column(String(16), nullable=False)
    unit = Column(String(80))
    theme = Column(String(80))
    next_order: Mapped[int] = Column(Integer, nullable=False)
    revision: Mapped[int] = Column(Integer, nullable=False)


class ListMember(_ScopedRow, Base):
    __tablename__ = "edu_list_members"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_list_members_scope"),
        _reference("list_id", "edu_lists"),
        UniqueConstraint(*_SCOPE, "list_id", "knowledge_id", name="uq_edu_list_members_item"),
        UniqueConstraint(*_SCOPE, "list_id", "first_order", name="uq_edu_list_members_order"),
        Index("ix_edu_list_members_page", *_SCOPE, "list_id", "active", "first_order", "id"),
        Index("ix_edu_list_members_knowledge", *_SCOPE, "knowledge_id"),
    )
    list_id: Mapped[str] = Column(String(36), nullable=False)
    knowledge_id: Mapped[str] = Column(
        String(36),
        ForeignKey("knowledge_items.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    first_order: Mapped[int] = Column(Integer, nullable=False)
    active: Mapped[bool] = Column(Boolean, nullable=False)


class ListOccurrence(_ScopedRow, Base):
    __tablename__ = "edu_list_occurrences"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_list_occurrences_scope"),
        _reference("member_id", "edu_list_members"),
        _reference("content_id", "edu_contents"),
        UniqueConstraint(
            *_SCOPE, "member_id", "occurrence_id", name="uq_edu_list_occurrences_event"
        ),
        Index("ix_edu_list_occurrences_member", *_SCOPE, "occurrence_id", "member_id"),
        Index("ix_edu_list_occurrences_content", *_SCOPE, "content_id"),
    )
    member_id: Mapped[str] = Column(String(36), nullable=False)
    occurrence_id: Mapped[str] = Column(
        String(36),
        ForeignKey("knowledge_occurrences.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    content_id: Mapped[str] = Column(String(36), nullable=False)
