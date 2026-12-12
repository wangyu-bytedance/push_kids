"""Restricted SQL read contract for records authorized by mistake source links."""

from sqlalchemy import select

from push_kids.persistence.models import KnowledgeOccurrence, LearningRecord
from push_kids.planning.effective_reviews import has_effective_review


def record_has_effective_review(family: str, child: str, record_id):
    occurrence = (
        select(KnowledgeOccurrence.id)
        .where(
            KnowledgeOccurrence.family_id == family,
            KnowledgeOccurrence.learning_record_id == LearningRecord.id,
            has_effective_review(family, child, KnowledgeOccurrence.knowledge_item_id),
        )
        .correlate_except(KnowledgeOccurrence)
        .exists()
    )
    return (
        select(LearningRecord.id)
        .where(
            LearningRecord.id == record_id,
            LearningRecord.family_id == family,
            LearningRecord.child_id == child,
            occurrence,
        )
        .correlate_except(LearningRecord)
        .exists()
    )
