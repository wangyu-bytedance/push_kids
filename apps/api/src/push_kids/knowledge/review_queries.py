from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from uuid import UUID

from sqlalchemy import literal, select, union_all
from sqlalchemy.orm import Session

from push_kids.knowledge.review_materials import (
    MAX_RETRIES,
    VISIBLE_STATES,
    enabled,
    points_for,
    reset_job,
    rules_for,
)
from push_kids.knowledge.review_models import ReviewMaterial, ReviewQuestion
from push_kids.persistence.models import Child, KnowledgeItem, LearningSubmission, Subject
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import ConflictError, NotFoundError


@dataclass(frozen=True)
class BankQuestion:
    id: str
    knowledge_id: str
    exam_point_label: str
    prompt: str
    answer: str
    explanation: str


def _bank_question(knowledge_id: str, question: ReviewQuestion) -> BankQuestion:
    return BankQuestion(
        str(question.id),
        knowledge_id,
        str(question.exam_point_label),
        str(question.prompt),
        str(question.answer),
        str(question.explanation),
    )


def knowledge_scope(db: Session, family_id: str, knowledge_id: str):
    if not enabled(db):
        raise NotFoundError("复习资料未启用")
    row = db.execute(
        select(KnowledgeItem, Child, Subject.name)
        .join(Child, (Child.id == KnowledgeItem.child_id) & (Child.family_id == family_id))
        .join(
            Subject,
            (Subject.id == KnowledgeItem.subject_id)
            & (Subject.family_id == family_id)
            & (Subject.child_id == Child.id),
        )
        .where(
            KnowledgeItem.family_id == family_id,
            KnowledgeItem.id == knowledge_id,
            Child.deleting.is_(False),
        )
    ).one_or_none()
    if row is None:
        raise NotFoundError("知识点不存在")
    item, child, subject = row
    if item.review_status == "superseded":
        if item.superseded_by_knowledge_id is None:
            raise NotFoundError("知识点不存在")
        replacement = db.execute(
            select(KnowledgeItem, Subject.name)
            .join(
                Subject,
                (Subject.id == KnowledgeItem.subject_id)
                & (Subject.family_id == family_id)
                & (Subject.child_id == child.id),
            )
            .where(
                KnowledgeItem.id == item.superseded_by_knowledge_id,
                KnowledgeItem.family_id == family_id,
                KnowledgeItem.child_id == child.id,
                KnowledgeItem.review_status != "superseded",
            )
        ).one_or_none()
        if replacement is None:
            raise NotFoundError("知识点不存在")
        item, subject = replacement
    return item, child, subject


def material_scope(db: Session, family_id: str, material_id: str, *, lock=False):
    if not enabled(db):
        raise NotFoundError("复习资料未启用")
    query = (
        select(ReviewMaterial, Child, LearningSubmission.state)
        .join(
            Child,
            (Child.id == ReviewMaterial.child_id) & (Child.family_id == family_id),
        )
        .outerjoin(
            LearningSubmission,
            (LearningSubmission.id == ReviewMaterial.submission_id)
            & (LearningSubmission.family_id == family_id)
            & (LearningSubmission.child_id == Child.id),
        )
        .where(
            ReviewMaterial.family_id == family_id,
            ReviewMaterial.id == material_id,
            Child.deleting.is_(False),
        )
    )
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    row = db.execute(query).one_or_none()
    if row is None:
        raise NotFoundError("复习资料不存在")
    material, child, state = row
    if state not in VISIBLE_STATES and (
        material.submission_id is not None or material.knowledge_id is None
    ):
        raise NotFoundError("复习资料不存在")
    if material.knowledge_id is not None:
        knowledge, _, _ = knowledge_scope(db, family_id, material.knowledge_id)
        if knowledge.id != material.knowledge_id:
            raise NotFoundError("复习资料已更新")
    return material, child


def retry_material(db: Session, family_id: str, material_id: str) -> dict:
    begin_sqlite_write(db)
    material, child = material_scope(db, family_id, material_id, lock=True)
    if not child.active or material.status != "failed" or material.explicit_retries >= MAX_RETRIES:
        raise ConflictError("当前复习资料无法重试")
    material.explicit_retries += 1
    reset_job(material)
    db.commit()
    return {"status": material.status}


def _page(
    db: Session, family_id: str, child_id: str, condition, cursor: str | None, limit: int
) -> tuple[list[dict], str | None]:
    query = (
        select(ReviewQuestion)
        .where(
            ReviewQuestion.family_id == family_id,
            ReviewQuestion.child_id == child_id,
            condition,
        )
        .order_by(ReviewQuestion.id)
        .limit(limit + 1)
    )
    if cursor:
        query = query.where(ReviewQuestion.id > cursor)
    rows = list(db.scalars(query))
    fields = ("id", "exam_point_id", "exam_point_label", "prompt", "answer", "explanation")
    return (
        [{field: getattr(row, field) for field in fields} for row in rows[:limit]],
        str(rows[limit - 1].id) if len(rows) > limit else None,
    )


def material_questions(db: Session, family_id: str, material_id: str, cursor, limit, can_retry):
    material, child = material_scope(db, family_id, material_id)
    questions, next_cursor = _page(
        db, family_id, str(child.id), ReviewQuestion.material_id == material_id, cursor, limit
    )
    return {
        "name": material.name,
        "subject_name": material.subject_name,
        "status": material.status,
        "read_only": not child.active or not can_retry,
        "retry_material_id": material.id
        if can_retry
        and child.active
        and material.status == "failed"
        and material.explicit_retries < MAX_RETRIES
        else None,
        "questions": questions,
        "next_cursor": next_cursor,
    }


def knowledge_questions(db: Session, family_id: str, knowledge_id: str, cursor, limit, can_retry):
    knowledge, child, subject = knowledge_scope(db, family_id, knowledge_id)
    questions, next_cursor = _page(
        db, family_id, str(child.id), ReviewQuestion.knowledge_id == knowledge.id, cursor, limit
    )
    base = (
        ReviewMaterial.family_id == family_id,
        ReviewMaterial.child_id == child.id,
        ReviewMaterial.knowledge_id == knowledge.id,
    )
    pending = db.scalar(
        select(ReviewMaterial.status)
        .where(*base, ReviewMaterial.status.in_(("queued", "running", "failed", "ready")))
        .order_by(
            ReviewMaterial.status.in_(("queued", "running")).desc(),
            (ReviewMaterial.status == "failed").desc(),
            ReviewMaterial.created_at.desc(),
            ReviewMaterial.id.desc(),
        )
        .limit(1)
    )
    retry = None
    if can_retry and child.active:
        retry = db.scalar(
            select(ReviewMaterial.id)
            .where(
                *base,
                ReviewMaterial.status == "failed",
                ReviewMaterial.explicit_retries < MAX_RETRIES,
            )
            .order_by(ReviewMaterial.created_at.desc(), ReviewMaterial.id.desc())
            .limit(1)
        )
    return {
        "name": knowledge.name,
        "subject_name": subject,
        "status": pending or "needs_confirmation",
        "read_only": not child.active or not can_retry,
        "retry_material_id": retry,
        "questions": questions,
        "next_cursor": next_cursor,
    }


def summaries(db: Session, family_id: str, child_id: str, knowledge_ids: list[str]) -> dict:
    if not knowledge_ids:
        return {}
    # Each bounded index prefix runs inside one statement on both MySQL 5.7 and SQLite.
    prefixes = [
        select(ReviewMaterial.id.label("material_id"))
        .where(
            ReviewMaterial.family_id == family_id,
            ReviewMaterial.child_id == child_id,
            ReviewMaterial.knowledge_id == knowledge_id,
        )
        .order_by(ReviewMaterial.created_at.desc(), ReviewMaterial.id.desc())
        .limit(4)
        .subquery()
        for knowledge_id in dict.fromkeys(knowledge_ids)
    ]
    ranked = union_all(*(select(prefix.c.material_id) for prefix in prefixes)).subquery()
    rows = db.scalars(
        select(ReviewMaterial)
        .join(ranked, ranked.c.material_id == ReviewMaterial.id)
        .order_by(ReviewMaterial.created_at.desc(), ReviewMaterial.id.desc())
    )
    result: dict[str, dict[str, list[str]]] = {}
    for material in rows:
        card = result.setdefault(str(material.knowledge_id), {"rules": [], "exam_points": []})
        card["rules"] = list(
            dict.fromkeys([*card["rules"], *(rule.text for rule in rules_for(material))])
        )[:12]
        card["exam_points"] = list(
            dict.fromkeys([*card["exam_points"], *(point.label for point in points_for(material))])
        )[:12]
    return result


def sample_candidates(
    db: Session,
    family_id: str,
    child_id: str,
    day: date,
    history: dict[str, list[tuple[str, str]]],
) -> dict[str, BankQuestion]:
    chosen = _new_candidates(db, family_id, child_id, day, history, by_point=True)
    recent_ids = {}
    for knowledge_id, recent in history.items():
        if knowledge_id not in chosen and recent:
            different = [
                question_id for question_id, label in reversed(recent) if label != recent[0][1]
            ]
            if different:
                recent_ids[knowledge_id] = different[0]
    older = bank_questions_by_id(db, family_id, child_id, list(recent_ids.values()))
    chosen.update(
        {knowledge_id: older[qid] for knowledge_id, qid in recent_ids.items() if qid in older}
    )
    chosen.update(
        _new_candidates(
            db,
            family_id,
            child_id,
            day,
            {key: recent for key, recent in history.items() if key not in chosen},
            by_point=False,
        )
    )
    last_used = {
        key: recent[-1][0] for key, recent in history.items() if recent and key not in chosen
    }
    older = bank_questions_by_id(db, family_id, child_id, list(last_used.values()))
    chosen.update({key: older[qid] for key, qid in last_used.items() if qid in older})
    return chosen


def _new_candidates(
    db: Session,
    family_id: str,
    child_id: str,
    day: date,
    history: dict[str, list[tuple[str, str]]],
    *,
    by_point: bool,
) -> dict[str, BankQuestion]:
    # Each range seeks into an index starting with family, child and topic.
    # Only the previous eight picked IDs may be skipped before finding a row.
    prefixes = []
    for knowledge_id, recent in history.items():
        if by_point and not recent:
            continue
        id_column = ReviewQuestion.id
        boundary_column = ReviewQuestion.exam_point_label if by_point else id_column
        pivot = (
            recent[0][1]
            if by_point
            else str(UUID(bytes=sha256(f"{day}:{knowledge_id}".encode()).digest()[:16]))
        )
        before = boundary_column < pivot
        after = boundary_column > pivot if by_point else boundary_column >= pivot
        base = (
            ReviewQuestion.family_id == family_id,
            ReviewQuestion.child_id == child_id,
            ReviewQuestion.knowledge_id == knowledge_id,
            ReviewQuestion.id.not_in([question_id for question_id, _ in recent]),
        )
        for preference, condition in enumerate((after, before)):
            prefixes.append(
                select(
                    ReviewQuestion.id.label("question_id"),
                    literal(preference).label("preference"),
                )
                .where(*base, condition)
                .order_by(boundary_column, id_column)
                .limit(1)
                .subquery()
            )
    if not prefixes:
        return {}
    candidates = union_all(
        *(select(prefix.c.question_id, prefix.c.preference) for prefix in prefixes)
    ).subquery()
    rows = db.scalars(
        select(ReviewQuestion)
        .join(candidates, ReviewQuestion.id == candidates.c.question_id)
        .order_by(candidates.c.preference)
    )
    best: dict[str, BankQuestion] = {}
    for question in rows:
        knowledge_id = str(question.knowledge_id)
        if knowledge_id not in best:
            best[knowledge_id] = _bank_question(knowledge_id, question)
    return best


def bank_questions_by_id(
    db: Session, family_id: str, child_id: str, ids: list[str]
) -> dict[str, BankQuestion]:
    if not ids:
        return {}
    return {
        str(row.id): _bank_question(str(row.knowledge_id), row)
        for row in db.scalars(
            select(ReviewQuestion).where(
                ReviewQuestion.family_id == family_id,
                ReviewQuestion.child_id == child_id,
                ReviewQuestion.id.in_(ids),
                ReviewQuestion.knowledge_id.is_not(None),
            )
        )
    }
