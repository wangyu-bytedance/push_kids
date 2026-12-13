"""Tenant-first keyset pages. A changed notebook invalidates the page anchor."""

import json
from datetime import UTC, datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, load_only

from push_kids.children.service import ChildrenService
from push_kids.learning import mistake_commands as inputs
from push_kids.mistakes.domain import decisions_allowed
from push_kids.mistakes.education_queries import (
    attempt_field as attempt_field,
)
from push_kids.mistakes.education_queries import (
    attempt_links as attempt_links,
)
from push_kids.mistakes.education_queries import (
    attempt_observation as attempt_observation,
)
from push_kids.mistakes.education_queries import (
    attempt_page as attempt_page,
)
from push_kids.mistakes.education_queries import (
    attempt_sources as attempt_sources,
)
from push_kids.mistakes.education_queries import (
    cards as cards,
)
from push_kids.mistakes.education_queries import (
    eligibility as eligibility,
)
from push_kids.mistakes.education_queries import (
    entry_summary as entry_summary,
)
from push_kids.mistakes.education_queries import (
    links as links,
)
from push_kids.mistakes.education_queries import (
    result_observation as result_observation,
)
from push_kids.mistakes.education_queries import (
    result_page as result_page,
)
from push_kids.mistakes.models import MistakeAttempt as Attempt
from push_kids.mistakes.models import MistakeInput, MistakeInventory
from push_kids.mistakes.models import MistakeKnowledgeLink as Link
from push_kids.mistakes.models import MistakeQuestion as Question
from push_kids.mistakes.models import MistakeSource as Source
from push_kids.mistakes.ownership import question
from push_kids.mistakes.review_queries import pending_condition, pending_ids
from push_kids.platform.context import RequestContext
from push_kids.platform.errors import ConflictError, NotFoundError
from push_kids.platform.pagination import decode_cursor, encode_cursor


def _page(
    db: Session,
    model,
    conditions: list,
    scope: list,
    limit: int,
    cursor: str | None,
    *,
    by_subject: bool = False,
):
    total = db.scalar(select(func.count()).select_from(model).where(*conditions))
    if cursor:
        try:
            info = decode_cursor(cursor, scope)
            time = datetime.fromisoformat(str(info["time"]))
            anchor = info["id"]
            if not time.tzinfo or not isinstance(anchor, str) or len(anchor) > 36:
                raise ValueError
        except (KeyError, TypeError, ValueError) as exc:
            raise ConflictError("错题已更新，请刷新后继续") from exc
        conditions.append(
            or_(model.occurred_at < time, and_(model.occurred_at == time, model.id < anchor))
        )
    stmt = (
        select(model)
        .where(*conditions)
        .order_by(model.occurred_at.desc(), model.id.desc())
        .limit(limit + 1)
    )
    if by_subject:
        stmt = stmt.with_hint(Question, "FORCE INDEX (ix_mistake_subject)", dialect_name="mysql")
    if model is Question:
        stmt = stmt.options(
            load_only(
                Question.id,
                Question.child_id,
                Question.subject_id,
                Question.subject_name,
                Question.state,
                Question.revision,
                Question.attempt_count,
                Question.occurred_at,
                Question.created_at,
                Question.question_type,
                Question.question,
                Question.latest_id,
            )
        )
    else:
        stmt = stmt.options(
            load_only(Attempt.id, Attempt.occurred_at, Attempt.answer, Attempt.basis)
        )
    rows = list(db.scalars(stmt))
    next_cursor = None
    if len(rows) > limit:
        rows.pop()
        next_cursor = encode_cursor(
            scope, {"time": rows[-1].occurred_at.isoformat(), "id": rows[-1].id}
        )
    return rows, {"total": total, "next_cursor": next_cursor}


def list_questions(
    db: Session,
    family: str,
    child: str,
    subject: str | None,
    concept: str | None,
    state: str | None,
    limit: int,
    cursor: str | None,
    review_state: str | None = None,
) -> dict:
    profile = ChildrenService.get_child(db, family, child)
    version = (
        db.scalar(
            select(MistakeInventory.version).where(
                MistakeInventory.family_id == family, MistakeInventory.child_id == child
            )
        )
        or 0
    )
    cond = [Question.family_id == family, Question.child_id == child]
    if subject:
        cond.append(Question.subject_id == subject)
    if state:
        cond.append(Question.state == state)
    if review_state:
        pending = pending_condition(family, child)
        cond.append(pending if review_state == "pending_review" else ~pending)
    if concept:
        cond.append(
            Question.id.in_(
                select(Link.question_id).where(
                    Link.family_id == family, Link.child_id == child, Link.concept_id == concept
                )
            )
        )
    rows, page = _page(
        db,
        Question,
        cond,
        [
            "questions",
            family,
            child,
            version,
            subject,
            concept,
            state,
            review_state,
            profile.review_inventory_revision,
        ],
        limit,
        cursor,
        by_subject=bool(subject and not concept),
    )
    ids = [q.id for q in rows]
    pending = pending_ids(db, family, child, ids)
    tags: dict[str, list] = {}
    for qid, concept_id, name, point in db.execute(
        select(Link.question_id, Link.concept_id, Link.name, Link.point_name)
        .where(Link.family_id == family, Link.child_id == child, Link.question_id.in_(ids))
        .order_by(Link.id)
        .limit(20 * limit)
    ):
        tags.setdefault(qid, []).append(
            {"concept_id": concept_id, "name": name[:80], "point": point[:80] if point else None}
        )
    photos = {}
    for attempt, source in db.execute(
        select(Source.attempt_id, func.min(Source.id))
        .where(
            Source.family_id == family,
            Source.child_id == child,
            Source.attempt_id.in_([q.latest_id for q in rows]),
        )
        .group_by(Source.attempt_id)
        .limit(limit)
    ):
        photos[attempt] = source
    return {
        **page,
        "version": version,
        "items": [
            {
                **summary(q),
                "review_state": "pending_review" if q.id in pending else "recorded",
                "question": q.question[:300],
                "links": tags.get(q.id, [])[:1],
                "link_count": len(tags.get(q.id, [])),
                "thumbnail_id": photos.get(q.latest_id),
            }
            for q in rows
        ],
    }


def summary(q: Question) -> dict:
    return {
        "id": q.id,
        "child_id": q.child_id,
        "subject_id": q.subject_id,
        "subject_name": q.subject_name,
        "state": q.state,
        "revision": q.revision,
        "attempt_count": q.attempt_count,
        "occurred_at": q.occurred_at,
        "created_at": q.created_at,
        "question_type": q.question_type,
    }


def attempt_data(a: Attempt) -> dict:
    assert a.occurred_at
    return {
        "attempt_id": a.id,
        "occurred_at": a.occurred_at.astimezone(UTC),
        "answer": a.answer,
        "reference_answer": a.reference_answer,
        "reason": a.reason,
        "basis": a.basis,
        "mark": a.mark,
    }


def detail(
    db: Session,
    family: str,
    qid: str,
    attempt: str | None = None,
    *,
    c: RequestContext | None = None,
) -> dict:
    q = question(db, family, qid)
    ChildrenService.get_child(db, family, str(q.child_id))
    a = db.scalars(
        select(Attempt).where(
            Attempt.family_id == family,
            Attempt.child_id == q.child_id,
            Attempt.question_id == qid,
            Attempt.id == (attempt or q.latest_id),
        )
    ).one_or_none()
    if a is None:
        raise NotFoundError("作答记录不存在")
    sources = db.scalars(
        select(Source)
        .where(Source.family_id == family, Source.child_id == q.child_id, Source.attempt_id == a.id)
        .order_by(Source.ordinal)
        .limit(20)
    )
    related = db.scalars(
        select(Question.id)
        .where(
            Question.family_id == family,
            Question.child_id == q.child_id,
            Question.subject_id == q.subject_id,
            Question.stem_hash == q.stem_hash,
            Question.id != qid,
        )
        .order_by(Question.id)
        .limit(3)
    )
    return {
        **summary(q),
        "review_state": "pending_review"
        if q.id in pending_ids(db, family, str(q.child_id), [str(q.id)])
        else "recorded",
        **attempt_data(a),
        **_decision_metadata(db, a, c),
        "question": q.question,
        "diagram": q.diagram,
        "note": q.note,
        "similar_ids": list(related),
        "links": [
            {
                "concept_id": x.concept_id,
                "name": x.name,
                "point": x.point_name,
                "point_id": x.point_id,
            }
            for x in links(db, q)
        ],
        "sources": [{"id": s.id, "region": json.loads(s.region_json or "null")} for s in sources],
    }


def _decision_metadata(db: Session, a: Attempt, c: RequestContext | None) -> dict:
    row = db.scalar(
        select(MistakeInput).where(
            MistakeInput.family_id == a.family_id,
            MistakeInput.child_id == a.child_id,
            MistakeInput.id == a.input_id,
        )
    )
    if row:
        for entry in json.loads(str(row.result_json)).get("entries", []):
            if entry.get("attempt_id") == a.id:
                failed = (
                    row.phase == "processing"
                    and inputs.read_input(db, str(row.family_id), str(row.id)).state == "failed"
                )
                return {
                    "input_id": row.id,
                    "item_id": entry["item_id"],
                    "expected_revision": row.revision,
                    "expected": entry.get("expected"),
                    "explanation": entry.get("explanation"),
                    "can_decide": bool(
                        c
                        and c.role in ("manager", "editor")
                        and row.actor_id == (c.member_id or "local")
                        and decisions_allowed(str(row.phase), failed)
                    ),
                }
    return {
        "input_id": None,
        "item_id": None,
        "expected_revision": None,
        "expected": None,
        "explanation": None,
        "can_decide": False,
    }


def attempts(db: Session, family: str, qid: str, limit: int, cursor: str | None) -> dict:
    q = question(db, family, qid)
    ChildrenService.get_child(db, family, str(q.child_id))
    cond = [Attempt.family_id == family, Attempt.child_id == q.child_id, Attempt.question_id == qid]
    rows, page = _page(
        db, Attempt, cond, ["attempts", family, q.child_id, qid, q.revision], limit, cursor
    )
    return {
        **page,
        "items": [
            {
                "attempt_id": row.id,
                "occurred_at": row.occurred_at,
                "answer": row.answer[:300] if row.answer else None,
                "basis": row.basis,
                "truncated": len(row.answer or "") > 300,
            }
            for row in rows
        ],
    }


def concepts(db: Session, family: str, child: str, after: str | None) -> dict:
    ChildrenService.get_child(db, family, child)
    stmt = select(Link.concept_id, func.min(Link.name)).where(
        Link.family_id == family, Link.child_id == child
    )
    if after:
        stmt = stmt.where(Link.concept_id > after)
    rows = db.execute(stmt.group_by(Link.concept_id).order_by(Link.concept_id).limit(51)).all()
    return {
        "items": [{"id": i, "name": name} for i, name in rows[:50]],
        "next": rows[49][0] if len(rows) > 50 else None,
    }
