"""Bounded storage and reconstruction of immutable question graphs."""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.material_analysis.access import scoped
from push_kids.material_analysis.contracts import (
    ActorScope,
    FieldValue,
    QuestionDetail,
    SourceRef,
    SourceSnapshot,
)
from push_kids.material_analysis.evidence import (
    SHARED_ROLES,
    QuestionEvidence,
    source_adapter,
    validate_evidence,
)
from push_kids.material_analysis.models import (
    MaterialField,
    MaterialInput,
    MaterialPage,
    MaterialQuestion,
    MaterialSource,
)
from push_kids.material_analysis.queries import NeedsSplit, StaleRevision
from push_kids.persistence.models import (
    Subject,
    new_id,
)
from push_kids.platform.errors import NotFoundError


def _subjects(db: Session, scope: ActorScope, ids: set[str]) -> None:
    if not ids:
        return
    rows = db.execute(
        select(Subject.id, Subject.family_id, Subject.child_id)
        .where(
            scoped(Subject, scope),
            Subject.active.is_(True),
            Subject.kind == "learning",
            Subject.id.in_(ids),
        )
        .limit(101)
        .with_for_update()
    )
    if {s for s, f, c in rows if (f, c) == (scope.family_id, scope.child_id)} != ids:
        raise NotFoundError("科目不可用")


def insert_nodes(
    db: Session,
    scope: ActorScope,
    item: MaterialInput,
    pages: list[MaterialPage],
    nodes: Sequence[QuestionEvidence],
    *,
    parent_edits: bool = False,
) -> None:
    """Append to a locked revision. No question or source is updated in place."""
    q = MaterialQuestion
    existing = list(
        db.scalars(
            select(q)
            .where(scoped(q, scope), q.input_id == item.id)
            .order_by(q.reading_order)
            .limit(101)
            .with_for_update()
        )
    )
    if len(nodes) + len(existing) > 100:
        raise NeedsSplit("请缩小材料范围")
    source_ids = [ref.source_id for _, refs, _ in nodes for ref in refs]
    if len(set(source_ids)) != len(source_ids):
        raise ValueError("invalid_evidence")
    owners = {r.question_id: r for r in existing}
    counts: dict[str, int] = {}
    for r in existing:
        if r.parent_id:
            counts[r.parent_id] = counts.get(r.parent_id, 0) + 1
    _subjects(db, scope, {n[0].subject_id for n in nodes if n[0].subject_id is not None})
    snapshots = {p.media_id: SourceSnapshot.model_validate_json(p.snapshot) for p in pages}
    page_ids = {p.media_id: p.id for p in pages}
    links = []
    fields = []
    parents = {n[0].parent_question_id for n in nodes if n[0].parent_question_id}
    prior = [owners[k].id for k in parents if k in owners]
    shared: dict[str, set[str]] = {}
    if prior:
        for old in db.scalars(
            select(MaterialSource)
            .where(scoped(MaterialSource, scope), MaterialSource.question_row_id.in_(prior))
            .limit(2001)
        ):
            ref = source_adapter.validate_json(old.source_ref)
            if ref.role in SHARED_ROLES:
                shared.setdefault(old.question_row_id, set()).add(old.id)
    for question, refs, values in nodes:
        if len(refs) + len(question.shared_source_ids) > 20:
            raise NeedsSplit("题目与共享来源总量超限")
        parent = owners.get(question.parent_question_id) if question.parent_question_id else None
        if (
            question.batch_id != item.submission_id
            or question.revision != item.revision
            or question.proposal_revision != item.proposal_revision
            or question.question_id in owners
            or question.reading_order != len(owners) + 1
            or (question.parent_question_id and (not parent or parent.parent_id))
            or set(question.shared_source_ids)
            != (shared.get(parent.id, set()) if parent else set())
        ):
            raise ValueError("invalid_evidence")
        if parent:
            counts[parent.id] = counts.get(parent.id, 0) + 1
            if counts[parent.id] > 20:
                raise NeedsSplit("请拆分小问")
        validate_evidence(
            (question, refs, values), snapshots, item.text_snapshot, parent_edits=parent_edits
        )
        row = q(
            family_id=scope.family_id,
            child_id=scope.child_id,
            id=new_id(),
            input_id=item.id,
            question_id=question.question_id,
            parent_id=parent.id if parent else None,
            reading_order=question.reading_order,
            locator=question.display_locator,
            subject_id=question.subject_id,
            subject_resolution=question.subject_resolution,
            transcription_status=question.transcription_status,
            statement=question.statement,
            issue=question.issue,
        )
        owners[row.question_id] = row
        db.add(row)
        shared[row.id] = {r.source_id for r in refs if r.role in SHARED_ROLES}
        for ordinal, ref in enumerate(refs, 1):
            links.append(
                MaterialSource(
                    family_id=scope.family_id,
                    child_id=scope.child_id,
                    id=ref.source_id,
                    question_row_id=row.id,
                    page_id=page_ids[ref.media_id] if ref.media_id else None,
                    ordinal=ordinal,
                    source_ref=ref.model_dump_json(),
                )
            )
        for value in values:
            fields.append(
                MaterialField(
                    family_id=scope.family_id,
                    child_id=scope.child_id,
                    question_row_id=row.id,
                    role=value.role,
                    value=value.model_dump_json(),
                )
            )
    db.flush()
    db.add_all([*links, *fields])
    db.flush()


def load_nodes(
    db: Session, scope: ActorScope, item: MaterialInput, ids: Sequence[str] | None, *, limit: int
) -> dict[str, tuple[str, QuestionEvidence]]:
    return load_context(db, scope, item, ids, limit=limit)[0]


def load_context(
    db: Session, scope: ActorScope, item: MaterialInput, ids: Sequence[str] | None, *, limit: int
) -> tuple[dict[str, tuple[str, QuestionEvidence]], dict[str, list[SourceRef]]]:
    """Bulk read under a validated input. Source and field fanout has domain caps."""
    q = MaterialQuestion
    stmt = select(q).where(scoped(q, scope), q.input_id == item.id)
    if ids is not None:
        stmt = stmt.where(q.question_id.in_(ids))
    rows = list(db.scalars(stmt.order_by(q.reading_order).limit(limit + 1)))
    if len(rows) > limit or (ids is not None and {r.question_id for r in rows} != set(ids)):
        raise NotFoundError("题目不属于当前材料")
    if not rows:
        return {}, {}
    parent_ids = {r.parent_id for r in rows if r.parent_id}
    parents = (
        {
            parent.id: parent
            for parent in db.scalars(
                select(q)
                .where(
                    scoped(q, scope),
                    q.input_id == item.id,
                    q.parent_id.is_(None),
                    q.id.in_(parent_ids),
                )
                .limit(limit + 1)
            )
        }
        if parent_ids
        else {}
    )
    if set(parents) != parent_ids:
        raise StaleRevision("父题已变化")
    row_ids = {r.id for r in rows}
    owners = {r.id: r.question_id for r in rows} | {pk: p.question_id for pk, p in parents.items()}
    refs: dict[str, list[SourceRef]] = {k: [] for k in owners}
    fields: dict[str, list[FieldValue]] = {k: [] for k in row_ids}
    pages: dict[str, SourceSnapshot] = {}
    page_ids: dict[str, str] = {}
    for page in db.scalars(
        select(MaterialPage)
        .where(scoped(MaterialPage, scope), MaterialPage.input_id == item.id)
        .order_by(MaterialPage.ordinal)
        .limit(10)
    ):
        snapshot = SourceSnapshot.model_validate_json(page.snapshot)
        if (
            len(pages) >= 9
            or page.media_id != snapshot.page.media_id
            or page.ordinal != snapshot.page.page_ordinal
            or page.ordinal != len(pages) + 1
            or snapshot.batch_id != item.submission_id
            or snapshot.revision != item.revision
        ):
            raise StaleRevision("材料来源已变化")
        pages[page.media_id] = snapshot
        page_ids[page.media_id] = page.id
    source = MaterialSource
    for s in db.scalars(
        select(source)
        .where(scoped(source, scope), source.question_row_id.in_(owners.keys()))
        .order_by(source.question_row_id, source.ordinal)
        .limit(len(owners) * 20 + 1)
    ):
        ref = source_adapter.validate_json(s.source_ref)
        bucket = refs[s.question_row_id]
        if (
            ref.question_id != owners[s.question_row_id]
            or (ref.media_id is not None and ref.media_id not in page_ids)
            or s.page_id != (page_ids.get(ref.media_id) if ref.media_id else None)
            or ref.source_id != s.id
            or s.ordinal != len(bucket) + 1
            or len(bucket) >= 20
        ):
            raise ValueError("invalid_evidence")
        if ref.media_id is not None:
            page_info = pages[ref.media_id].page
            if (ref.page_ordinal, ref.transform_version) != (
                page_info.page_ordinal,
                page_info.transform_version,
            ):
                raise ValueError("invalid_evidence")
        bucket.append(ref)
    field = MaterialField
    for f in db.scalars(
        select(field)
        .where(scoped(field, scope), field.question_row_id.in_(row_ids))
        .order_by(field.question_row_id, field.role)
        .limit(len(row_ids) * 8 + 1)
    ):
        value = FieldValue.model_validate_json(f.value)
        if f.role != value.role:
            raise ValueError("invalid_evidence")
        fields[f.question_row_id].append(value)
    result: dict[str, tuple[str, QuestionEvidence]] = {}
    shared: dict[str, list[SourceRef]] = {}
    for row in rows:
        inherited = (
            [r for r in refs[row.parent_id] if r.role in SHARED_ROLES] if row.parent_id else []
        )
        if len(inherited) + len(refs[row.id]) > 20:
            raise NeedsSplit("题目与共享来源总量超限")
        parent = parents[row.parent_id] if row.parent_id else None
        # Keep declared provenance visible, but withhold unusable evidence from this child.
        incompatible = parent is not None and (
            (parent.subject_id is not None and parent.subject_id != row.subject_id)
            or parent.transcription_status in ("missing_material", "unreadable")
        )
        shared[row.question_id] = [] if incompatible else inherited
        detail = QuestionDetail.model_validate(
            dict(
                batch_id=item.submission_id,
                revision=item.revision,
                question_id=row.question_id,
                parent_question_id=parent.question_id if parent else None,
                display_locator=row.locator,
                reading_order=row.reading_order,
                subject_id=row.subject_id,
                subject_resolution=row.subject_resolution,
                transcription_status=row.transcription_status,
                issue=row.issue,
                summary=(row.statement or "")[:300].strip() or None,
                statement=row.statement,
                source_count=len(refs[row.id]),
                proposal_revision=item.proposal_revision,
                shared_source_ids=[s.source_id for s in inherited],
                field_roles=[v.role for v in fields[row.id]],
            )
        )
        node = (detail, refs[row.id], fields[row.id])
        validate_evidence(node, pages, item.text_snapshot, parent_edits=True)
        result[row.question_id] = (row.id, node)
    return result, shared
