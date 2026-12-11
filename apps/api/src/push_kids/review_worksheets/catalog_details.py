"""Worksheet-owned guard for the approved catalog content maintenance."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.review_worksheets.models import BankWorksheetPick


def guard_selected_questions(
    db: Session, family_id: str, child_id: str, question_ids: set[str]
) -> None:
    """Caller holds the child lock; keep every already selected question stable."""
    if not question_ids:
        return
    if len(question_ids) > 3024:
        raise ValueError("catalog_detail_selection_cap")
    selected = db.scalar(
        select(BankWorksheetPick.id)
        .where(
            BankWorksheetPick.family_id == family_id,
            BankWorksheetPick.child_id == child_id,
            BankWorksheetPick.question_id.in_(question_ids),
        )
        .limit(1)
        .with_for_update()
    )
    if selected is not None:
        raise ValueError("catalog_detail_selected_question")
