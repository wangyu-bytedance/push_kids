"""Only server-bound actors and the original command may access a learning receipt."""

import sqlite3
from collections.abc import Sequence
from datetime import datetime
from typing import Any, Protocol

from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

from push_kids.knowledge.batch_aggregation import SupportedTarget, group_targets
from push_kids.knowledge.catalog_contracts import KnowledgeScope
from push_kids.knowledge.content_contracts import Poem, SummaryFallback
from push_kids.knowledge.content_templates import (
    compatible_poem_texts,
    content_parts,
    same_observed_points,
    semantic_key,
)
from push_kids.knowledge.education_targets import (
    read_ordinals,
    read_points_page,
    read_support,
    read_support_page,
    read_targets,
)
from push_kids.knowledge.ordered_collections import read_complete_content, read_content_part
from push_kids.learning.education_contracts import (
    Aggregate,
    AggregateDetail,
    AggregatePage,
    Choice,
    ContinueSave,
    DraftChange,
    DraftView,
    LearningConfirm,
    Member,
    MemberPage,
    PointPage,
    ReceiptRef,
    ReceiptRefPage,
    ResolutionPage,
    Reuse,
    SaveLine,
    SaveReceipt,
)
from push_kids.learning.education_models import (
    AggregateEdit,
    AggregateMember,
    AggregateRow,
    SaveLineRow,
)
from push_kids.learning.intake import digest
from push_kids.learning.resolutions import (
    match_reviewed_groups,
    prepare_member,
    project_existing,
    reviewable_proposal,
)
from push_kids.material_analysis import service as material
from push_kids.material_analysis.contracts import ActorScope, Batch, BatchSnapshot
from push_kids.persistence.models import (
    Child,
    Family,
    FamilyMember,
    Subject,
    WeChatActorBinding,
    new_id,
)
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from push_kids.platform.pagination import decode_cursor, encode_cursor


class Operations(Protocol):
    def page_roots(
        self,
        db: Session,
        *,
        family_id: str,
        child_id: str,
        actor_id: str,
        batch_id: str,
        limit: int,
        before: tuple[datetime, str] | None = None,
        row_ids: Sequence[str] | None = None,
    ) -> list[Any]: ...
    def request_payload(self, db: Session, receipt: Any) -> dict: ...
    def claim(
        self,
        db: Session,
        *,
        family_id: str,
        child_id: str,
        actor_id: str,
        operation_id: str,
        command: str,
        resource_id: str,
        method: str,
        path: str,
        payload: dict,
    ) -> Any: ...
    def lookup(
        self, db: Session, *, family_id: str, child_id: str, actor_id: str, operation_id: str
    ) -> Any: ...
    def advance(
        self, db: Session, receipt: Any, *, state: str, response: dict, status: int = 200
    ) -> Any: ...


class StaleRevision(ConflictError):
    code = "stale_revision"


class SelectionConflict(ConflictError):
    code = "selection_conflict"


def authorize(
    db: Session, actor: ActorScope, *, write: bool, existing_learning: bool = False
) -> None:
    """Archived access requires an existing learning resource verified by the caller."""
    _authorized_role(db, actor, write=write, existing_learning=existing_learning)


def _authorized_role(
    db: Session, actor: ActorScope, *, write: bool, existing_learning: bool
) -> str:
    if db.info.get("education_schema_ready") is False:
        raise NotFoundError("当前版本不可用")
    if write:
        begin_sqlite_write(db)
    elif existing_learning and db.get_bind().dialect.name == "sqlite":
        # sqlite3's legacy SELECT mode otherwise mixes two committed draft versions.
        connection = db.connection()
        driver = connection.connection.driver_connection
        if isinstance(driver, sqlite3.Connection) and not driver.in_transaction:
            connection.exec_driver_sql("BEGIN")
    family, child, member = actor.family_id, actor.child_id, actor.actor_id
    family_q = select(Family.id, Family.status).where(Family.id == family)
    row = db.execute(family_q.with_for_update() if write else family_q).first()
    if (row is None and member != "local") or (
        row is not None and tuple(row) != (family, "active")
    ):
        raise ForbiddenError("当前家庭不可用")
    role = "manager"  # Same local family context as platform.context.request_context.
    if member != "local":
        permissions = (
            select(
                FamilyMember.id,
                FamilyMember.family_id,
                FamilyMember.role,
                WeChatActorBinding.family_id,
            )
            .join(WeChatActorBinding, WeChatActorBinding.id == FamilyMember.actor_binding_id)
            .where(
                FamilyMember.id == member,
                FamilyMember.family_id == family,
                FamilyMember.status == "active",
                WeChatActorBinding.family_id == family,
                WeChatActorBinding.status == "active",
            )
        )
        permission = db.execute(permissions.with_for_update() if write else permissions).first()
        roles = {"editor", "manager"} if write else {"editor", "manager", "viewer"}
        if (
            not permission
            or (permission[0], permission[1], permission[3]) != (member, family, family)
            or permission[2] not in roles
        ):
            raise ForbiddenError("当前成员无访问权限")
        role = str(permission[2])
    profile = select(Child.family_id, Child.id).where(
        Child.id == child,
        Child.family_id == family,
        Child.deleting.is_(False),
    )
    if not existing_learning:
        profile = profile.where(Child.active.is_(True))
    if db.execute(profile.with_for_update() if write else profile).first() != (family, child):
        raise NotFoundError("未找到孩子")
    return role


def subject_scope(
    db: Session, actor: ActorScope, subject_id: str, *, lock: bool = False
) -> KnowledgeScope:
    query = select(Subject.family_id, Subject.child_id, Subject.id, Subject.name).where(
        Subject.family_id == actor.family_id,
        Subject.child_id == actor.child_id,
        Subject.id == subject_id,
        Subject.kind == "learning",
        Subject.active.is_(True),
    )
    row = db.execute(query.with_for_update() if lock else query).first()
    if not row or row[:3] != (actor.family_id, actor.child_id, subject_id):
        raise NotFoundError("未找到学习科目")
    return KnowledgeScope(
        family_id=actor.family_id,
        child_id=actor.child_id,
        subject_id=subject_id,
        subject_name=row[3],
    )


def line_rows(
    db: Session, actor: ActorScope, operation_row_id: str, *, chunk: int | None = None
) -> list[SaveLine]:
    query = select(SaveLineRow).where(
        SaveLineRow.family_id == actor.family_id,
        SaveLineRow.child_id == actor.child_id,
        SaveLineRow.operation_row_id == operation_row_id,
    )
    if chunk is not None:
        query = query.where(SaveLineRow.chunk == chunk)
    maximum = 20 if chunk is not None else 100
    rows = db.scalars(
        query.order_by(SaveLineRow.ordinal)
        .limit(maximum + 1)
        .execution_options(populate_existing=True)
    ).all()
    if not rows or len(rows) > maximum:
        raise SelectionConflict("提交明细不完整")
    items = []
    for row in rows:
        if (row.family_id, row.child_id, row.operation_row_id) != (
            actor.family_id,
            actor.child_id,
            operation_row_id,
        ) or bool(row.candidate_id) == bool(row.aggregate_id):
            raise SelectionConflict("提交归属不一致")
        items.append(
            SaveLine.model_validate(
                dict(
                    item_id=row.candidate_id or row.aggregate_id,
                    state=row.state,
                    issue=row.issue,
                    commit_id=row.commit_id,
                    record_id=row.record_id,
                    knowledge_id=row.knowledge_id,
                    occurrence_id=row.occurrence_id,
                    review_id=row.review_id,
                )
            )
        )
    return items


def read_receipt(
    db: Session, registry: Operations, actor: ActorScope, operation_id: str
) -> SaveReceipt:
    authorize(db, actor, write=False, existing_learning=True)
    op = registry.lookup(db, **actor.model_dump(), operation_id=operation_id)
    if (
        not op
        or op.command not in {"confirmLearning", "confirmBackfill", "continueSaving"}
        or not op.response
    ):
        raise NotFoundError("未找到学习收据")
    result = SaveReceipt.model_validate(op.response)
    if op.command == "continueSaving":
        root = registry.lookup(db, **actor.model_dump(), operation_id=result.operation_id)
        if not root or root.command != "confirmLearning" or root.row_id != op.resource_id:
            raise NotFoundError("未找到学习收据")
        return result
    if (result.operation_id, result.revision, result.payload_digest, result.state) != (
        operation_id,
        op.revision,
        op.digest,
        op.state,
    ) or result.items != line_rows(db, actor, op.row_id):
        raise SelectionConflict("提交收据不一致")
    return result


class InvalidCursor(AppError):
    status_code = 422
    code = "invalid_cursor"


def _scope(model, actor: ActorScope):
    return (model.family_id == actor.family_id, model.child_id == actor.child_id)


def batch_counts(db: Session, actor: ActorScope, input_id: str) -> tuple[int, int]:
    a = AggregateRow
    version = (
        select(func.max(a.proposal_revision))
        .where(*_scope(a, actor), a.input_id == input_id)
        .scalar_subquery()
    )
    where = (*_scope(a, actor), a.input_id == input_id, a.proposal_revision == version)
    targets = db.scalar(
        select(func.count(AggregateMember.id))
        .join(a, a.id == AggregateMember.aggregate_id)
        .where(
            *_scope(AggregateMember, actor),
            *where,
            AggregateMember.proposal_revision == a.proposal_revision,
        )
    )
    remaining = db.scalar(
        select(func.count(a.id)).where(
            *where,
            a.state.in_(("proposed", "needs_confirmation", "edited")),
        )
    )
    return int(targets or 0), int(remaining or 0)


def _snapshot(
    db: Session, actor: ActorScope, batch_id: str, revision: int | None, *, lock: bool = False
) -> tuple[str, BatchSnapshot, bool]:
    role = _authorized_role(db, actor, write=lock, existing_learning=True)
    input_id, batch = material.batch_snapshot(
        db, actor, batch_id, revision, lock=lock, counts=lambda db, i: batch_counts(db, actor, i)
    )
    if batch.intake_kind != "learning" or batch.batch_id != batch_id:
        raise NotFoundError("学习批次不存在")
    if revision is not None and batch.revision != revision:
        raise StaleRevision("学习材料已变化")
    return input_id, batch, role in {"manager", "editor"}


def receipt_page(
    db: Session,
    registry: Operations,
    actor: ActorScope,
    batch_id: str,
    revision: int,
    *,
    limit: int = 20,
    cursor: str | None = None,
) -> ReceiptRefPage:
    authorize(db, actor, write=False, existing_learning=True)
    input_id, clock = material.batch_receipt_scope(db, actor, batch_id, revision)
    scope = (
        "learning-receipts-v3",
        actor.family_id,
        actor.child_id,
        actor.actor_id,
        batch_id,
        input_id,
        revision,
        clock,
        "created_at-desc-id-desc",
    )
    before = None
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("分页长度无效")
    try:
        if cursor is not None:
            anchor = decode_cursor(cursor, scope)
            if set(anchor) != {"created_at", "id"} or not all(
                isinstance(v, str) for v in anchor.values()
            ):
                raise ValueError
            stamp = datetime.fromisoformat(str(anchor["created_at"]))
            if stamp.utcoffset() is None:
                raise ValueError
            before = (stamp, str(anchor["id"]))
        rows = registry.page_roots(
            db, **actor.model_dump(), batch_id=batch_id, limit=limit, before=before
        )
    except ValueError:
        raise InvalidCursor("请刷新学习收据") from None
    page = rows[:limit]
    next_cursor = None
    if len(rows) > limit:
        last = page[-1]
        next_cursor = encode_cursor(
            scope, {"created_at": last.created_at.isoformat(), "id": last.row_id}
        )
    return ReceiptRefPage(
        items=[
            ReceiptRef(
                operation_id=row.operation_id,
                revision=row.revision,
                state=row.state,
                created_at=row.created_at,
            )
            for row in page
        ],
        next_cursor=next_cursor,
    )


def _load_members(
    db: Session,
    actor: ActorScope,
    *,
    input_id: str,
    batch_id: str,
    revision: int,
    proposal_revision: int,
    target_ids_by_subject: dict[str, list[str]],
    lock: bool,
):
    all_ids = [key for ids in target_ids_by_subject.values() for key in ids]
    if (
        not 1 <= len(all_ids) <= 400
        or len(set(all_ids)) != len(all_ids)
        or not all(target_ids_by_subject.values())
    ):
        raise SelectionConflict("请核对目标数量")
    members: list[SupportedTarget] = []
    scopes = {}
    for sid, ids in target_ids_by_subject.items():
        scope = subject_scope(db, actor, sid, lock=lock)
        scopes[sid] = scope
        ordinals = read_ordinals(
            db, scope, input_id=input_id, proposal_revision=proposal_revision, target_ids=ids
        )
        for start in range(0, len(ids), 20):
            selected = ids[start : start + 20]
            targets = read_targets(
                db,
                scope,
                input_id=input_id,
                proposal_revision=proposal_revision,
                target_ids=selected,
            )
            edges = read_support(
                db,
                scope,
                input_id=input_id,
                proposal_revision=proposal_revision,
                target_ids=selected,
            )
            for tid, (target, result, stored) in targets.items():
                view, content = read_complete_content(
                    db, actor.family_id, actor.child_id, target.content_id
                )
                verified = None
                if (
                    not isinstance(view.content, SummaryFallback)
                    and not view.read_only
                    and not view.issue
                    and same_observed_points(view.observed_points, target.focus)
                ):
                    content_parts(
                        content,
                        content_id=target.content_id,
                        revision=view.content_revision,
                        source_ids=target.source_ids,
                        points=target.focus,
                        unknown_fields=view.unknown_fields,
                        unasked_fields=view.unasked_fields,
                    )
                    verified = semantic_key(
                        scope.subject_name,
                        content,
                        target=target,
                        unknown_fields=view.unknown_fields,
                    )
                if stored is not None and verified != stored:
                    raise SelectionConflict("知识内容与原目标不一致")
                members.append(
                    SupportedTarget(
                        target,
                        result,
                        verified,
                        tuple(edges[tid]),
                        ordinals[tid],
                        view.content_revision,
                        content if isinstance(content, Poem) else None,
                    )
                )
    sources = sorted({sid for member in members for sid in member.target.source_ids})
    if not 1 <= len(sources) <= 2000:
        raise SelectionConflict("目标来源数量异常")
    owners = {}
    for start in range(0, len(sources), 400):
        owners.update(
            material.source_owners(
                db, actor, batch_id, revision, sources[start : start + 400], lock=lock
            )
        )
    groups = group_targets(members, batch_id=batch_id, revision=revision, owners=owners)
    _check_poem_history(db, actor, members)
    for sid, scope in scopes.items():
        match_reviewed_groups(
            db,
            actor,
            scope,
            input_id,
            proposal_revision,
            [g for g in groups if g[0].target.subject_id == sid],
            owners,
        )
    return groups, owners


def _check_poem_history(db: Session, actor: ActorScope, members: list[SupportedTarget]) -> None:
    from push_kids.learning.education_models import LearningEvent, OccurrenceSource

    works: dict[tuple[str, str], list[Poem]] = {}
    for member in members:
        if member.poem and member.semantic:
            works.setdefault((member.target.subject_id, member.semantic), []).append(member.poem)
    for (subject, key), texts in works.items():
        event, source = LearningEvent, OccurrenceSource
        ids = db.scalars(
            select(source.content_id)
            .distinct()
            .join(event, event.occurrence_id == source.occurrence_id)
            .where(
                *_scope(source, actor),
                *_scope(event, actor),
                event.active.is_(True),
                event.subject_id == subject,
                event.semantic_key == key,
            )
            .order_by(source.content_id)
            .limit(401)
        ).all()
        if len(ids) + len(texts) > 400:
            raise SelectionConflict("同一版本的诗稿需要进一步复核")
        for cid in ids:
            _, work = read_complete_content(db, actor.family_id, actor.child_id, cid)
            if not isinstance(work, Poem) or semantic_key("语文", work) != key:
                raise SelectionConflict("历史诗文版本不一致")
            texts.append(work)
        if not compatible_poem_texts(texts):
            raise SelectionConflict("当前诗文与已学版本冲突")


def _detail(group: list[SupportedTarget], aggregate_id: str) -> AggregateDetail:
    first = group[0]
    target, result = first.target, first.result
    candidate_ids = {c.candidate_id for m in group for c in m.result.candidates}
    candidates = {c.candidate_id: c for c in result.candidates}
    if set(candidates) != candidate_ids or any(
        candidates.get(c.candidate_id) != c for m in group for c in m.result.candidates
    ):
        candidates = {}
    if all(m.review_binding for m in group):
        binding = digest([aggregate_id, [m.review_binding for m in group]])[:32]
        candidates = {binding: result.candidates[0].model_copy(update={"candidate_id": binding})}
    elif result.resolution == "existing_equivalent":
        # A stored menu cannot authorize itself when its scoped mapping or evidence fails.
        candidates = {}
    ready = (
        first.semantic
        and result.identity_state == "equivalent"
        and result.canonical_id
        and len(candidates) == 1
    )
    return AggregateDetail(
        aggregate_id=aggregate_id,
        subject_id=target.subject_id,
        kind=target.kind,
        name=target.object,
        canonical_id=result.canonical_id,
        resolution=result.resolution,
        origin=result.origin.kind,
        lookup=result.origin.lookup,
        member_count=len(group),
        source_count=len({sid for m in group for sid in m.target.source_ids}),
        question_count=len({qid for m in group for qid in m.target.question_ids}),
        focus_count=sum(len(m.target.focus) for m in group),
        draft_revision=0,
        state="proposed" if ready else "needs_confirmation",
        goal=target.goal,
        boundary=target.boundary,
        content_id=target.content_id,
        candidates=list(candidates.values()),
        editable_fields=["name", "goal", "boundary", "content"]
        if len(group) == 1
        and result.resolution == "needs_definition_confirmation"
        and result.origin.kind in {"parent_manual", "ai_personal"}
        else [],
        difference=result.origin.difference,
        content_revision=first.content_revision,
    )


def _manifest(
    db: Session, actor: ActorScope, input_id: str, proposal_revision: int
) -> tuple[tuple[int, str, str], ...]:
    from push_kids.knowledge.education_targets import read_target_manifest

    declared = read_target_manifest(
        db, actor.family_id, actor.child_id, input_id=input_id, proposal_revision=proposal_revision
    )
    if not 1 <= len(declared) <= 400:
        raise SelectionConflict("请核对已登记的目标")
    if any(i != ordinal for i, (ordinal, _, _) in enumerate(declared, 1)):
        raise SelectionConflict("目标登记顺序不完整")
    return declared


def _require_complete_publication(
    db: Session, actor: ActorScope, input_id: str, batch: BatchSnapshot
) -> tuple[tuple[int, str, str], ...]:
    expected = _manifest(db, actor, input_id, batch.proposal_revision)
    pairs = {(sid, tid) for _, sid, tid in expected}
    a, m = AggregateRow, AggregateMember
    rows = db.execute(
        select(a.subject_id, m.target_id)
        .join(m, m.aggregate_id == a.id)
        .where(
            *_scope(a, actor),
            *_scope(m, actor),
            a.input_id == input_id,
            a.proposal_revision == batch.proposal_revision,
            m.proposal_revision == a.proposal_revision,
            a.state != "stale",
        )
        .limit(401)
        .with_for_update()
    ).all()
    if len(rows) != len(pairs) or set(rows) != pairs:
        raise SelectionConflict("已发布的目标不完整，请重新核对")
    return expected


def publish_aggregates(
    db: Session,
    actor: ActorScope,
    *,
    input_id: str,
    batch_id: str,
    revision: int,
    proposal_revision: int,
    target_ids_by_subject: dict[str, list[str]],
) -> list[AggregateDetail]:
    """10 publishes the version and bumps the cancellation clock in this transaction."""
    active, batch, _ = _snapshot(db, actor, batch_id, revision, lock=True)
    if active != input_id or proposal_revision not in (
        batch.proposal_revision,
        batch.proposal_revision + 1,
    ):
        raise StaleRevision("输入版本不一致")
    ordered: dict[str, list[str]] = {}
    for _, subject_id, tid in _manifest(db, actor, input_id, proposal_revision):
        ordered.setdefault(subject_id, []).append(tid)
    # Input collections are unordered. Only the registration ledger defines presentation order.
    if set(ordered) != set(target_ids_by_subject) or any(
        len(ids) != len(target_ids_by_subject[sid]) or set(ids) != set(target_ids_by_subject[sid])
        for sid, ids in ordered.items()
    ):
        raise SelectionConflict("提案与已登记目标不一致")
    groups, _ = _load_members(
        db,
        actor,
        input_id=input_id,
        batch_id=batch_id,
        revision=revision,
        proposal_revision=proposal_revision,
        target_ids_by_subject=ordered,
        lock=True,
    )
    tenant = dict(
        family_id=actor.family_id, child_id=actor.child_id, proposal_revision=proposal_revision
    )
    summaries = []
    rows = []
    links: list[dict] = []
    for group in groups:
        detail = _detail(group, new_id())
        summaries.append(detail)
        rows.append(
            dict(
                **tenant,
                id=detail.aggregate_id,
                input_id=input_id,
                first_order=group[0].order[0] * 401 + group[0].ordinal,
                subject_id=detail.subject_id,
                semantic_key=group[0].semantic,
                concept_id=detail.canonical_id,
                state=detail.state,
                summary=detail.model_dump_json(),
            )
        )
        links.extend(
            dict(**tenant, aggregate_id=detail.aggregate_id, target_id=m.target.target_id)
            for m in group
        )
    db.execute(insert(AggregateRow), rows)
    db.execute(insert(AggregateMember), links)
    return summaries


def _rows(actor: ActorScope, input_id: str, batch: BatchSnapshot, *, include_edits: bool):
    query = (
        select(AggregateRow)
        .where(
            *_scope(AggregateRow, actor),
            AggregateRow.input_id == input_id,
            AggregateRow.proposal_revision == batch.proposal_revision,
            AggregateRow.state != "stale",
        )
        .execution_options(populate_existing=True)
    )
    if not include_edits:
        # An edit replaces the stored summary, including the name and content pointer.
        # Scope the page before anchor validation and LIMIT, including after a role change.
        query = query.where(AggregateRow.state.in_(("proposed", "needs_confirmation", "accepted")))
    return query


def _checked_detail(row: AggregateRow) -> AggregateDetail:
    detail = AggregateDetail.model_validate_json(row.summary)
    if (detail.aggregate_id, detail.subject_id, detail.canonical_id, detail.state) != (
        row.id,
        row.subject_id,
        row.concept_id,
        row.state,
    ):
        raise SelectionConflict("聚合摘要已变化")
    return detail


def _aggregate(
    db: Session,
    actor: ActorScope,
    input_id: str,
    batch: BatchSnapshot,
    aggregate_id: str,
    *,
    include_edits: bool,
    lock: bool = False,
) -> AggregateRow:
    query = _rows(actor, input_id, batch, include_edits=include_edits).where(
        AggregateRow.id == aggregate_id
    )
    row = db.scalar(query.with_for_update() if lock else query)
    if not row or (row.id, row.family_id, row.child_id, row.input_id) != (
        aggregate_id,
        actor.family_id,
        actor.child_id,
        input_id,
    ):
        raise NotFoundError("核对项不可用")
    return row


def preview(
    db: Session,
    actor: ActorScope,
    batch_id: str,
    revision: int,
    *,
    subject_id: str | None = None,
    limit: int = 20,
    cursor: str | None = None,
) -> AggregatePage:
    input_id, batch, include_edits = _snapshot(db, actor, batch_id, revision)
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("分页长度无效")
    scope = (
        "aggregate",
        actor.family_id,
        actor.child_id,
        actor.actor_id,
        batch_id,
        input_id,
        revision,
        batch.proposal_revision,
        batch.cancel_revision,
        subject_id,
        include_edits,
    )
    query = _rows(actor, input_id, batch, include_edits=include_edits)
    if subject_id:
        subject_scope(db, actor, subject_id)
        query = query.where(AggregateRow.subject_id == subject_id)
    if cursor is not None:
        try:
            anchor = decode_cursor(cursor, scope)
            if (
                set(anchor) != {"order", "id"}
                or type(anchor["order"]) is not int
                or not isinstance(anchor["id"], str)
            ):
                raise ValueError
            row = db.scalar(query.where(AggregateRow.first_order == anchor["order"]))
            if not row or row.id != anchor["id"]:
                raise ValueError
            query = query.where(AggregateRow.first_order > row.first_order)
        except ValueError:
            raise InvalidCursor("请刷新学习目标") from None
    rows = db.scalars(
        query.order_by(AggregateRow.first_order, AggregateRow.id).limit(limit + 1)
    ).all()
    items: list[Aggregate] = []
    for row in rows[:limit]:
        if (row.family_id, row.child_id, row.input_id) != (
            actor.family_id,
            actor.child_id,
            input_id,
        ):
            raise NotFoundError("核对项不可用")
        detail = _checked_detail(row)
        items.append(
            Aggregate.model_validate(detail.model_dump(include=set(Aggregate.model_fields)))
        )
    next_cursor = None
    if len(rows) > limit:
        last = rows[limit - 1]
        next_cursor = encode_cursor(scope, {"order": last.first_order, "id": last.id})
    return AggregatePage(snapshot=digest(scope), items=items, next_cursor=next_cursor)


def _member_ids(db: Session, actor: ActorScope, row: AggregateRow) -> list[str]:
    ids = list(
        db.scalars(
            select(AggregateMember.target_id)
            .where(
                *_scope(AggregateMember, actor),
                AggregateMember.aggregate_id == row.id,
                AggregateMember.proposal_revision == row.proposal_revision,
            )
            .order_by(AggregateMember.target_id)
            .limit(401)
        )
    )
    if len(ids) != _checked_detail(row).member_count or not ids:
        raise SelectionConflict("聚合成员已变化")
    return ids


def _edit_row(db: Session, actor: ActorScope, row: AggregateRow) -> AggregateEdit | None:
    return db.scalar(
        select(AggregateEdit)
        .where(
            *_scope(AggregateEdit, actor),
            AggregateEdit.aggregate_id == row.id,
        )
        .execution_options(populate_existing=True)
    )


def _draft(db: Session, actor: ActorScope, row: AggregateRow, batch: BatchSnapshot) -> DraftView:
    edit = _edit_row(db, actor, row)
    patch = DraftChange.model_validate_json(edit.patch) if edit and edit.patch else None
    return DraftView(
        expected_revision=batch.revision,
        expected_proposal_revision=batch.proposal_revision,
        expected_draft_revision=edit.revision if edit else 0,
        current=patch.edit if patch else None,
        stale=bool(
            edit
            and (
                edit.state == "stale"
                or edit.expected_input != batch.revision
                or edit.expected_proposal != batch.proposal_revision
            )
        ),
    )


def aggregate_view(
    db: Session,
    actor: ActorScope,
    batch_id: str,
    revision: int,
    aggregate_id: str,
    *,
    section: str = "detail",
    limit: int = 20,
    cursor: str | None = None,
):
    input_id, batch, include_edits = _snapshot(db, actor, batch_id, revision)
    if section == "draft" and not include_edits:
        raise ForbiddenError("当前成员无权读取编辑副本")
    row = _aggregate(db, actor, input_id, batch, aggregate_id, include_edits=include_edits)
    detail = _checked_detail(row)
    if section == "detail":
        return detail
    if section == "draft":
        return _draft(db, actor, row, batch)
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("分页长度无效")
    scope = (
        section,
        actor.family_id,
        actor.child_id,
        actor.actor_id,
        batch_id,
        input_id,
        revision,
        batch.proposal_revision,
        batch.cancel_revision,
        aggregate_id,
        detail.draft_revision,
        include_edits,
    )
    ids = _member_ids(db, actor, row)
    subject = subject_scope(db, actor, row.subject_id)
    after = None
    values: dict[tuple, Any] = {}
    keys: list[tuple]
    try:
        if cursor is not None:
            anchor = decode_cursor(cursor, scope)
            if set(anchor) != {"key"} or not isinstance(anchor["key"], list):
                raise ValueError
            after = tuple(anchor["key"])
        if section == "resolutions":
            start = 0
            if after is not None:
                if len(after) != 1 or after[0] not in ids:
                    raise ValueError
                start = ids.index(after[0]) + 1
            keys = [(key,) for key in ids[start : start + limit + 1]]
            for offset in range(0, min(limit, len(keys)), 20):
                part = read_targets(
                    db,
                    subject,
                    input_id=input_id,
                    proposal_revision=batch.proposal_revision,
                    target_ids=[key[0] for key in keys[offset : min(limit, offset + 20)]],
                )
                for tid, (_, result, _) in part.items():
                    if (
                        detail.resolution == "existing_equivalent"
                        and detail.canonical_id
                        and reviewable_proposal(result)
                        and result.canonical_id in (None, detail.canonical_id)
                    ):
                        result = project_existing(result, detail.canonical_id, detail.candidates)
                    values[(tid,)] = result
        elif section == "points":
            values = dict(
                read_points_page(
                    db,
                    subject,
                    input_id=input_id,
                    proposal_revision=batch.proposal_revision,
                    target_ids=ids,
                    limit=limit,
                    after=after,
                )
            )
            keys = list(values)
        elif section == "members":
            edges = read_support_page(
                db,
                subject,
                input_id=input_id,
                proposal_revision=batch.proposal_revision,
                target_ids=ids,
                limit=limit,
                after=after,
            )
            keys = [key for key, _ in edges]
            owners = (
                material.source_owners(
                    db, actor, batch_id, revision, sorted({e[2] for _, e in edges})
                )
                if edges
                else {}
            )
            for edge_key, (_, physical, sid, order, code, group) in edges:
                if owners[sid][1:] != (physical, order):
                    raise SelectionConflict("题目来源不一致")
                values[edge_key] = Member(
                    target_id=edge_key[1],
                    question_id=owners[sid][0],
                    source_id=sid,
                    reading_order=order,
                    revision=revision,
                    point_code=code,
                    support_group=group,
                )
        else:
            raise NotFoundError("核对项不可用")
    except ValueError:
        raise InvalidCursor("请刷新核对项") from None
    selected = keys[:limit]
    items = []
    used = 0
    for key in selected:
        item = values[key]
        used += len(item.model_dump_json().encode()) + 1
        if used > 62000:
            break
        items.append(item)
    if selected and not items:
        raise SelectionConflict("核对项过大")
    next_cursor = (
        encode_cursor(scope, {"key": selected[len(items) - 1]}) if len(items) < len(keys) else None
    )
    page = {"resolutions": ResolutionPage, "points": PointPage, "members": MemberPage}[section]
    return page(snapshot=digest(scope), items=items, next_cursor=next_cursor)


def save_draft(
    db: Session,
    registry: Operations,
    actor: ActorScope,
    batch_id: str,
    aggregate_id: str,
    operation_id: str,
    change: DraftChange,
) -> Batch:
    try:
        result = _write_draft(db, registry, actor, batch_id, aggregate_id, operation_id, change)
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise


def _automatic_allowed(db: Session, actor: ActorScope, input_id: str, batch: BatchSnapshot) -> bool:
    """Only a completed analysis can start auto-save. A saved slice can leave it partial."""
    from push_kids.learning.education_models import LearningEvent

    if (
        batch.issue is not None
        or batch.continuation is not None
        or batch.phase not in ("ready", "partial")
        or not batch.proposal_revision
        or not batch.processed_units
    ):
        return False
    if batch.phase == "partial":
        # A partial scan must not impersonate partial persistence, even with a missing issue.
        saved = db.scalar(
            select(LearningEvent.id)
            .join(SaveLineRow, SaveLineRow.occurrence_id == LearningEvent.occurrence_id)
            .join(AggregateRow, AggregateRow.id == SaveLineRow.aggregate_id)
            .where(
                *_scope(LearningEvent, actor),
                *_scope(SaveLineRow, actor),
                *_scope(AggregateRow, actor),
                LearningEvent.submission_id == batch.batch_id,
                LearningEvent.active.is_(True),
                SaveLineRow.commit_id == LearningEvent.commit_id,
                SaveLineRow.state == "accepted",
                AggregateRow.input_id == input_id,
                AggregateRow.proposal_revision == batch.proposal_revision,
                AggregateRow.state == "accepted",
            )
            .limit(1)
            .with_for_update()
        )
        if not saved:
            return False
    manifest = _require_complete_publication(db, actor, input_id, batch)
    return (
        material.get_authorization(
            db, actor, batch.batch_id, batch.revision, target_manifest=manifest
        )
        == "auto"
    )


def _auto_operation_id(actor: ActorScope, batch: BatchSnapshot, input_id: str, ordinal: int) -> str:
    # Includes the server-only random input row ID. Never infer authorization from a prefix.
    return "auto-" + digest(
        [
            actor.family_id,
            actor.child_id,
            actor.actor_id,
            batch.batch_id,
            input_id,
            batch.revision,
            batch.proposal_revision,
            ordinal,
        ]
    )


def auto_confirm(
    db: Session,
    registry: Operations,
    actor: ActorScope,
    batch_id: str,
    revision: int,
    proposal_revision: int,
) -> list[SaveReceipt]:
    """After publication, recheck original consent. Never take over a pending parent operation."""
    if db.in_transaction():
        raise SelectionConflict("请先提交已发布的提案")
    try:
        input_id, batch, _ = _snapshot(db, actor, batch_id, revision, lock=True)
        if batch.proposal_revision != proposal_revision:
            raise StaleRevision("提案已变化")
        if batch.phase == "committed":
            return []
        if not _automatic_allowed(db, actor, input_id, batch):
            return []
        rows = db.scalars(
            _rows(actor, input_id, batch, include_edits=True)
            .where(
                AggregateRow.state.in_(("proposed", "accepted")),
                AggregateRow.concept_id.is_not(None),
                AggregateRow.semantic_key.is_not(None),
            )
            .order_by(AggregateRow.first_order, AggregateRow.id)
            .limit(401)
            .with_for_update()
        ).all()
        if len(rows) > 400:
            raise SelectionConflict("提案数量异常")
        choices = []
        accepted = set()
        for row in rows:
            if row.state == "accepted":
                accepted.add(row.id)
            detail = _checked_detail(row)
            if (
                detail.draft_revision
                or detail.resolution != "existing_equivalent"
                or len(detail.candidates) != 1
                or not row.concept_id
            ):
                continue
            choices.append(
                Choice(
                    aggregate_id=row.id,
                    expected_draft_revision=0,
                    definition_decision=Reuse(
                        action="reuse", candidate_id=detail.candidates[0].candidate_id
                    ),
                )
            )
        results = []
        for start in range(0, len(choices), 100):
            eligible = [
                choice
                for choice in choices[start : start + 100]
                if choice.aggregate_id not in accepted
            ]
            if not eligible:
                continue
            body = LearningConfirm(
                expected_revision=revision,
                expected_proposal_revision=proposal_revision,
                confirmed_learned=True,
                selections=eligible,
            )
            key = _auto_operation_id(actor, batch, input_id, start // 100)
            existing = registry.lookup(db, **actor.model_dump(), operation_id=key)
            if existing:
                if existing.resource_id != batch_id or existing.command != "confirmLearning":
                    raise SelectionConflict("操作号冲突")
                results.append(read_receipt(db, registry, actor, key))
                continue
            results.append(
                confirm_learning(db, registry, actor, batch_id, key, body, automatic=True)
            )
        return results
    finally:
        db.rollback()


def purge_education(db: Session, family_id: str, child_id: str | None) -> None:
    """Participation only, after the deletion owner locks and authorizes a frozen scope."""
    from sqlalchemy import delete

    from push_kids.learning.education_models import CoverageClock, LearningEvent, OccurrenceSource

    if db.info.get("education_schema_ready") is False:
        return
    if not family_id or child_id == "":
        raise SelectionConflict("清理范围无效")
    if child_id is None:
        frozen = (
            db.scalar(
                select(Family.id)
                .where(Family.id == family_id, Family.status == "deleting")
                .with_for_update()
            )
            == family_id
        )
    else:
        frozen = db.execute(
            select(Child.family_id, Child.id)
            .where(Child.id == child_id, Child.family_id == family_id, Child.deleting.is_(True))
            .with_for_update()
        ).first() == (family_id, child_id)
    if not frozen:
        raise SelectionConflict("清理范围尚未冻结")
    for model in (
        SaveLineRow,
        OccurrenceSource,
        LearningEvent,
        AggregateEdit,
        AggregateMember,
        AggregateRow,
        CoverageClock,
    ):
        stmt = delete(model).where(model.family_id == family_id)
        if child_id is not None:
            stmt = stmt.where(model.child_id == child_id)
        db.execute(stmt.execution_options(synchronize_session=False))


def occurrence_sources(
    db: Session,
    actor: ActorScope,
    occurrence_id: str,
    *,
    limit: int = 20,
    cursor: str | None = None,
):
    from push_kids.knowledge.education_targets import read_occurrence_support
    from push_kids.learning.education_contracts import LearnedEvidence, LearnedEvidencePage
    from push_kids.learning.education_models import LearningEvent, OccurrenceSource
    from push_kids.learning.intake_models import LearningCommitReceipt
    from push_kids.persistence.models import (
        KnowledgeItem,
        KnowledgeOccurrence,
        LearningRecord,
        LearningSubmission,
    )

    authorize(db, actor, write=False, existing_learning=True)
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("分页长度无效")
    event, line, occ, record, commit = (
        LearningEvent,
        SaveLineRow,
        KnowledgeOccurrence,
        LearningRecord,
        LearningCommitReceipt,
    )
    bound = db.execute(
        select(event, commit.input_revision, line.aggregate_id, line.candidate_id)
        .select_from(event)
        .join(occ, occ.id == event.occurrence_id)
        .join(record, record.id == occ.learning_record_id)
        .join(KnowledgeItem, KnowledgeItem.id == occ.knowledge_item_id)
        .join(commit, commit.id == event.commit_id)
        .join(line, line.occurrence_id == occ.id)
        .join(LearningSubmission, LearningSubmission.id == event.submission_id)
        .where(
            *_scope(event, actor),
            *_scope(line, actor),
            *_scope(record, actor),
            *_scope(KnowledgeItem, actor),
            *_scope(commit, actor),
            *_scope(LearningSubmission, actor),
            occ.family_id == actor.family_id,
            event.occurrence_id == occurrence_id,
            event.active.is_(True),
            record.subject_id == event.subject_id,
            record.submission_id == event.submission_id,
            commit.submission_id == event.submission_id,
            line.record_id == record.id,
            line.state == "accepted",
            line.commit_id == event.commit_id,
            line.knowledge_id == KnowledgeItem.id,
            KnowledgeItem.subject_id == event.subject_id,
            KnowledgeItem.identity_key == event.identity_key,
            LearningSubmission.intake_kind == "learning",
        )
        .limit(2)
    ).all()
    if len(bound) != 1:
        raise NotFoundError("未找到已学来源")
    saved, revision, aggregate_id, candidate_id = bound[0]
    if (saved.family_id, saved.child_id, saved.occurrence_id) != (
        actor.family_id,
        actor.child_id,
        occurrence_id,
    ):
        raise NotFoundError("未找到已学来源")
    scope = subject_scope(db, actor, saved.subject_id)
    filters = (
        "learning-occurrence",
        actor.family_id,
        actor.child_id,
        actor.actor_id,
        occurrence_id,
        saved.submission_id,
        revision,
        saved.commit_id,
    )
    if candidate_id and not aggregate_id and saved.origin == "parent_textbook_backfill":
        if cursor is not None:
            raise InvalidCursor("无题目来源")
        return LearnedEvidencePage(snapshot=digest(filters), items=[], next_cursor=None)
    aggregate = db.scalar(
        select(AggregateRow).where(
            *_scope(AggregateRow, actor),
            AggregateRow.id == aggregate_id,
            AggregateRow.state == "accepted",
            AggregateRow.subject_id == saved.subject_id,
            AggregateRow.semantic_key == saved.semantic_key,
        )
    )
    if not aggregate or aggregate.id != aggregate_id or candidate_id:
        raise NotFoundError("未找到已学来源")
    source = OccurrenceSource
    query = select(source).where(*_scope(source, actor), source.occurrence_id == occurrence_id)
    if cursor is not None:
        try:
            anchor = decode_cursor(cursor, filters)
            key = anchor.get("id")
            if set(anchor) != {"id"} or not isinstance(key, str):
                raise ValueError
            match = db.scalar(query.where(source.id == key))
            if not match or match.id != key:
                raise ValueError
            query = query.where(source.id > key)
        except ValueError:
            raise InvalidCursor("请刷新已学来源") from None
    rows = db.scalars(query.order_by(source.id).limit(limit + 1)).all()
    page = rows[:limit]
    if not page:
        raise NotFoundError("未找到已学来源")
    support = read_occurrence_support(db, scope, support_ids=[r.support_id for r in page])
    ids = set(_member_ids(db, actor, aggregate))
    if any(data[0] != aggregate.input_id or data[1] not in ids for data in support.values()):
        raise NotFoundError("来源不属于这次学习")
    owners = material.learning_history_sources(
        db,
        actor,
        input_id=aggregate.input_id,
        sources=sorted({(data[3], data[2]) for data in support.values()}),
    )
    result = []
    for row in page:
        _, _, _, sid, order, code, group = support[row.support_id]
        qid, source_revision, ordinal = owners[sid]
        if (
            source_revision != revision
            or not row.id.startswith(f"{order:03d}{ordinal:03d}")
            or bool(row.point_id) != bool(code)
            or (row.family_id, row.child_id, row.occurrence_id)
            != (actor.family_id, actor.child_id, occurrence_id)
        ):
            raise NotFoundError("来源已变化")
        result.append(
            LearnedEvidence(
                batch_id=saved.submission_id,
                revision=revision,
                question_id=qid,
                source_id=sid,
                occurrence_id=occurrence_id,
                point_id=row.point_id,
                support_group=group,
            )
        )
    next_cursor = encode_cursor(filters, {"id": page[-1].id}) if len(rows) > limit else None
    return LearnedEvidencePage(snapshot=digest(filters), items=result, next_cursor=next_cursor)


def _require_unclaimed(db: Session, actor: ActorScope, ids: list[str]) -> None:
    if db.scalar(
        select(SaveLineRow.id)
        .where(
            *_scope(SaveLineRow, actor),
            SaveLineRow.aggregate_id.in_(ids),
            SaveLineRow.state == "pending",
        )
        .limit(1)
        .with_for_update()
    ):
        raise SelectionConflict("核对项正在保存，请先处理原收据")


def _write_draft(
    db: Session,
    registry: Operations,
    actor: ActorScope,
    batch_id: str,
    aggregate_id: str,
    operation_id: str,
    change: DraftChange,
) -> Batch:
    input_id, batch, _ = _snapshot(db, actor, batch_id, None, lock=True)
    prefix = f"/api/v1/children/{actor.child_id}/education/batches/{batch_id}"
    path = f"{prefix}/aggregates/{aggregate_id}/draft"
    payload = change.model_dump(mode="json")
    for key in ("target_ids", "aggregate_ids"):
        if key in payload["edit"]:
            payload["edit"][key].sort()
    op = registry.claim(
        db,
        **actor.model_dump(),
        operation_id=operation_id,
        command="editAggregate",
        resource_id=aggregate_id,
        method="PUT",
        path=path,
        payload=payload,
    )
    if op.replayed:
        return Batch.model_validate(op.response)
    if (
        batch.phase not in ("ready", "partial")
        or batch.revision != change.expected_revision
        or batch.proposal_revision != change.expected_proposal_revision
    ):
        raise StaleRevision("提案已更新")
    row = _aggregate(db, actor, input_id, batch, aggregate_id, include_edits=True, lock=True)
    detail = _checked_detail(row)
    _require_unclaimed(db, actor, [aggregate_id])
    prior = _edit_row(db, actor, row)
    if (
        row.state in {"accepted", "stale"}
        or detail.draft_revision != change.expected_draft_revision
        or detail.draft_revision != (prior.revision if prior else 0)
    ):
        raise StaleRevision("核对项已更新")
    edit = change.edit
    if edit.action != "edit" and change.expected_content_revision is not None:
        raise ValueError("此操作不修改内容")
    patch: str | None = change.model_dump_json()
    if edit.action == "exclude":
        if row.state == "excluded":
            raise SelectionConflict("已排除该项")
        # Exclusion is reversible. Retain any previous content patch verbatim.
        if prior and prior.patch:
            patch = prior.patch
        row.state = "excluded"
    elif edit.action == "restore":
        if row.state != "excluded":
            raise SelectionConflict("核对项未排除")
        if (
            prior
            and prior.patch
            and DraftChange.model_validate_json(prior.patch).edit.action != "exclude"
        ):
            patch = prior.patch
            row.state = "edited"
        else:
            row.state = (
                "needs_confirmation" if detail.resolution != "existing_equivalent" else "proposed"
            )
            patch = None
    elif edit.action == "merge":
        from push_kids.learning.edit_drafts import merge_members

        if aggregate_id in edit.aggregate_ids or not row.concept_id or not row.semantic_key:
            raise SelectionConflict("只能合并已核等价目标")
        others = [
            _aggregate(db, actor, input_id, batch, k, include_edits=True, lock=True)
            for k in sorted(edit.aggregate_ids)
        ]
        _require_unclaimed(db, actor, edit.aggregate_ids)
        combined = []
        for current in [row, *others]:
            card = _checked_detail(current)
            overlay = _draft(db, actor, current, batch)
            if (
                current.state not in {"proposed", "edited"}
                or current.subject_id != row.subject_id
                or current.semantic_key != row.semantic_key
                or current.concept_id != row.concept_id
                or card.resolution != "existing_equivalent"
                or len(card.candidates) != 1
                or len(detail.candidates) != 1
                or card.candidates[0].name != detail.candidates[0].name
                or card.candidates[0].difference != detail.candidates[0].difference
                or overlay.stale
                or (overlay.current and overlay.current.action not in {"merge", "split"})
            ):
                raise SelectionConflict("只可合并同科目已复核的等价目标")
            choice = Choice(
                aggregate_id=current.id,
                expected_draft_revision=card.draft_revision,
                definition_decision=Reuse(
                    action="reuse", candidate_id=card.candidates[0].candidate_id
                ),
            )
            _, members, _ = _prepare_item(db, actor, batch, current, choice)
            combined.extend(members)
        combined.sort(key=lambda m: m.order)
        if len(combined) > 400 or len({m.target.target_id for m in combined}) != len(combined):
            raise SelectionConflict("合并成员无效")
        _check_poem_history(db, actor, combined)
        merge_members(db, actor, row, others, combined[0])
        detail = _detail(combined, row.id).model_copy(
            update={"draft_revision": detail.draft_revision}
        )
        row.state = "edited"
    elif edit.action in {"edit", "split"}:
        from push_kids.learning.edit_drafts import edited_member, split_members

        if row.state == "excluded":
            raise SelectionConflict("请先恢复核对项")
        ids = _member_ids(db, actor, row)
        groups, _ = _load_members(
            db,
            actor,
            input_id=input_id,
            batch_id=batch_id,
            revision=batch.revision,
            proposal_revision=batch.proposal_revision,
            target_ids_by_subject={row.subject_id: ids},
            lock=True,
        )
        if len(groups) != 1 or groups[0][0].result.canonical_id != row.concept_id:
            raise SelectionConflict("聚合依据已变化")
        group = groups[0]
        if edit.action == "split":
            selected = set(edit.target_ids)
            if not selected < set(ids) or not selected:
                raise SelectionConflict("拆分须选择部分真实成员")
            retained = [m for m in group if m.target.target_id not in selected]
            moved = [m for m in group if m.target.target_id in selected]
            split_members(db, actor, row, change, retained[0], moved[0], _detail(moved, new_id()))
            detail = _detail(retained, row.id).model_copy(
                update={"draft_revision": detail.draft_revision}
            )
        elif edit.action == "edit":
            if change.expected_content_revision != detail.content_revision:
                raise StaleRevision("内容已变化")
            if len(group) != 1 or not detail.editable_fields:
                raise SelectionConflict("请先拆开目标再修改")
            scope = subject_scope(db, actor, row.subject_id, lock=True)
            member = edited_member(db, scope, group[0], detail, edit, create=True)
            if member.semantic != row.semantic_key:
                raise SelectionConflict("知识归属变化，请重新查证")
            detail = _detail([member], row.id).model_copy(
                update={"draft_revision": detail.draft_revision}
            )
        row.state = "edited"
    elif edit.action == "choose":
        if (
            prior
            and prior.patch
            and DraftChange.model_validate_json(prior.patch).edit.action == "edit"
        ):
            raise SelectionConflict("已编辑内容需要重新查证")
        if row.state == "excluded" or edit.candidate_id not in {
            c.candidate_id for c in detail.candidates
        }:
            raise SelectionConflict("候选不可用")
        row.state = "edited"
    else:
        raise SelectionConflict("需要重新核对目标和依据")
    material.bump_cancel(
        db, actor, batch_id, batch.revision, expected_cancel_revision=batch.cancel_revision
    )
    detail = detail.model_copy(
        update={"draft_revision": detail.draft_revision + 1, "state": row.state}
    )
    row.summary = detail.model_dump_json()
    if prior is None:
        prior = AggregateEdit()
        prior.family_id = actor.family_id
        prior.child_id = actor.child_id
        prior.aggregate_id = row.id
        db.add(prior)
    prior.revision = detail.draft_revision
    prior.actor_id = actor.actor_id
    prior.expected_input = batch.revision
    prior.expected_proposal = batch.proposal_revision
    prior.patch = patch
    prior.state = "edited"
    db.flush()
    _, result = material.current_batch(
        db, actor, batch_id, batch.revision, counts=lambda db, i: batch_counts(db, actor, i)
    )
    registry.advance(db, op, state="committed", response=result.model_dump(mode="json"))
    return result


def _cancel_pending_lines(
    db: Session, registry: Operations, actor: ActorScope, original: Any
) -> SaveReceipt:
    from sqlalchemy import update

    db.execute(
        update(SaveLineRow)
        .where(
            *_scope(SaveLineRow, actor),
            SaveLineRow.operation_row_id == original.row_id,
            SaveLineRow.state == "pending",
        )
        .values(state="rejected", issue="parent_decision")
    )
    return _advance(db, registry, actor, original, state="cancelled")


def _cancel_roots(
    db: Session,
    actor: ActorScope,
    input_id: str,
    proposal_revision: int,
    ids: list[str],
    batch_id: str | None,
    registry: Operations | None,
) -> None:
    lines = db.execute(
        select(SaveLineRow.operation_row_id, SaveLineRow.aggregate_id)
        .where(
            *_scope(SaveLineRow, actor),
            SaveLineRow.state == "pending",
            SaveLineRow.aggregate_id.in_(ids),
        )
        .order_by(SaveLineRow.operation_row_id, SaveLineRow.ordinal)
        .limit(401)
        .with_for_update()
    ).all()
    if not lines:
        return
    if not batch_id or not registry or len(lines) > len(ids):
        raise SelectionConflict("请先处理原保存收据")
    pending: dict[str, list[str]] = {}
    for root_id, aggregate_id in lines:
        if aggregate_id not in ids:
            raise SelectionConflict("原选择已变化")
        pending.setdefault(root_id, []).append(aggregate_id)
    keys = list(pending)
    for start in range(0, len(keys), 50):
        part = keys[start : start + 50]
        roots = registry.page_roots(
            db, **actor.model_dump(), batch_id=batch_id, limit=50, row_ids=part
        )
        if len(roots) != len(part) or {r.row_id for r in roots} != set(part):
            raise SelectionConflict("请由原保存人先处理未完成的收据")
        for root in roots:
            op = registry.lookup(db, **actor.model_dump(), operation_id=root.operation_id)
            if (
                not op
                or (op.command, op.resource_id, op.row_id, op.revision, op.state)
                != ("confirmLearning", batch_id, root.row_id, root.revision, root.state)
                or op.state not in {"processing", "partial"}
                or not op.response
            ):
                raise SelectionConflict("保存收据已变化")
            try:
                body = LearningConfirm.model_validate(registry.request_payload(db, op))
                current, _ = material.batch_receipt_scope(
                    db, actor, batch_id, body.expected_revision
                )
                receipt = SaveReceipt.model_validate(op.response)
            except (ValueError, NotFoundError, ConflictError):
                raise SelectionConflict("原保存内容或版本已变化") from None
            if (
                (current, body.expected_proposal_revision) != (input_id, proposal_revision)
                or (receipt.operation_id, receipt.revision, receipt.payload_digest, receipt.state)
                != (root.operation_id, op.revision, op.digest, op.state)
                or (
                    receipt.items != line_rows(db, actor, op.row_id)
                    or {x.item_id for x in receipt.items}
                    != {s.aggregate_id for s in body.selections}
                    or [x.item_id for x in receipt.items if x.state == "pending"]
                    != pending[root.row_id]
                    or receipt.remaining != len(pending[root.row_id])
                )
            ):
                raise SelectionConflict("保存明细与原选择不一致")
            _cancel_pending_lines(db, registry, actor, op)


def cancel_drafts(
    db: Session,
    actor: ActorScope,
    input_id: str,
    proposal_revision: int,
    *,
    batch_id: str | None = None,
    registry: Operations | None = None,
) -> None:
    """Caller owns the locked material input, cancellation CAS, jobs, media and commit."""
    from sqlalchemy import update

    rows = db.scalars(
        select(AggregateRow)
        .where(
            *_scope(AggregateRow, actor),
            AggregateRow.input_id == input_id,
            AggregateRow.proposal_revision == proposal_revision,
            AggregateRow.state.not_in(("accepted", "stale")),
        )
        .order_by(AggregateRow.id)
        .limit(401)
        .with_for_update()
    ).all()
    if len(rows) > 400 or any(
        (r.family_id, r.child_id, r.input_id) != (actor.family_id, actor.child_id, input_id)
        for r in rows
    ):
        raise SelectionConflict("核对项范围已变化")
    if not rows:
        return
    _cancel_roots(
        db, actor, input_id, proposal_revision, [row.id for row in rows], batch_id, registry
    )
    for row in rows:
        detail = _checked_detail(row)
        row.state = "stale"
        row.summary = detail.model_copy(update={"state": "stale"}).model_dump_json()
    db.execute(
        update(AggregateEdit)
        .where(
            *_scope(AggregateEdit, actor),
            AggregateEdit.aggregate_id.in_([row.id for row in rows]),
            AggregateEdit.state == "edited",
        )
        .values(state="stale")
    )
    db.flush()


def _choices(
    db: Session,
    actor: ActorScope,
    input_id: str,
    batch: BatchSnapshot,
    body: LearningConfirm,
    *,
    automatic: bool,
) -> list[AggregateRow]:
    if (
        batch.phase not in ("ready", "partial")
        or batch.revision != body.expected_revision
        or batch.proposal_revision != body.expected_proposal_revision
        or not body.confirmed_learned
    ):
        raise StaleRevision("请重新核对学习提案")
    if automatic and not _automatic_allowed(db, actor, input_id, batch):
        raise ForbiddenError("未授权自动保存")
    choices = {choice.aggregate_id: choice for choice in body.selections}
    rows = db.scalars(
        _rows(actor, input_id, batch, include_edits=True)
        .where(AggregateRow.id.in_(choices.keys()))
        .order_by(AggregateRow.id)
        .limit(101)
        .with_for_update()
    ).all()
    if {row.id for row in rows} != set(choices):
        raise NotFoundError("未找到学习目标")
    for row in rows:
        detail = _checked_detail(row)
        choice = choices[row.id]
        decision = choice.definition_decision
        if (row.family_id, row.child_id, row.input_id) != (
            actor.family_id,
            actor.child_id,
            input_id,
        ):
            raise NotFoundError("未找到学习目标")
        if (
            detail.draft_revision != choice.expected_draft_revision
            or row.state in {"accepted", "excluded", "stale"}
            or not row.semantic_key
        ):
            raise StaleRevision("目标来源或版本已变化")
        if isinstance(decision, Reuse):
            if (
                not row.concept_id
                or detail.resolution != "existing_equivalent"
                or len(detail.candidates) != 1
                or detail.candidates[0].candidate_id != decision.candidate_id
                or automatic
                and (detail.draft_revision or row.state != "proposed")
            ):
                raise SelectionConflict("请先明确知识归属")
        elif (
            automatic
            or row.concept_id
            or detail.resolution != "needs_definition_confirmation"
            or (detail.candidates and not decision.independent_from)
        ):
            raise SelectionConflict("请先核对新定义")
    return sorted(rows, key=lambda row: (row.first_order, row.id))


def _prepare_item(
    db: Session, actor: ActorScope, batch: BatchSnapshot, row: AggregateRow, choice: Choice
):
    from push_kids.knowledge.textbook_definitions import confirm_education_definition

    scope = subject_scope(db, actor, row.subject_id, lock=True)
    groups, owners = _load_members(
        db,
        actor,
        input_id=row.input_id,
        batch_id=batch.batch_id,
        revision=batch.revision,
        proposal_revision=row.proposal_revision,
        target_ids_by_subject={row.subject_id: _member_ids(db, actor, row)},
        lock=True,
    )
    if len(groups) != 1 or groups[0][0].semantic != row.semantic_key:
        raise StaleRevision("目标内容已变化")
    members = groups[0]
    overlay = _draft(db, actor, row, batch)
    if overlay.stale or overlay.expected_draft_revision != choice.expected_draft_revision:
        raise StaleRevision("草稿已变化")
    if overlay.current and overlay.current.action == "edit":
        from push_kids.learning.edit_drafts import edited_member

        if len(members) != 1:
            raise SelectionConflict("请复核编辑范围")
        members = [
            edited_member(
                db, scope, members[0], _checked_detail(row), overlay.current, create=False
            )
        ]
        if members[0].semantic != row.semantic_key:
            raise SelectionConflict("编辑内容与当前身份不符")
        if members[0].poem:
            _check_poem_history(db, actor, members)
    decision = choice.definition_decision
    first = members[0]
    first_sources = None
    if (
        isinstance(decision, Reuse)
        and _detail(members, row.id).candidates != _checked_detail(row).candidates
    ):
        raise SelectionConflict("候选绑定已变化")
    for member in members:
        result = member.result
        # A reviewed match was just recomputed by prepare_member under these same locks.
        # New and edited targets still need direct verification.
        if not member.review_binding:
            prepared, target_sources = prepare_member(
                db, actor, scope, row.input_id, member, owners
            )
            if member is first:
                first_sources = target_sources
            if prepared.semantic_key != row.semantic_key or prepared.canonical_id != row.concept_id:
                raise StaleRevision("已有定义或教材已变化")
        elif not isinstance(decision, Reuse):
            raise StaleRevision("已有等价定义，请重新核对")
        if isinstance(decision, Reuse):
            if (
                result.canonical_id != row.concept_id
                or result.identity_state != "equivalent"
                or result.resolution != "existing_equivalent"
                or len(result.candidates) != 1
                or (
                    not member.review_binding
                    and result.candidates[0].candidate_id != decision.candidate_id
                )
            ):
                raise SelectionConflict("候选与目标不符")
        elif (
            result.canonical_id
            or result.identity_state != "needs_confirmation"
            or result.resolution != "needs_definition_confirmation"
            or result.coverage_eligible
            or result.origin.kind not in {"parent_manual", "ai_personal"}
            or result.origin.citations
            or (result.candidates and not decision.independent_from)
        ):
            raise SelectionConflict("请先复核新知识")
    if not isinstance(decision, Reuse):
        first_view = read_content_part(db, actor.family_id, actor.child_id, first.target.content_id)
        definition = confirm_education_definition(
            db,
            scope,
            first.target,
            first_view,
            result=first.result,
            confirmed=decision.confirmed,
            independent_from=decision.independent_from,
            target_sources=first_sources,
        )
        row.concept_id = definition.canonical_id
    return scope, members, not isinstance(decision, Reuse)


def _claim_confirmation(
    db: Session,
    registry: Operations,
    actor: ActorScope,
    batch_id: str,
    operation_id: str,
    body: LearningConfirm,
):
    payload = body.model_dump(mode="json")
    payload["selections"].sort(key=lambda c: c["aggregate_id"])
    return registry.claim(
        db,
        **actor.model_dump(),
        command="confirmLearning",
        operation_id=operation_id,
        resource_id=batch_id,
        method="POST",
        path=f"/api/v1/children/{actor.child_id}/education/batches/{batch_id}/confirm",
        payload=payload,
    )


def _advance(
    db: Session, registry: Operations, actor: ActorScope, op: Any, *, state: str
) -> SaveReceipt:
    lines = line_rows(db, actor, op.row_id)
    result = SaveReceipt.model_validate(
        dict(
            revision=op.revision + 1,
            operation_id=op.operation_id,
            payload_digest=op.digest,
            state=state,
            items=lines,
            remaining=sum(line.state == "pending" for line in lines),
            next_selection=None,
        )
    )
    registry.advance(db, op, state=state, response=result.model_dump(mode="json"))
    return result


def confirm_learning(
    db: Session,
    registry: Operations,
    actor: ActorScope,
    batch_id: str,
    operation_id: str,
    body: LearningConfirm,
    *,
    automatic: bool = False,
) -> SaveReceipt:
    """Persist the ordered pending receipt, then commit each slice separately."""
    try:
        input_id, batch, _ = _snapshot(db, actor, batch_id, None, lock=True)
        op = _claim_confirmation(db, registry, actor, batch_id, operation_id, body)
        if op.replayed:
            return read_receipt(db, registry, actor, operation_id)
        rows = _choices(db, actor, input_id, batch, body, automatic=automatic)
        _require_unclaimed(db, actor, [row.id for row in rows])
        db.execute(
            insert(SaveLineRow),
            [
                dict(
                    family_id=actor.family_id,
                    child_id=actor.child_id,
                    operation_row_id=op.row_id,
                    ordinal=i + 1,
                    chunk=i // 20 + 1,
                    aggregate_id=row.id,
                    state="pending",
                )
                for i, row in enumerate(rows)
            ],
        )
        material.bump_cancel(
            db, actor, batch_id, batch.revision, expected_cancel_revision=batch.cancel_revision
        )
        result = _advance(db, registry, actor, op, state="processing")
        db.commit()
        while result.remaining:
            result = _commit_next(
                db,
                registry,
                actor,
                batch_id,
                operation_id,
                body,
                automatic=automatic,
                expected=result.revision,
            )
            db.commit()
        return result
    except Exception:
        db.rollback()
        raise


def _commit_next(
    db: Session,
    registry: Operations,
    actor: ActorScope,
    batch_id: str,
    operation_id: str,
    body: LearningConfirm,
    *,
    automatic: bool,
    expected: int,
) -> SaveReceipt:
    from push_kids.learning.save_results import save_education_slice
    from push_kids.persistence.models import LearningSubmission
    from push_kids.platform.time import utcnow

    input_id, batch, _ = _snapshot(db, actor, batch_id, None, lock=True)
    op = _claim_confirmation(db, registry, actor, batch_id, operation_id, body)
    if not op.replayed or op.revision != expected or op.state not in {"processing", "partial"}:
        raise StaleRevision("收据已变化")
    lines = db.scalars(
        select(SaveLineRow)
        .where(
            *_scope(SaveLineRow, actor),
            SaveLineRow.operation_row_id == op.row_id,
            SaveLineRow.chunk == op.next_chunk,
        )
        .order_by(SaveLineRow.ordinal)
        .limit(21)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).all()
    pending = SaveReceipt.model_validate(op.response)
    ids = [str(line.aggregate_id) for line in lines]
    if (
        not lines
        or len(lines) > 20
        or any(line.state != "pending" for line in lines)
        or ids != [item.item_id for item in pending.items if item.state == "pending"][:20]
    ):
        raise SelectionConflict("提交片与原选择不符")
    choices = {c.aggregate_id: c for c in body.selections}
    fragment = body.model_copy(update={"selections": [choices[key] for key in ids]})
    rows = _choices(db, actor, input_id, batch, fragment, automatic=automatic)
    if [row.id for row in rows] != ids:
        raise StaleRevision("目标顺序已变化")
    sub = db.scalar(
        select(LearningSubmission)
        .where(
            *_scope(LearningSubmission, actor),
            LearningSubmission.id == batch_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if (
        not sub
        or sub.intake_kind != "learning"
        or not sub.occurred_at
        or sub.occurred_at > utcnow()
    ):
        raise StaleRevision("学习时间或批次已变化")
    entries = []
    for line, row in zip(lines, rows, strict=True):
        detail = _checked_detail(row)
        scope, members, is_new = _prepare_item(db, actor, batch, row, choices[row.id])
        entries.append((line, row, scope, members, is_new))
        row.state = "accepted"
        row.summary = detail.model_copy(
            update={"state": "accepted", "canonical_id": row.concept_id}
        ).model_dump_json()
        edit = _edit_row(db, actor, row)
        if edit:
            edit.state = "consumed"
    save_education_slice(db, actor, sub, batch, entries, automatic=automatic)
    _, remaining = batch_counts(db, actor, input_id)
    material.mark_learning_progress(
        db,
        actor,
        batch_id,
        batch.revision,
        remaining=remaining,
        expected_cancel_revision=batch.cancel_revision,
    )
    if not remaining:
        _, final, _ = _snapshot(db, actor, batch_id, batch.revision, lock=True)
        if final.phase == "committed" and not final.issue and not final.continuation:
            sub.state = "confirmed"
            sub.confirmed_at = utcnow()
    return _advance(
        db, registry, actor, op, state="partial" if pending.remaining > len(lines) else "committed"
    )


def continue_saving(
    db: Session,
    registry: Operations,
    actor: ActorScope,
    prior_id: str,
    operation_id: str,
    action: ContinueSave,
) -> SaveReceipt:
    """A new command advances only the original pending subset and never duplicates a root."""
    if action.prior_operation_id != prior_id:
        raise SelectionConflict("收据标识不一致")
    try:
        authorize(db, actor, write=True, existing_learning=True)
        original = registry.lookup(db, **actor.model_dump(), operation_id=prior_id)
        if not original or original.command != "confirmLearning" or not original.response:
            raise NotFoundError("未找到学习收据")
        batch_id = original.resource_id
        input_id, batch, _ = _snapshot(db, actor, batch_id, None, lock=True)
        op = registry.claim(
            db,
            **actor.model_dump(),
            operation_id=operation_id,
            command="continueSaving",
            resource_id=original.row_id,
            method="POST",
            path=f"/api/v1/children/{actor.child_id}/education/receipts/{prior_id}/actions",
            payload=action.model_dump(mode="json"),
        )
        if op.replayed:
            return SaveReceipt.model_validate(op.response)
        if action.expected_revision != original.revision or original.state not in {
            "partial",
            "processing",
        }:
            raise StaleRevision("收据已变化")
        if action.action == "cancel_remaining":
            result = _cancel_pending_lines(db, registry, actor, original)
            material.bump_cancel(
                db, actor, batch_id, batch.revision, expected_cancel_revision=batch.cancel_revision
            )
        else:
            body = LearningConfirm.model_validate(registry.request_payload(db, original))
            result = _commit_next(
                db,
                registry,
                actor,
                batch_id,
                prior_id,
                body,
                automatic=any(
                    prior_id == _auto_operation_id(actor, batch, input_id, ordinal)
                    for ordinal in range(4)
                ),
                expected=original.revision,
            )
        registry.advance(db, op, state="committed", response=result.model_dump(mode="json"))
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise
