from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import delete, select, union_all
from sqlalchemy.orm import Session

from push_kids.knowledge.review_queries import BankQuestion, bank_questions_by_id, sample_candidates
from push_kids.planning.worksheet_projection import WorksheetPlanItem, selected_worksheet_items
from push_kids.review_worksheets.models import BankWorksheetPick

RETENTION_DAYS = 90
MAX_QUESTIONS = 6
ROTATION_LOOKBACK = 8


def _rotation_history(
    db: Session, family_id: str, child_id: str, day: date, knowledge_ids: list[str]
) -> dict[str, list[tuple[str, str]]]:
    result: dict[str, list[tuple[str, str]]] = {key: [] for key in knowledge_ids}
    if not result:
        return result
    prefixes = [
        select(
            BankWorksheetPick.knowledge_id,
            BankWorksheetPick.question_id,
            BankWorksheetPick.plan_date,
        )
        .where(
            BankWorksheetPick.family_id == family_id,
            BankWorksheetPick.child_id == child_id,
            BankWorksheetPick.knowledge_id == knowledge_id,
            BankWorksheetPick.plan_date < day,
            BankWorksheetPick.plan_date >= day - timedelta(days=RETENTION_DAYS),
        )
        .order_by(BankWorksheetPick.plan_date.desc(), BankWorksheetPick.id.desc())
        .limit(ROTATION_LOOKBACK)
        .subquery()
        for knowledge_id in result
    ]
    history = union_all(
        *(
            select(prefix.c.knowledge_id, prefix.c.question_id, prefix.c.plan_date)
            for prefix in prefixes
        )
    ).subquery()
    rows = db.execute(
        select(history.c.knowledge_id, history.c.question_id).order_by(history.c.plan_date.desc())
    ).all()
    questions = bank_questions_by_id(db, family_id, child_id, [row.question_id for row in rows])
    for knowledge_id, question_id in rows:
        question = questions.get(question_id)
        if question and question.knowledge_id == knowledge_id:
            result[knowledge_id].append((question.id, question.exam_point_label))
    return result


def snapshot(
    db: Session,
    family_id: str,
    child_id: str,
    day: date,
    plan_id: str,
    *,
    include_questions: bool,
) -> dict:
    valid = selected_worksheet_items(db, family_id, child_id, plan_id, day, current=True)
    by_plan_item = {item.id: item for item in valid}
    saved: list[tuple[BankWorksheetPick, WorksheetPlanItem, BankQuestion]] = []
    rows = list(
        db.scalars(
            select(BankWorksheetPick)
            .where(
                BankWorksheetPick.family_id == family_id,
                BankWorksheetPick.child_id == child_id,
                BankWorksheetPick.plan_date == day,
            )
            .order_by(BankWorksheetPick.ordinal, BankWorksheetPick.id)
            .limit(MAX_QUESTIONS + 1)
            .with_for_update()
        )
    )
    questions = bank_questions_by_id(
        db, family_id, child_id, [str(pick.question_id) for pick in rows]
    )
    for pick in rows:
        item = by_plan_item.get(str(pick.plan_item_id))
        question = questions.get(str(pick.question_id))
        if (
            item is None
            or pick.plan_id != plan_id
            or item.knowledge_id != pick.knowledge_id
            or question is None
            or pick.knowledge_id != question.knowledge_id
        ):
            db.delete(pick)
        else:
            saved.append((pick, item, question))
    db.flush()
    if len(saved) < MAX_QUESTIONS:
        covered_topics = {item.knowledge_id for _, item, _ in saved}
        covered_subjects = {item.subject_id for _, item, _ in saved}
        remaining = [item for item in valid if item.knowledge_id not in covered_topics]
        candidates = sample_candidates(
            db,
            family_id,
            child_id,
            day,
            _rotation_history(
                db, family_id, child_id, day, [item.knowledge_id for item in remaining]
            ),
        )
        available = [item for item in remaining if item.knowledge_id in candidates]
        subject_first = []
        fallback = []
        for item in available:
            if item.subject_id in covered_subjects:
                fallback.append(item)
            else:
                subject_first.append(item)
                covered_subjects.add(item.subject_id)
        ordinal = max((int(pick.ordinal or 0) for pick, _, _ in saved), default=-1)
        for item in [*subject_first, *fallback]:
            if len(saved) >= MAX_QUESTIONS:
                break
            if item.knowledge_id in covered_topics:
                continue
            covered_topics.add(item.knowledge_id)
            ordinal += 1
            question = candidates[item.knowledge_id]
            pick = BankWorksheetPick(
                family_id=family_id,
                child_id=child_id,
                plan_id=plan_id,
                plan_item_id=item.id,
                knowledge_id=item.knowledge_id,
                question_id=question.id,
                plan_date=day,
                ordinal=ordinal,
            )
            db.add(pick)
            saved.append((pick, item, question))
    db.flush()
    return {
        "day": day.isoformat(),
        "plan_id": plan_id,
        "state": "succeeded" if saved else "empty",
        "question_count": len(saved),
        "eligible_count": len(valid),
        "available_retry": False,
        "failed_attempt": None,
        "search_status": "not_requested",
        "questions": [
            {
                "id": pick.id,
                "subject_name": item.subject_name,
                "knowledge_name": item.knowledge_name,
                "kind": "practice",
                "exam_point_label": question.exam_point_label,
                "prompt": question.prompt,
                "answer": question.answer,
                "explanation": question.explanation,
                "source": None,
            }
            for pick, item, question in saved
        ]
        if include_questions
        else [],
    }


def sweep_expired(db: Session, day: date) -> int:
    ids = list(
        db.scalars(
            select(BankWorksheetPick.id)
            .where(BankWorksheetPick.plan_date < day - timedelta(days=RETENTION_DAYS))
            .order_by(BankWorksheetPick.plan_date, BankWorksheetPick.id)
            .limit(100)
        )
    )
    if ids:
        db.execute(delete(BankWorksheetPick).where(BankWorksheetPick.id.in_(ids)))
        db.commit()
    return len(ids)
