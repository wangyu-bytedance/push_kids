"""Derive review state from surviving attempts and explicitly confirmed records."""

from sqlalchemy import select
from sqlalchemy.orm import Session, load_only

from push_kids.learning.mistake_queries import record_has_effective_review
from push_kids.mistakes.models import MistakeAttempt as Attempt
from push_kids.mistakes.models import MistakeKnowledgeLink as Link
from push_kids.mistakes.models import MistakeLearningLink as LearningLink
from push_kids.mistakes.models import MistakeQuestion as Question
from push_kids.platform.errors import ConflictError


def pending_condition(family: str, child: str):
    confirmed = (
        select(LearningLink.id)
        .where(
            LearningLink.family_id == family,
            LearningLink.child_id == child,
            LearningLink.attempt_id == Attempt.id,
            record_has_effective_review(family, child, LearningLink.learning_commit_id),
        )
        .correlate(Attempt)
        .exists()
    )
    return (
        select(Attempt.id)
        .where(
            Attempt.family_id == family,
            Attempt.child_id == child,
            Attempt.question_id == Question.id,
            confirmed,
        )
        .correlate(Question)
        .exists()
    )


def pending_ids(db: Session, family: str, child: str, ids: list[str]) -> set[str]:
    if not ids:
        return set()
    return set(
        db.scalars(
            select(Question.id).where(
                Question.family_id == family,
                Question.child_id == child,
                Question.id.in_(ids),
                pending_condition(family, child),
            )
        )
    )


def saved_items(db: Session, family: str, child: str, sid: str, data: dict) -> list[dict]:
    """Recover legacy input receipts by immutable input provenance, never latest_id.

    A single input owns at most 20 attempts. An ambiguous or removed historical
    source remains unavailable for confirmation instead of selecting another attempt.
    """
    saved = data.get("items", {})
    if not saved:
        return []
    if len(saved) > 20:
        raise ConflictError("回执超出范围，请重新核对")
    rows = list(
        db.execute(
            select(Question, Attempt)
            .join(Attempt, Attempt.question_id == Question.id)
            .where(
                Question.family_id == family,
                Question.child_id == child,
                Question.id.in_(list(saved.values())),
                Attempt.family_id == family,
                Attempt.child_id == child,
                Attempt.input_id == sid,
            )
            .options(
                load_only(
                    Question.id,
                    Question.revision,
                    Question.question,
                    Question.state,
                    Question.subject_id,
                    Question.subject_name,
                ),
                load_only(
                    Attempt.id,
                    Attempt.question_id,
                    Attempt.source_item_key,
                    Attempt.occurred_at,
                    Attempt.answer,
                ),
            )
            .limit(21)
        )
    )
    if len(rows) > 20:
        raise ConflictError("回执作答超出范围，请重新核对")
    by_question: dict[str, list] = {}
    for q, a in rows:
        by_question.setdefault(str(q.id), []).append((q, a))
    ids = list(by_question)
    tags: dict[str, list] = {}
    for link in db.scalars(
        select(Link)
        .where(Link.family_id == family, Link.child_id == child, Link.question_id.in_(ids))
        .options(
            load_only(Link.question_id, Link.concept_id, Link.name, Link.point_name, Link.point_id)
        )
        .order_by(Link.question_id, Link.concept_id, Link.point_id)
        .limit(400)
    ):
        tags.setdefault(str(link.question_id), []).append(
            {
                "concept_id": link.concept_id,
                "name": link.name,
                "point": link.point_name,
                "point_id": link.point_id,
            }
        )
    pending = pending_ids(db, family, child, list(saved.values()))
    entries = {
        e.get("question_id"): e for e in data.get("entries", []) if e.get("state") == "saved"
    }
    result = []
    for item_key, qid in saved.items():
        candidates = by_question.get(qid, [])
        entry = entries.get(qid)
        if entry and entry.get("attempt_id"):
            candidates = [(q, a) for q, a in candidates if a.id == entry["attempt_id"]]
        if len(candidates) != 1:
            result.append(
                {
                    "id": qid,
                    "question_id": qid,
                    "item_key": item_key,
                    "attempt_id": None,
                    "review_state": "pending_review" if qid in pending else "recorded",
                    "links": [],
                    "can_confirm_learning": False,
                }
            )
            continue
        q, a = candidates[0]
        result.append(
            {
                "id": q.id,
                "question_id": q.id,
                "child_id": child,
                "subject_id": q.subject_id,
                "subject_name": q.subject_name,
                "item_key": item_key,
                "attempt_id": a.id,
                "occurred_at": a.occurred_at,
                "answer": a.answer[:300] if a.answer else None,
                "answer_truncated": len(a.answer or "") > 300,
                "revision": q.revision,
                "question": q.question[:300],
                "state": q.state,
                "review_state": "pending_review" if q.id in pending else "recorded",
                "links": tags.get(qid, []),
                "can_confirm_learning": bool(tags.get(qid)),
            }
        )
        if data.get("entries"):
            result[-1] = {
                k: result[-1][k]
                for k in (
                    "id",
                    "attempt_id",
                    "revision",
                    "review_state",
                    "links",
                    "can_confirm_learning",
                )
            }
    return result
