"""Scoped education results, exact-attempt evidence and bounded notebook projections."""

from datetime import datetime
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, load_only

from push_kids.children.service import ChildrenService
from push_kids.material_analysis import service as material
from push_kids.material_analysis.contracts import ActorScope, FieldValue, SourceRefPage
from push_kids.material_analysis.queries import (
    InvalidCursor,
    MaterialReader,
    NeedsSplit,
    StaleRevision,
    encoded,
)
from push_kids.mistakes.domain import digest
from push_kids.mistakes.education_contracts import (
    AttemptPageItem,
    AttemptPageItemPage,
    Eligibility,
    MistakeCard,
    MistakeCardPage,
    MistakeEntry,
    MistakeEntryPage,
    Observation,
    Outcome,
    OutcomeCounts,
    StudyReference,
    StudyReferencePage,
)
from push_kids.mistakes.education_models import EducationAttemptDetail as Detail
from push_kids.mistakes.education_models import EducationAttemptSource
from push_kids.mistakes.education_models import EducationMistakeEntry as Entry
from push_kids.mistakes.models import MistakeAttempt as Attempt
from push_kids.mistakes.models import MistakeInventory
from push_kids.mistakes.models import MistakeKnowledgeLink as Link
from push_kids.mistakes.models import MistakeQuestion as Question
from push_kids.mistakes.ownership import question
from push_kids.mistakes.review_queries import pending_condition, pending_ids
from push_kids.persistence.models import Child, Subject
from push_kids.platform.context import RequestContext
from push_kids.platform.errors import NotFoundError
from push_kids.platform.pagination import decode_cursor, encode_cursor


def links(db: Session, q: Question) -> list[Link]:
    return list(
        db.scalars(
            select(Link)
            .where(
                Link.family_id == q.family_id, Link.child_id == q.child_id, Link.question_id == q.id
            )
            .order_by(Link.concept_id, Link.point_id)
            .limit(20)
        )
    )


def _results(family: str, child: str):
    return (
        select(Entry, Detail, Attempt, Question)
        .outerjoin(
            Detail,
            and_(
                Detail.family_id == family,
                Detail.child_id == child,
                Detail.entry_id == Entry.id,
                Detail.attempt_id == Entry.attempt_id,
            ),
        )
        .outerjoin(
            Attempt,
            and_(
                Attempt.family_id == family,
                Attempt.child_id == child,
                Attempt.id == Detail.attempt_id,
            ),
        )
        .outerjoin(
            Question,
            and_(
                Question.family_id == family,
                Question.child_id == child,
                Question.id == Attempt.question_id,
            ),
        )
        .where(Entry.family_id == family, Entry.child_id == child)
    )


def _project(row, version: int, pending: set[str]) -> Observation:
    e, d, a, q = row
    obs = Observation.model_validate_json(e.observation)
    if (e.id, e.subject_id, e.outcome, e.attempt_id) != (
        obs.item_id,
        obs.subject_id,
        obs.outcome,
        obs.attempt_id,
    ):
        raise StaleRevision("请重新核对题目")
    update: dict[str, object] = {"decision_revision": version}
    if e.outcome == "saved":
        if (
            not d
            or not a
            or not q
            or (
                q.id,
                d.entry_id,
                d.subject_id,
                a.input_id,
                a.input_revision,
                d.attempt_id,
                a.id,
                q.subject_id,
            )
            != (
                obs.mistake_id,
                e.id,
                e.subject_id,
                obs.batch_id,
                obs.revision,
                e.attempt_id,
                e.attempt_id,
                e.subject_id,
            )
        ):
            raise NotFoundError("原作答不存在")
        update.update(
            attempt_revision=d.revision,
            corrected_at=d.corrected_at,
            review_state="pending_review" if q.id in pending else "recorded",
            question_revision=q.revision,
        )
    return obs.model_copy(update=update)


def entry_summary(obs: Observation) -> MistakeEntry:
    return MistakeEntry.model_validate(obs.model_dump(include=set(MistakeEntry.model_fields)))


def _read_batch(db: Session, c: RequestContext, child: str, sid: str, revision: int):
    reader = MaterialReader(db, c, child, sid, revision)
    if reader.kind != "mistake":
        raise NotFoundError("错题输入不存在")
    return reader.current


def result_observation(
    db: Session, c: RequestContext, child: str, sid: str, revision: int, item: str
) -> Observation:
    current = _read_batch(db, c, child, sid, revision)
    found = db.execute(
        _results(c.family_id, child).where(Entry.input_id == current.id, Entry.id == item)
    ).one_or_none()
    if not found or found[0].id != item:
        raise NotFoundError("核对项不存在")
    pending = pending_ids(db, c.family_id, child, [str(found[3].id)] if found[3] else [])
    obs = _project(found, current.decision_revision, pending)
    if (obs.batch_id, obs.revision) != (sid, revision):
        raise NotFoundError("核对项不存在")
    return obs


def result_page(
    db: Session,
    c: RequestContext,
    child: str,
    sid: str,
    revision: int,
    decision_revision: int,
    *,
    limit: int = 20,
    cursor: str | None = None,
    outcome: Outcome | None = None,
    subject_id: str | None = None,
) -> MistakeEntryPage:
    current = _read_batch(db, c, child, sid, revision)
    if decision_revision != current.decision_revision:
        raise StaleRevision("核对结果已变化")
    if not 1 <= limit <= 50:
        raise ValueError("invalid_input")
    family = c.family_id
    profile = ChildrenService.get_child(db, family, child)
    version = db.scalar(
        select(MistakeInventory.version).where(
            MistakeInventory.family_id == family, MistakeInventory.child_id == child
        )
    )
    scope = [
        "mistake-results",
        family,
        child,
        c.member_id,
        c.role,
        sid,
        current.id,
        revision,
        decision_revision,
        version,
        profile.review_inventory_revision,
        subject_id,
        outcome,
        "reading_order,id",
    ]
    conditions = [Entry.family_id == family, Entry.child_id == child, Entry.input_id == current.id]
    if subject_id:
        conditions.append(Entry.subject_id == subject_id)
    totals = {
        k: v
        for k, v in db.execute(
            select(Entry.outcome, func.count()).where(*conditions).group_by(Entry.outcome)
        ).all()
    }
    counts = OutcomeCounts.model_validate({k: totals.get(k, 0) for k in OutcomeCounts.model_fields})
    if outcome:
        conditions.append(Entry.outcome == outcome)
    if cursor:
        try:
            anchor = decode_cursor(cursor, scope)
            order, identity = anchor["order"], anchor["id"]
            if (
                set(anchor) != {"order", "id"}
                or type(order) is not int
                or not 1 <= order <= 100
                or not isinstance(identity, str)
                or not 1 <= len(identity) <= 36
                or db.scalar(
                    select(Entry.id).where(
                        *conditions, Entry.id == identity, Entry.reading_order == order
                    )
                )
                != identity
            ):
                raise ValueError
        except (ValueError, KeyError):
            raise InvalidCursor("请刷新错题列表") from None
        conditions.append(
            or_(
                Entry.reading_order > order, and_(Entry.reading_order == order, Entry.id > identity)
            )
        )
    rows = db.execute(
        _results(family, child)
        .where(*conditions)
        .order_by(Entry.reading_order, Entry.id)
        .limit(limit + 1)
    ).all()
    pending = pending_ids(db, family, child, [str(r[3].id) for r in rows[:limit] if r[3]])
    items = []
    for row in rows[:limit]:
        e = row[0]
        obs = _project(row, decision_revision, pending)
        if (
            (e.family_id, e.child_id, e.input_id, obs.batch_id, obs.revision)
            != (family, child, current.id, sid, revision)
            or subject_id
            and e.subject_id != subject_id
        ):
            raise NotFoundError("核对项不存在")
        items.append(entry_summary(obs))
    token = None
    if len(rows) > limit:
        last = rows[limit - 1][0]
        token = encode_cursor(scope, {"order": last.reading_order, "id": last.id})
    return MistakeEntryPage(
        snapshot=digest(scope), items=items, next_cursor=token, counts=counts, revision=revision
    )


def attempt_observation(
    db: Session, c: RequestContext, child: str, qid: str, aid: str
) -> Observation:
    family = c.family_id
    profile = ChildrenService.get_child(db, family, child)
    if profile.deleting or (profile.family_id, profile.id) != (family, child):
        raise NotFoundError("档案不存在")
    found = db.execute(
        _results(family, child).where(Entry.attempt_id == aid, Question.id == qid)
    ).one_or_none()
    pending = pending_ids(db, family, child, [qid])
    if found:
        if (found[0].family_id, found[0].child_id, found[0].attempt_id, found[3].id) != (
            family,
            child,
            aid,
            qid,
        ):
            raise NotFoundError("原作答不存在")
        return _project(found, found[0].decision_revision, pending)
    legacy = db.execute(
        select(Attempt, Question)
        .join(Question, Question.id == Attempt.question_id)
        .where(
            Attempt.family_id == family,
            Attempt.child_id == child,
            Attempt.id == aid,
            Question.family_id == family,
            Question.child_id == child,
            Question.id == qid,
        )
    ).one_or_none()
    if not legacy or (legacy[0].id, legacy[1].id) != (aid, qid):
        raise NotFoundError("原作答不存在")
    return Observation.model_validate(
        dict(
            legacy=True,
            batch_id=None,
            revision=None,
            question_id=None,
            item_id=None,
            display_locator=None,
            decision_revision=None,
            question_revision=legacy[1].revision,
            subject_id=legacy[1].subject_id,
            subject_resolution="resolved",
            outcome="saved",
            issue="legacy_unknown",
            mistake_id=qid,
            attempt_id=aid,
            attempt_revision=None,
            review_state="pending_review" if qid in pending else "recorded",
            scope_deferred=True,
            source_mode="legacy_unknown",
            answer_verdict="legacy_unknown",
            process_verdict="legacy_unknown",
            first_error=None,
            inherited_from=None,
            error_kind="legacy_unknown",
            field_roles=[],
            content_ids=[],
            corrected_at=None,
        )
    )


def _exact(db: Session, c: RequestContext, child: str, qid: str, aid: str):
    source = EducationAttemptSource
    rows = db.execute(
        _results(c.family_id, child)
        .options(
            load_only(
                Detail.entry_id,
                Detail.subject_id,
                Detail.attempt_id,
                Detail.revision,
                Detail.corrected_at,
            ),
            load_only(Attempt.id, Attempt.input_id, Attempt.input_revision),
            load_only(Question.id, Question.subject_id, Question.revision),
        )
        .add_columns(source.source_id)
        .join(source, source.attempt_id == Detail.attempt_id)
        .where(
            Entry.attempt_id == aid,
            Entry.outcome == "saved",
            Question.id == qid,
            source.family_id == c.family_id,
            source.child_id == child,
        )
        .order_by(source.ordinal, source.id)
        .limit(21)
    ).all()
    if not rows:
        raise NotFoundError("原作答不存在")
    entry = rows[0][0]
    if (entry.family_id, entry.child_id, entry.attempt_id, rows[0][3].id) != (
        c.family_id,
        child,
        aid,
        qid,
    ):
        raise NotFoundError("原作答不存在")
    obs = _project(rows[0][:4], entry.decision_revision, set())
    if obs.legacy or not (obs.batch_id and obs.revision and obs.question_id):
        raise NotFoundError("请在原作答详情查看历史材料")
    scope = ActorScope(family_id=c.family_id, child_id=child, actor_id=c.member_id or "local")
    (q, refs, values), shared = material.historical_context(
        db,
        scope,
        obs.batch_id,
        obs.revision,
        input_id=entry.input_id,
        question_id=obs.question_id,
        question_row_id=entry.question_row_id,
    )
    source_ids = [row.source_id for row in rows]
    if source_ids != [r.source_id for r in refs] + q.shared_source_ids:
        raise StaleRevision("作答证据已变化")
    if [r.source_id for r in shared] != q.shared_source_ids:
        raise StaleRevision("共享题面已变化")
    return refs + shared, values


def attempt_field(
    db: Session, c: RequestContext, child: str, qid: str, aid: str, role: str
) -> FieldValue:
    _, values = _exact(db, c, child, qid, aid)
    for value in values:
        if value.role == role:
            return value
    raise NotFoundError("作答字段不存在")


def _slice(scope: list, items: list, limit: int, cursor: str | None) -> dict:
    """Only for the contract-capped collections of 20 links or 20 total sources."""
    start = 0
    if cursor is not None:
        try:
            anchor = decode_cursor(cursor, scope)
            index = anchor["after"]
            if set(anchor) != {"after"} or type(index) is not int or not 0 < index < len(items):
                raise ValueError
            start = index
        except (KeyError, ValueError):
            raise InvalidCursor("请刷新作答详情") from None
    end = start + limit
    return dict(
        snapshot=digest(scope),
        items=items[start:end],
        next_cursor=encode_cursor(scope, {"after": end}) if end < len(items) else None,
    )


def attempt_sources(
    db: Session, c: RequestContext, child: str, qid: str, aid: str, limit: int, cursor: str | None
) -> SourceRefPage:
    refs, _ = _exact(db, c, child, qid, aid)
    scope = [
        "attempt-sources",
        c.family_id,
        child,
        c.member_id,
        c.role,
        qid,
        aid,
        [r.source_id for r in refs],
    ]
    return SourceRefPage.model_validate(_slice(scope, refs, limit, cursor))


def attempt_links(
    db: Session, c: RequestContext, child: str, qid: str, aid: str, limit: int, cursor: str | None
) -> StudyReferencePage:
    obs = attempt_observation(db, c, child, qid, aid)
    scope = [
        "study-links",
        c.family_id,
        child,
        c.member_id,
        c.role,
        qid,
        aid,
        obs.question_revision,
    ]
    items = [
        StudyReference(
            concept_id=str(r.concept_id),
            point_id=str(r.point_id) or None,
            content_id=None,
            name=str(r.name),
            point_name=r.point_name,
        )
        for r in links(db, question(db, c.family_id, qid))
    ]
    return StudyReferencePage.model_validate(_slice(scope, items, limit, cursor))


def eligibility(db: Session, c: RequestContext, child: str, qid: str, aid: str) -> Eligibility:
    page = attempt_links(db, c, child, qid, aid, 20, None)
    q = question(db, c.family_id, qid)
    active = ChildrenService.get_child(db, c.family_id, child).active
    valid = db.scalar(
        select(Subject.id).where(
            Subject.family_id == c.family_id,
            Subject.child_id == child,
            Subject.id == q.subject_id,
            Subject.active.is_(True),
            Subject.kind == "learning",
        )
    )
    concepts = sorted({item.concept_id for item in page.items})
    assert q.revision
    return Eligibility(
        subject_id=str(q.subject_id),
        content_id=None,
        concept_ids=concepts,
        revision=q.revision,
        can_confirm_learning=bool(
            concepts and active and valid == q.subject_id and c.role in ("manager", "editor")
        ),
    )


def _inventory(db: Session, c: RequestContext, child: str) -> list:
    row = db.execute(
        select(Child.family_id, Child.id, Child.review_inventory_revision, MistakeInventory.version)
        .outerjoin(
            MistakeInventory,
            and_(
                MistakeInventory.family_id == Child.family_id, MistakeInventory.child_id == Child.id
            ),
        )
        .where(Child.family_id == c.family_id, Child.id == child, Child.deleting.is_(False))
    ).one_or_none()
    if not row or (row.family_id, row.id) != (c.family_id, child):
        raise NotFoundError("档案不存在")
    return [c.family_id, child, c.member_id, c.role, row.version, row.review_inventory_revision]


def _resume(stmt, scope: list, db: Session, cursor: str | None, group, time, identity):
    if cursor is None:
        return stmt
    try:
        data = decode_cursor(cursor, scope)
        when = datetime.fromisoformat(str(data["time"]))
        gid, anchor = data["group"], data["id"]
        if (
            set(data) != {"group", "time", "id"}
            or not when.tzinfo
            or not isinstance(gid, str)
            or len(gid) > 36
            or not isinstance(anchor, str)
            or not 1 <= len(anchor) <= 36
        ):
            raise ValueError
        check = db.execute(
            stmt.where(group == gid, time == when, identity == anchor).limit(1)
        ).first()
        if not check or (check.gid, check.identity) != (gid, anchor):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise InvalidCursor("请刷新错题列表") from None
    return stmt.where(
        or_(
            group > gid, and_(group == gid, or_(time < when, and_(time == when, identity < anchor)))
        )
    )


def _next(rows, limit: int, scope: list):
    if len(rows) <= limit:
        return None
    last = rows[limit - 1]
    return encode_cursor(
        scope, {"id": last.identity, "time": last.occurred_at.isoformat(), "group": last.gid}
    )


def attempt_page(
    db: Session, c: RequestContext, child: str, qid: str, limit: int, cursor: str | None
) -> AttemptPageItemPage:
    from sqlalchemy import literal

    scope = ["attempts-edu", *_inventory(db, c, child), qid]
    q = question(db, c.family_id, qid)
    if (q.id, q.child_id, q.family_id) != (qid, child, c.family_id):
        raise NotFoundError("错题不存在")
    assert q.revision
    group = literal("")
    stmt = (
        select(
            Attempt.id.label("identity"),
            group.label("gid"),
            Attempt.occurred_at,
            Detail.revision,
            Detail.corrected_at,
        )
        .outerjoin(
            Detail,
            and_(
                Detail.family_id == c.family_id,
                Detail.child_id == child,
                Detail.attempt_id == Attempt.id,
            ),
        )
        .where(
            Attempt.family_id == c.family_id, Attempt.child_id == child, Attempt.question_id == qid
        )
    )
    stmt = _resume(stmt, scope, db, cursor, group, Attempt.occurred_at, Attempt.id)
    rows = db.execute(
        stmt.order_by(Attempt.occurred_at.desc(), Attempt.id.desc()).limit(limit + 1)
    ).all()
    return AttemptPageItemPage(
        snapshot=digest(scope),
        next_cursor=_next(rows, limit, scope),
        items=[
            AttemptPageItem(
                attempt_id=r.identity,
                occurred_at=r.occurred_at,
                revision=r.revision or q.revision,
                corrected_at=r.corrected_at,
            )
            for r in rows[:limit]
        ],
    )


def cards(
    db: Session,
    c: RequestContext,
    child: str,
    *,
    limit: int,
    cursor: str | None,
    subject_id: str | None,
    concept_id: str | None,
    unmatched: bool | None,
    review_state: str | None,
    start: datetime | None,
    end: datetime | None,
    group_by: str,
) -> MistakeCardPage:
    from sqlalchemy import literal

    family = c.family_id
    scope = [
        "cards",
        *_inventory(db, c, child),
        subject_id,
        concept_id,
        unmatched,
        review_state,
        start.isoformat() if start else None,
        end.isoformat() if end else None,
        group_by,
    ]
    cond = [Question.family_id == family, Question.child_id == child]
    if subject_id:
        cond.append(Question.subject_id == subject_id)
    if start:
        cond.append(Question.occurred_at >= start)
    if end:
        cond.append(Question.occurred_at < end)
    if review_state:
        pending = pending_condition(family, child)
        cond.append(pending if review_state == "pending_review" else ~pending)
    owned = [Link.family_id == family, Link.child_id == child]
    if concept_id:
        owned.append(Link.concept_id == concept_id)
    by_knowledge = group_by == "knowledge"
    group: Any = literal("")
    name: Any = literal(None)
    if unmatched or concept_id:
        matched = (
            select(Link.id)
            .where(*owned, Link.question_id == Question.id)
            .correlate(Question)
            .exists()
        )
        cond.append(~matched if unmatched else matched)
    if by_knowledge:
        related = (
            select(
                Link.question_id.label("qid"),
                Link.concept_id.label("concept"),
                func.min(Link.name).label("name"),
            )
            .where(*owned)
            .group_by(Link.question_id, Link.concept_id)
            .subquery()
        )
        group = func.coalesce(related.c.concept, "")
        name = related.c.name
    subject_check = (
        select(Subject.id)
        .where(Subject.family_id == family, Subject.child_id == child, Subject.id == subject_id)
        .scalar_subquery()
        if subject_id
        else literal(None)
    )
    concept_check = (
        select(Link.concept_id).where(*owned).limit(1).scalar_subquery()
        if concept_id
        else literal(None)
    )
    total, found_subject, found_concept = db.execute(
        select(func.count(), subject_check, concept_check).select_from(Question).where(*cond)
    ).one()
    if found_subject != subject_id or found_concept != concept_id:
        raise NotFoundError("筛选项不存在")
    stmt = (
        select(
            Question.id.label("identity"),
            Question.latest_id,
            Question.subject_id,
            Question.occurred_at,
            Question.revision,
            func.substr(Question.question, 1, 300).label("summary"),
            Detail.revision.label("attempt_revision"),
            Detail.corrected_at,
            pending_condition(family, child).label("pending"),
            group.label("gid"),
            name.label("name"),
        )
        .select_from(Question)
        .join(
            Attempt,
            and_(
                Attempt.family_id == family,
                Attempt.child_id == child,
                Attempt.question_id == Question.id,
                Attempt.id == Question.latest_id,
            ),
        )
        .outerjoin(
            Detail,
            and_(
                Detail.family_id == family,
                Detail.child_id == child,
                Detail.attempt_id == Attempt.id,
            ),
        )
        .where(*cond)
    )
    if by_knowledge:
        stmt = stmt.outerjoin(related, related.c.qid == Question.id)
    stmt = _resume(stmt, scope, db, cursor, group, Question.occurred_at, Question.id)
    rows = db.execute(
        stmt.order_by(
            *([group] if by_knowledge else []), Question.occurred_at.desc(), Question.id.desc()
        ).limit(limit + 1)
    ).all()
    counts = {}
    if by_knowledge and rows:
        counts = {
            k: v
            for k, v in db.execute(
                select(group, func.count())
                .select_from(Question)
                .outerjoin(related, related.c.qid == Question.id)
                .where(*cond, group.in_({r.gid for r in rows[:limit]}))
                .group_by(group)
            )
        }
    page = MistakeCardPage(
        snapshot=digest(scope),
        total_questions=total,
        next_cursor=_next(rows, limit, scope),
        items=[
            MistakeCard(
                mistake_id=r.identity,
                attempt_id=r.latest_id,
                subject_id=r.subject_id,
                summary=r.summary,
                occurred_at=r.occurred_at,
                corrected=r.corrected_at is not None,
                review_state="pending_review" if r.pending else "recorded",
                group_id=r.gid or None,
                group_name=r.name,
                group_count=counts[r.gid] if by_knowledge else 1,
                question_revision=r.revision,
                attempt_revision=r.attempt_revision or r.revision,
            )
            for r in rows[:limit]
        ],
    )
    while len(encoded({"schema_version": "edu.2", "data": page.model_dump(mode="json")})) > 65536:
        size = len(page.items) - 1
        if not size:
            raise NeedsSplit("请缩小查询范围")
        page = page.model_copy(
            update={"items": page.items[:size], "next_cursor": _next(rows, size, scope)}
        )
    return page
