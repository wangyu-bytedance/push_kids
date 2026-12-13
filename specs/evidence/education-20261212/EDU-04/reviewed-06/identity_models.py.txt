"""Owned catalogue, observed scope and provenance for canonical knowledge."""

from sqlalchemy import (
    CHAR,
    Boolean,
    Column,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)

from push_kids.persistence.models import Base, new_id
from push_kids.persistence.types import UTCDateTime
from push_kids.platform.time import utcnow


class KnowledgeConceptDefinition(Base):
    __tablename__ = "knowledge_concept_definitions"
    __table_args__ = (
        UniqueConstraint(
            "scope_key", "subject_name", "definition_signature", name="uq_kconcept_signature"
        ),
        UniqueConstraint("scope_key", "subject_name", "concept_code", name="uq_kconcept_code"),
        Index("ix_kconcept_scope_kind", "scope_key", "subject_name", "target_kind", "id"),
        Index("ix_kconcept_scope_name", "scope_key", "subject_name", "name", "id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    scope_key = Column(String(80), nullable=False)
    family_id = Column(String(80))
    subject_name = Column(String(40), nullable=False)
    target_kind = Column(String(24), nullable=False)
    concept_code = Column(String(80), nullable=False)
    definition_signature = Column(String(64), nullable=False)
    structured_identity_json = Column(Text, nullable=False)
    name = Column(String(120), nullable=False)
    source_kind = Column(String(30), nullable=False)
    source_reference = Column(String(300), nullable=False)
    catalog_revision = Column(String(80), nullable=False)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class ConceptAlias(Base):
    __tablename__ = "knowledge_concept_aliases"
    __table_args__ = (
        UniqueConstraint("concept_id", "alias_signature", name="uq_kconcept_alias"),
        Index("ix_kalias_scope_subject", "scope_key", "subject_name", "alias_signature", "id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    scope_key = Column(String(80), nullable=False)
    subject_name = Column(String(40), nullable=False)
    concept_id = Column(
        String(36),
        ForeignKey("knowledge_concept_definitions.id", ondelete="CASCADE"),
        nullable=False,
    )
    alias = Column(String(140), nullable=False)
    alias_signature = Column(String(64), nullable=False)
    equivalence_kind = Column(String(24), nullable=False)
    reviewed = Column(Boolean, nullable=False, default=False)


class ExamPointDefinition(Base):
    __tablename__ = "knowledge_exam_point_definitions"
    __table_args__ = (
        UniqueConstraint("concept_id", "point_code", name="uq_kpoint_code"),
        Index("ix_kpoint_concept", "concept_id", "point_code", "id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    concept_id = Column(
        String(36),
        ForeignKey("knowledge_concept_definitions.id", ondelete="CASCADE"),
        nullable=False,
    )
    point_code = Column(String(80), nullable=False)
    name = Column(String(120), nullable=False)
    rule = Column(String(300), nullable=False)
    revision = Column(Integer, nullable=False, default=1)
    active = Column(Boolean, nullable=False, default=True)


class KnowledgeObservedPoint(Base):
    __tablename__ = "knowledge_observed_points"
    __table_args__ = (
        UniqueConstraint("knowledge_id", "point_id", name="uq_kobserved_point"),
        Index("ix_kobserved_scope", "family_id", "child_id", "knowledge_id", "point_id", "id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    knowledge_id = Column(
        String(36), ForeignKey("knowledge_items.id", ondelete="CASCADE"), nullable=False
    )
    point_id = Column(
        String(36),
        ForeignKey("knowledge_exam_point_definitions.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class KnowledgeObservedEvidence(Base):
    __tablename__ = "knowledge_observed_evidence"
    __table_args__ = (
        UniqueConstraint("occurrence_id", "point_id", "fragment_key", name="uq_kobserved_evidence"),
        Index("ix_kevidence_scope", "family_id", "child_id", "knowledge_id", "point_id", "id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    child_id = Column(String(36), ForeignKey("children.id", ondelete="CASCADE"), nullable=False)
    knowledge_id = Column(
        String(36), ForeignKey("knowledge_items.id", ondelete="CASCADE"), nullable=False
    )
    occurrence_id = Column(
        String(36), ForeignKey("knowledge_occurrences.id", ondelete="CASCADE"), nullable=False
    )
    point_id = Column(
        String(36),
        ForeignKey("knowledge_exam_point_definitions.id", ondelete="CASCADE"),
        nullable=False,
    )
    fragment_key = Column(String(80), nullable=False)
    source = Column(String(20), nullable=False)
    image_index = Column(Integer)
    detail = Column(String(300), nullable=False)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)


class LegacyExamPointLink(Base):
    __tablename__ = "knowledge_legacy_exam_point_links"
    __table_args__ = (
        UniqueConstraint(
            "family_id", "legacy_material_id", "legacy_point_key", name="uq_klegacy_point"
        ),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    family_id = Column(String(80), nullable=False)
    legacy_material_id = Column(
        String(36), ForeignKey("knowledge_review_materials.id", ondelete="CASCADE"), nullable=False
    )
    legacy_point_key = Column(String(80), nullable=False)
    point_id = Column(
        String(36),
        ForeignKey("knowledge_exam_point_definitions.id", ondelete="CASCADE"),
        nullable=False,
    )
    reviewed = Column(Boolean, nullable=False, default=False)


class DefinitionMap(Base):
    """Reviewed semantic mappings only. The original definition signature stays immutable."""

    __tablename__ = "edu_definition_map"
    __table_args__ = (
        UniqueConstraint(
            "scope_key",
            "subject_name",
            "signature_version",
            "semantic_key",
            name="uq_edu_definition_map_key",
        ),
        Index("ix_edu_definition_map_concept", "scope_key", "subject_name", "concept_id"),
    )
    id = Column(String(36), primary_key=True, default=new_id)
    created_at = Column(UTCDateTime(), nullable=False, default=utcnow)
    scope_key = Column(String(80), nullable=False)
    subject_name = Column(String(40), nullable=False)
    signature_version = Column(Integer, nullable=False)
    semantic_key = Column(CHAR(64), nullable=False)
    concept_id = Column(
        String(36),
        ForeignKey("knowledge_concept_definitions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    original_signature = Column(CHAR(64), nullable=False)
    reviewed = Column(Boolean, nullable=False)
