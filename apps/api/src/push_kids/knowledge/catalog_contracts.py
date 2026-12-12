"""Validated contracts shared by catalogue resolution and learning commits."""

from __future__ import annotations

from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

TargetKind = Literal["hanzi", "word", "sentence", "math", "concept"]


class CatalogueValue(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class KnowledgeScope(CatalogueValue):
    family_id: str = Field(min_length=1, max_length=80)
    child_id: str = Field(min_length=1, max_length=36)
    subject_id: str = Field(min_length=1, max_length=36)
    subject_name: str = Field(min_length=1, max_length=40)


class EvidenceFragment(CatalogueValue):
    key: str = Field(min_length=1, max_length=80)
    detail: str = Field(min_length=1, max_length=300)
    source: Literal["image", "parent_text"]
    image_index: int | None = Field(default=None, ge=1, le=9)


class IdentityTarget(CatalogueValue):
    kind: TargetKind
    structured_identity: dict[str, str] = Field(max_length=8)
    evidence: tuple[EvidenceFragment, ...] = Field(min_length=1, max_length=20)
    source_index: int = Field(default=0, ge=0, le=19)


class PointDefinition(CatalogueValue):
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=120)
    rule: str = Field(min_length=1, max_length=300)


class CanonicalDefinition(CatalogueValue):
    scope_key: str = Field(min_length=1, max_length=80)
    family_id: str | None = Field(default=None, max_length=80)
    subject_name: str = Field(min_length=1, max_length=40)
    kind: TargetKind
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=120)
    structured_identity: dict[str, str] = Field(max_length=8)
    source_kind: Literal["controlled_rule", "parent_private"]
    source_reference: str = Field(min_length=1, max_length=300)
    revision: str = Field(min_length=1, max_length=80)


class ResolvedTarget(CatalogueValue):
    source_index: int = Field(ge=0, le=19)
    target_slot: str = Field(min_length=1, max_length=80)
    identity_key: str = Field(min_length=1, max_length=120)
    definition: CanonicalDefinition
    points: tuple[PointDefinition, ...] = Field(max_length=20)
    evidence: tuple[EvidenceFragment, ...] = Field(min_length=1, max_length=20)
    point_evidence: dict[str, tuple[str, ...]] = Field(default_factory=dict, max_length=20)


class UnresolvedTarget(CatalogueValue):
    source_index: int = Field(ge=0, le=19)
    reason: Literal[
        "missing_evidence", "unregistered_identity", "ambiguous_identity", "target_limit"
    ]
    candidate_ids: tuple[str, ...] = Field(default=(), max_length=20)


class ResolutionBatch(CatalogueValue):
    ready: tuple[ResolvedTarget, ...] = Field(default=(), max_length=20)
    unresolved: tuple[UnresolvedTarget, ...] = Field(default=(), max_length=20)
    remaining_count: int = Field(default=0, ge=0)
    catalog_revision: str = "CANONICAL-CATALOG-20261212-01"


class EvidenceValue(Protocol):
    source: str
    image_index: int | None
    detail: str


class ProposalPoint(Protocol):
    name: str
    category: str
    direct_evidence: list
    subject_name: str | None
