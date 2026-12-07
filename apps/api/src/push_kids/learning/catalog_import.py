"""Transaction-neutral registration of the approved, clean 126-item catalog.

This maintenance contract deliberately preserves the approved names rather than
applying ordinary intake identity merging. The caller owns deletion, release
dates, the transaction and the final maintenance unfreeze.
"""

from collections import Counter
from datetime import datetime
from typing import Annotated, TypedDict
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.agent_processing.catalog_coverage import suspend_catalog_coverage
from push_kids.agent_processing.contracts import AnalysisProposal
from push_kids.agent_processing.history_search import add_search_terms
from push_kids.children.service import ChildrenService
from push_kids.knowledge.catalog_materials import hold_catalog_material
from push_kids.knowledge.learning_context import record_confirmation
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.knowledge.review_materials import enqueue_historical
from push_kids.persistence.models import (
    Child,
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    ReviewItem,
    Subject,
)
from push_kids.planning.catalog_history import create_catalog_review
from push_kids.platform.time import local_date

Rule = Annotated[str, Field(min_length=1, max_length=300)]
COUNTS = {"语文": 52, "数学": 19, "英语": 55}


class ConfirmedCatalogTarget(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    code: str = Field(pattern=r"^[AB][0-9]{2}$")
    name: str = Field(min_length=1, max_length=120)
    subject_id: str = Field(min_length=1, max_length=36)
    rules: list[Rule] = Field(min_length=1, max_length=8)

    @field_validator("name", "rules")
    @classmethod
    def exact_nonblank_text(cls, value):
        values = value if isinstance(value, list) else [value]
        if any(not item.strip() or item != item.strip() for item in values):
            raise ValueError("catalog_text_must_be_nonblank_and_trimmed")
        if isinstance(value, list) and len(set(value)) != len(value):
            raise ValueError("catalog_rules_must_be_unique")
        return value


class CatalogBinding(TypedDict):
    knowledge_id: str
    review_id: str
    submission_id: str
    record_id: str


CatalogTargets = Annotated[list[ConfirmedCatalogTarget], Field(min_length=126, max_length=126)]


def import_confirmed_catalog(
    db: Session,
    family_id: str,
    child_id: str,
    targets: list[dict],
    confirmed_at: datetime,
    batch_digest: str,
) -> dict[str, CatalogBinding]:
    """Register only a clean, maintenance-frozen child; never commit or unfreeze.

    Input contains no historical IDs, images or provenance. The valid minimal
    proposals describe the registration; occurrences carry its complete formal
    history, and knowledge-bound materials carry every approved rule.
    """
    parsed = TypeAdapter(CatalogTargets).validate_python(targets)
    if confirmed_at.tzinfo is None or confirmed_at.utcoffset() is None:
        raise ValueError("catalog_confirmation_requires_timezone")
    if len(batch_digest) != 64 or any(c not in "0123456789abcdef" for c in batch_digest):
        raise ValueError("catalog_digest_invalid")
    if len({item.code for item in parsed}) != 126:
        raise ValueError("catalog_codes_must_be_unique")
    identities = {(item.subject_id, normalize_knowledge_name(item.name)) for item in parsed}
    if len(identities) != 126 or any(not identity[1] for identity in identities):
        raise ValueError("catalog_names_must_have_unique_identities")
    child = db.scalar(
        select(Child)
        .where(Child.family_id == family_id, Child.id == child_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if child is None or not child.active or not child.deleting:
        raise ValueError("catalog_child_must_be_active_and_maintenance_frozen")
    subject_ids = {item.subject_id for item in parsed}
    subjects = {
        str(item.id): item
        for item in db.scalars(
            select(Subject)
            .where(
                Subject.family_id == family_id,
                Subject.child_id == child_id,
                Subject.id.in_(subject_ids),
                Subject.active.is_(True),
                Subject.kind == "learning",
            )
            .limit(4)
        )
    }
    if len(subjects) != 3 or set(subjects) != subject_ids:
        raise ValueError("catalog_requires_three_scoped_subjects")
    if Counter(str(subjects[item.subject_id].name) for item in parsed) != COUNTS:
        raise ValueError("catalog_subject_counts_invalid")
    for model in (KnowledgeItem, LearningSubmission, LearningRecord, ReviewItem):
        if db.scalar(
            select(model.id)
            .where(model.family_id == family_id, model.child_id == child_id)
            .limit(1)
        ):
            raise ValueError("catalog_import_requires_empty_learning_scope")

    result: dict[str, CatalogBinding] = {}
    for subject_id, subject in subjects.items():
        summary = f"家长确认目录重建：{subject.name}"
        submission = LearningSubmission(
            id=str(uuid4()),
            family_id=family_id,
            child_id=child_id,
            occurred_at=confirmed_at,
            created_at=confirmed_at,
            updated_at=confirmed_at,
            confirmed_at=confirmed_at,
            input_text=summary,
            source="manual",
            state="confirmed",
            proposal_json=AnalysisProposal(
                summary=summary, subject_name=str(subject.name), source="目录重建"
            ).model_dump_json(),
        )
        db.add(submission)
        db.flush()
        record = LearningRecord(
            id=str(uuid4()),
            family_id=family_id,
            child_id=child_id,
            subject_id=subject_id,
            submission_id=submission.id,
            summary=summary,
            source="目录重建",
            occurred_at=confirmed_at,
            created_at=confirmed_at,
        )
        db.add(record)
        db.flush()
        for target in (item for item in parsed if item.subject_id == subject_id):
            knowledge = KnowledgeItem(
                id=str(uuid4()),
                family_id=family_id,
                child_id=child_id,
                subject_id=subject_id,
                name=target.name,
                normalized_name=normalize_knowledge_name(target.name),
                category="知识点",
                review_method="口头回顾",
                estimated_minutes=5,
                evidence_json="[]",
                review_status="normal",
                created_at=confirmed_at,
            )
            db.add(knowledge)
            db.flush()
            db.add(
                KnowledgeOccurrence(
                    family_id=family_id,
                    knowledge_item_id=knowledge.id,
                    learning_record_id=record.id,
                    occurred_at=confirmed_at,
                    created_at=confirmed_at,
                )
            )
            add_search_terms(db, knowledge)
            review = create_catalog_review(
                db, knowledge, local_date(confirmed_at), source_submission_id=str(submission.id)
            )
            material = enqueue_historical(
                db, knowledge, target.rules, f"catalog-reset:{batch_digest}"
            )
            hold_catalog_material(material)
            db.flush()
            result[target.code] = {
                "knowledge_id": str(knowledge.id),
                "review_id": str(review.id),
                "submission_id": str(submission.id),
                "record_id": str(record.id),
            }
    suspend_catalog_coverage(
        db,
        family_id,
        child_id,
        {value["knowledge_id"] for value in result.values()},
        reason="parent_catalog_fixed",
        suspended_at=confirmed_at,
    )
    record_confirmation(db, family_id, child_id, new_knowledge=True)
    ChildrenService.invalidate_review_inventory(db, family_id, child_id)
    db.flush()
    return result
