"""Read contract for effective schedules, including arrangements on future days."""

from sqlalchemy import select

from push_kids.persistence.models import KnowledgeItem, ReviewItem, Subject
from push_kids.planning.eligibility import scheduling_eligible


def has_effective_review(family: str, child: str, knowledge_id):
    """Only scheduling qualification matters; daily selection and budgets do not."""
    return (
        select(ReviewItem.id)
        .join(KnowledgeItem, KnowledgeItem.id == ReviewItem.knowledge_item_id)
        .join(Subject, Subject.id == KnowledgeItem.subject_id)
        .where(
            ReviewItem.family_id == family,
            ReviewItem.child_id == child,
            ReviewItem.active.is_(True),
            ReviewItem.knowledge_item_id == knowledge_id,
            KnowledgeItem.family_id == family,
            KnowledgeItem.child_id == child,
            scheduling_eligible(),
            Subject.family_id == family,
            Subject.child_id == child,
            Subject.kind == "learning",
            Subject.active.is_(True),
        )
        .correlate_except(ReviewItem, KnowledgeItem, Subject)
        .exists()
    )
