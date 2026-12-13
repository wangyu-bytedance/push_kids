"""Content and list services. The authenticated command owns locks and commit."""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
from collections.abc import Collection, Sequence

from sqlalchemy import and_, cast, delete, func, or_, select, true
from sqlalchemy.dialects.mysql import BINARY
from sqlalchemy.orm import Session

from push_kids.knowledge.catalog_contracts import KnowledgeScope
from push_kids.knowledge.catalog_repository import reviewed_identities
from push_kids.knowledge.content_contracts import Content, ContentView, Hanzi, Point, Word
from push_kids.knowledge.content_models import (
    ContentPart,
    ContentRevision,
    KnowledgeList,
    ListMember,
    ListOccurrence,
)
from push_kids.knowledge.content_templates import (
    content_parts,
    read_content_view,
    reassemble_content,
    semantic_key,
)
from push_kids.knowledge.curriculum_directory_contracts import (
    BookSnapshot,
    ListEntry,
    ListEntryPage,
    ListSummary,
    ListSummaryPage,
)
from push_kids.knowledge.identity import family_catalog_scope
from push_kids.knowledge.identity_models import KnowledgeConceptDefinition
from push_kids.persistence.models import (
    Child,
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    Subject,
    new_id,
)
from push_kids.platform.errors import ConflictError, NotFoundError
from push_kids.platform.pagination import decode_cursor, encode_cursor


def _scope(model, family_id: str, child_id: str):
    return and_(model.family_id == family_id, model.child_id == child_id)


def _child(db: Session, family_id: str, child_id: str, *, lock: bool = False) -> None:
    stmt = select(Child.family_id, Child.id).where(
        Child.id == child_id, Child.family_id == family_id, Child.deleting.is_(False)
    )
    if lock:
        stmt = stmt.where(Child.active.is_(True)).with_for_update()
    elif db.get_bind().dialect.name == "sqlite":
        # Legacy sqlite3 SELECT does not itself start a repeatable read snapshot.
        conn = db.connection()
        driver = conn.connection.driver_connection
        if isinstance(driver, sqlite3.Connection) and not driver.in_transaction:
            conn.exec_driver_sql("BEGIN")
    row = db.execute(stmt).first()
    if row is None or tuple(row) != (family_id, child_id):
        raise NotFoundError("孩子不存在")


def _subject(
    db: Session, family: str, child: str, subject_id: str, *, write_name: str | None = None
) -> None:
    stmt = select(Subject.id, Subject.name).where(
        _scope(Subject, family, child), Subject.id == subject_id, Subject.kind == "learning"
    )
    if write_name is not None:
        stmt = stmt.where(Subject.active.is_(True)).with_for_update()
    row = db.execute(stmt).first()
    if row is None or row.id != subject_id or (write_name is not None and row.name != write_name):
        raise NotFoundError("学习科目不存在")


def _digest(values: object) -> str:
    return hashlib.sha256(
        json.dumps(values, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


def store_content(
    db: Session,
    scope: KnowledgeScope,
    content: Content,
    *,
    source_ids: Collection[str],
    revision: int = 1,
    points: Sequence[Point] = (),
    unknown_fields: Sequence[str] = (),
    unasked_fields: Sequence[str] = (),
) -> str:
    """Persist a new immutable snapshot. Source menu is verified by the material owner."""
    _child(db, scope.family_id, scope.child_id, lock=True)
    _subject(db, scope.family_id, scope.child_id, scope.subject_id, write_name=scope.subject_name)
    content_id = new_id()
    parts = content_parts(
        content,
        content_id=content_id,
        revision=revision,
        source_ids=source_ids,
        points=points,
        unknown_fields=unknown_fields,
        unasked_fields=unasked_fields,
    )
    values = [part.model_dump_json() for part in parts]
    db.add(
        ContentRevision(
            id=content_id,
            family_id=scope.family_id,
            child_id=scope.child_id,
            revision=revision,
            kind=content.kind,
            template_version=content.template_version,
            part_count=len(values),
            digest=_digest(values),
        )
    )
    db.flush()
    db.add_all(
        ContentPart(
            family_id=scope.family_id,
            child_id=scope.child_id,
            content_id=content_id,
            part=i,
            value=value,
        )
        for i, value in enumerate(values, 1)
    )
    db.flush()
    return content_id


def read_content_part(
    db: Session, family_id: str, child_id: str, content_id: str, *, part: int = 1
) -> ContentView:
    if type(part) is not int or not 1 <= part <= 80:
        raise ValueError("内容片序号无效")
    _child(db, family_id, child_id)
    row = db.execute(
        select(ContentRevision, ContentPart.value)
        .join(ContentPart, ContentPart.content_id == ContentRevision.id)
        .where(
            _scope(ContentRevision, family_id, child_id),
            _scope(ContentPart, family_id, child_id),
            ContentRevision.id == content_id,
            ContentPart.part == part,
        )
    ).first()
    if row is None or row[0].id != content_id:
        raise NotFoundError("内容不存在")
    item, value = row
    view = read_content_view(json.loads(value))
    if (view.content_id, view.content_revision, view.part, view.part_count) != (
        content_id,
        item.revision,
        part,
        item.part_count,
    ):
        raise ConflictError("内容版本不一致")
    if view.content.kind != "summary_only" and (
        view.content.kind != item.kind or view.content.template_version != item.template_version
    ):
        raise ConflictError("内容类型不一致")
    return view


def read_complete_content(
    db: Session, family_id: str, child_id: str, content_id: str
) -> tuple[ContentView, Content]:
    """Internal only. Return the original first view and the complete, digest-checked template."""
    _child(db, family_id, child_id)
    rows = db.execute(
        select(ContentRevision, ContentPart.part, ContentPart.value)
        .join(ContentPart, ContentPart.content_id == ContentRevision.id)
        .where(
            _scope(ContentRevision, family_id, child_id),
            _scope(ContentPart, family_id, child_id),
            ContentRevision.id == content_id,
        )
        .order_by(ContentPart.part)
        .limit(81)
        .execution_options(populate_existing=True)
    ).all()
    if not rows or rows[0][0].id != content_id:
        raise NotFoundError("内容不存在")
    record = rows[0][0]
    if (
        not 1 <= len(rows) <= 80
        or record.part_count != len(rows)
        or any(row.part != i for i, row in enumerate(rows, 1))
        or _digest([row.value for row in rows]) != record.digest
    ):
        raise ConflictError("内容片缺失或摘要不一致")
    try:
        parts = [read_content_view(json.loads(row.value)) for row in rows]
        content = reassemble_content(parts)
    except (ValueError, TypeError, AttributeError, RecursionError):
        raise ConflictError("内容片校验失败") from None
    head = parts[0]
    if (
        head.content_id != content_id
        or head.content_revision != record.revision
        or content.kind != record.kind
        or content.template_version != record.template_version
    ):
        raise ConflictError("内容版本不一致")
    return head, content


def append_occurrence(
    db: Session,
    scope: KnowledgeScope,
    *,
    book: BookSnapshot,
    unit: str | None,
    theme: str | None,
    knowledge_id: str,
    occurrence_id: str,
    content_id: str,
) -> str | None:
    """Caller supplies a verified book and group in stable confirmation order."""
    if unit is None and theme is None:
        return None
    _child(db, scope.family_id, scope.child_id, lock=True)
    _subject(db, scope.family_id, scope.child_id, scope.subject_id, write_name=scope.subject_name)
    family, child = scope.family_id, scope.child_id
    if book.subject_id != scope.subject_id or book.book.subject != scope.subject_name:
        raise NotFoundError("教材与科目不一致")
    if not book.book.edition_revision:
        return None
    view = read_content_part(db, family, child, content_id)
    if not isinstance(view.content, (Hanzi, Word)) or view.read_only:
        return None
    key = semantic_key(scope.subject_name, view.content, unknown_fields=view.unknown_fields)
    if key is None:
        return None
    _check_binding(db, scope, knowledge_id, occurrence_id, key, view.content.kind)
    # Validate presentation fields before creating the first persistent group.
    ListSummary(
        list_id="check",
        subject_id=scope.subject_id,
        kind=view.content.kind,
        unit=unit,
        theme=theme,
        entry_count=1,
        book=book,
    )
    digest = _digest([scope.subject_id, book.model_dump(), view.content.kind, unit, theme])
    group = db.scalar(
        select(KnowledgeList)
        .where(
            _scope(KnowledgeList, family, child),
            KnowledgeList.subject_id == scope.subject_id,
            KnowledgeList.group_digest == digest,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if group is None:
        group = KnowledgeList(
            family_id=family,
            child_id=child,
            subject_id=scope.subject_id,
            group_digest=digest,
            kind=view.content.kind,
            book=book.model_dump_json(),
            unit=unit,
            theme=theme,
            next_order=1,
            revision=1,
        )
        db.add(group)
        db.flush()
    member = db.scalar(
        select(ListMember)
        .where(
            _scope(ListMember, family, child),
            ListMember.list_id == group.id,
            ListMember.knowledge_id == knowledge_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if member is None:
        member = ListMember(
            family_id=family,
            child_id=child,
            list_id=group.id,
            knowledge_id=knowledge_id,
            first_order=group.next_order,
            active=True,
        )
        group.next_order += 1
        db.add(member)
        db.flush()
    else:
        existing = db.scalar(
            select(ListOccurrence)
            .where(
                _scope(ListOccurrence, family, child),
                ListOccurrence.member_id == member.id,
                ListOccurrence.occurrence_id == occurrence_id,
            )
            .with_for_update()
        )
        if existing is not None:
            if existing.content_id != content_id:
                raise ConflictError("同次学习的内容不一致")
            return str(group.id)
        member.active = True
    db.add(
        ListOccurrence(
            family_id=family,
            child_id=child,
            member_id=member.id,
            occurrence_id=occurrence_id,
            content_id=content_id,
        )
    )
    group.revision += 1
    db.flush()
    return str(group.id)


def _check_binding(
    db: Session, scope: KnowledgeScope, knowledge_id: str, occurrence_id: str, key: str, kind: str
) -> None:
    # Only an actual occurrence and a reviewed definition mapping can enter the list.
    family, child = scope.family_id, scope.child_id
    item = db.execute(
        select(KnowledgeItem.id, KnowledgeItem.identity_key, KnowledgeOccurrence.id)
        .join(KnowledgeOccurrence, KnowledgeOccurrence.knowledge_item_id == KnowledgeItem.id)
        .join(LearningRecord, LearningRecord.id == KnowledgeOccurrence.learning_record_id)
        .where(
            _scope(KnowledgeItem, family, child),
            _scope(LearningRecord, family, child),
            KnowledgeOccurrence.family_id == family,
            KnowledgeOccurrence.id == occurrence_id,
            KnowledgeItem.id == knowledge_id,
            KnowledgeItem.subject_id == scope.subject_id,
            LearningRecord.subject_id == scope.subject_id,
        )
        .with_for_update()
    ).first()
    if not item or item[0] != knowledge_id or item[2] != occurrence_id:
        raise NotFoundError("学习来源不存在")
    binding = reviewed_identities(db, scope, [key], lock=True).get(key)
    if binding is None or binding[1] != item[1] or binding[3] != kind:
        raise ConflictError("学习内容与已确认定义不一致")


def _visible_definition(family: str, subject_name: str):
    d = KnowledgeConceptDefinition
    return and_(
        d.subject_name == subject_name,
        d.active.is_(True),
        or_(
            and_(d.scope_key == "public", d.family_id.is_(None)),
            and_(d.scope_key == family_catalog_scope(family), d.family_id == family),
        ),
    )


def remove_occurrence(
    db: Session, scope: KnowledgeScope, *, list_id: str, occurrence_id: str
) -> None:
    """Detach only the selected group edge during an authorized withdrawal."""
    family, child = scope.family_id, scope.child_id
    _child(db, family, child, lock=True)
    _subject(db, scope.family_id, scope.child_id, scope.subject_id, write_name=scope.subject_name)
    row = db.execute(
        select(KnowledgeList, ListMember, ListOccurrence)
        .join(ListMember, ListMember.list_id == KnowledgeList.id)
        .join(ListOccurrence, ListOccurrence.member_id == ListMember.id)
        .where(
            _scope(KnowledgeList, family, child),
            _scope(ListMember, family, child),
            _scope(ListOccurrence, family, child),
            KnowledgeList.id == list_id,
            KnowledgeList.subject_id == scope.subject_id,
            ListOccurrence.occurrence_id == occurrence_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one_or_none()
    if row is None or row[0].id != list_id or row[2].occurrence_id != occurrence_id:
        raise NotFoundError("学习来源不存在")
    group, member, link = row
    db.delete(link)
    db.flush()
    member.active = (
        db.scalar(
            select(ListOccurrence.id)
            .where(_scope(ListOccurrence, family, child), ListOccurrence.member_id == member.id)
            .limit(1)
            .with_for_update()
        )
        is not None
    )
    group.revision += 1
    db.flush()


def _page_limit(limit: int) -> None:
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("分页大小应为 1 至 50")


class InvalidCursor(ValueError):
    """The supplied page cannot continue the current snapshot."""


def _anchor(cursor: str | None, scope: tuple) -> str | None:
    if cursor is None:
        return None
    try:
        anchor = decode_cursor(cursor, scope)
    except ValueError:
        raise InvalidCursor("分页已失效") from None
    if (
        set(anchor) != {"id"}
        or not isinstance(anchor["id"], str)
        or not 1 <= len(anchor["id"]) <= 36
    ):
        raise InvalidCursor("分页已失效")
    return anchor["id"]


def _page(page_type, rows, limit, scope):
    # Bound the wire representation, including the protocol envelope and continuation.
    items = rows[:limit]
    while True:
        token = encode_cursor(scope, {"id": items[-1][0]}) if len(rows) > len(items) else None
        page = page_type(snapshot=scope[-1], items=[datum for _, datum in items], next_cursor=token)
        if (
            len(page.model_dump_json().encode()) + len(b'{"schema_version":"edu.2","data":}')
            <= 65536
        ):
            return page
        if len(items) <= 1:
            raise ValueError("needs_split")
        items.pop()


def list_summaries(
    db: Session,
    family_id: str,
    child_id: str,
    *,
    visibility: str,
    subject_id: str | None = None,
    limit: int = 20,
    cursor: str | None = None,
) -> ListSummaryPage:
    """Visibility comes from the authorized request, never from cursor contents."""
    _page_limit(limit)
    _child(db, family_id, child_id)
    group = KnowledgeList
    filters = [_scope(group, family_id, child_id)]
    if subject_id is not None:
        _subject(db, family_id, child_id, subject_id)
        filters.append(group.subject_id == subject_id)
    clock = db.execute(
        select(func.count(), func.sum(group.revision), func.max(group.id)).where(*filters)
    ).one()
    key = ("edu-lists", family_id, child_id, visibility, subject_id, "subject,id")
    scope = (*key, _digest([key, clock[0], int(clock[1] or 0), clock[2]]))
    after = _anchor(cursor, scope)
    count = (
        select(func.count())
        .select_from(ListMember)
        .where(
            _scope(ListMember, family_id, child_id),
            ListMember.list_id == group.id,
            ListMember.active == true(),
        )
        .correlate(group)
        .scalar_subquery()
    )
    stmt = (
        select(group, count)
        .join(Subject, Subject.id == group.subject_id)
        .where(
            *filters, _scope(Subject, family_id, child_id), Subject.kind == "learning", count > 0
        )
    )
    if after is not None:
        anchor = db.execute(stmt.where(group.id == after)).first()
        if anchor is None or anchor[0].id != after:
            raise InvalidCursor("分页已失效")
        subject = anchor[0].subject_id
        stmt = stmt.where(
            or_(group.subject_id > subject, and_(group.subject_id == subject, group.id > after))
        )
    rows = db.execute(stmt.order_by(group.subject_id, group.id).limit(limit + 1))
    entries = [
        (
            g.id,
            ListSummary(
                list_id=g.id,
                subject_id=g.subject_id,
                kind=g.kind,
                unit=g.unit,
                theme=g.theme,
                entry_count=n,
                book=BookSnapshot.model_validate_json(g.book),
            ),
        )
        for g, n in rows
    ]
    return _page(ListSummaryPage, entries, limit, scope)


def _get_list(db: Session, family: str, child: str, list_id: str) -> tuple[KnowledgeList, str]:
    _child(db, family, child)
    row = db.execute(
        select(KnowledgeList, Subject.name)
        .join(Subject, Subject.id == KnowledgeList.subject_id)
        .where(
            _scope(KnowledgeList, family, child),
            _scope(Subject, family, child),
            Subject.kind == "learning",
            KnowledgeList.id == list_id,
        )
        .execution_options(populate_existing=True)
    ).first()
    if row is None or row[0].id != list_id:
        raise NotFoundError("字词表不存在")
    return row[0], row[1]


def _members(
    db: Session,
    group: KnowledgeList,
    subject_name: str,
    *,
    start: int,
    limit: int,
    selected: Sequence[ListEntry] | None = None,
):
    family, child = group.family_id, group.child_id
    # Seek visible IDs before joining details. A wide join can pick the first_order
    # uniqueness index and scan all withdrawn members instead of seeking on active.
    page = (
        select(ListMember.id)
        .where(
            _scope(ListMember, family, child),
            ListMember.list_id == group.id,
            ListMember.active == true(),
            ListMember.first_order >= start,
            ListMember.first_order < group.next_order,
        )
        .with_hint(ListMember, "FORCE INDEX (ix_edu_list_members_page)", dialect_name="mysql")
    )
    if selected is not None:
        if not selected:
            return []
        page = page.where(
            ListMember.first_order.in_([entry.first_confirmed_order for entry in selected])
        )
    ids = list(db.scalars(page.order_by(ListMember.first_order, ListMember.id).limit(limit)))
    if not ids:
        return []
    # Fresh reads choose a stable surviving edge. Replays must find the original
    # member/content pair even when a newer occurrence sorts ahead of it.
    source = select(ListOccurrence.content_id).where(
        _scope(ListOccurrence, family, child), ListOccurrence.member_id == ListMember.id
    )
    if selected is None:
        source = source.with_hint(
            ListOccurrence, "FORCE INDEX (uq_edu_list_occurrences_event)", dialect_name="mysql"
        ).order_by(ListOccurrence.occurrence_id)
    else:
        source = source.where(
            or_(
                *(
                    and_(
                        ListMember.first_order == entry.first_confirmed_order,
                        ListOccurrence.content_id == entry.content_id,
                    )
                    for entry in selected
                )
            )
        )
    content_id = source.limit(1).correlate(ListMember).scalar_subquery()
    stmt = (
        select(ListMember, KnowledgeItem, content_id)
        .join(KnowledgeItem, KnowledgeItem.id == ListMember.knowledge_id)
        .where(
            _scope(ListMember, family, child),
            ListMember.list_id == group.id,
            ListMember.active == true(),
            _scope(KnowledgeItem, family, child),
            KnowledgeItem.subject_id == group.subject_id,
            ListMember.id.in_(ids),
        )
    )
    rows = {r[0].id: r for r in db.execute(stmt.limit(limit))}
    if set(rows) != set(ids):
        raise ConflictError("字词表关联已失效")
    d = KnowledgeConceptDefinition
    signatures = {item.identity_key.partition(":")[2] for _, item, _ in rows.values()}
    definitions = {
        sig: cid
        for sig, cid in db.execute(
            select(d.definition_signature, d.id)
            .where(
                _visible_definition(family, subject_name),
                d.target_kind == group.kind,
                d.definition_signature.in_(signatures),
            )
            .limit(2 * limit)
        )
    }
    book = BookSnapshot.model_validate_json(group.book)
    result = []
    for member_id in ids:
        member, item, content = rows[member_id]
        prefix, _, signature = item.identity_key.partition(":")
        if prefix not in ("cn", "cn2") or signature not in definitions or not content:
            raise ConflictError("字词表关联已失效")
        result.append(
            (
                member.id,
                ListEntry(
                    canonical_id=definitions[signature],
                    content_id=content,
                    name=item.name,
                    first_confirmed_order=member.first_order,
                    unit=group.unit,
                    theme=group.theme,
                    book=book,
                ),
            )
        )
    return result


def list_entries(
    db: Session,
    family_id: str,
    child_id: str,
    list_id: str,
    *,
    visibility: str,
    limit: int = 20,
    cursor: str | None = None,
) -> ListEntryPage:
    _page_limit(limit)
    group, subject_name = _get_list(db, family_id, child_id, list_id)
    key = ("edu-entries", family_id, child_id, visibility, list_id, "first_order,id")
    scope = (*key, _digest([key, group.revision, group.next_order]))
    after = _anchor(cursor, scope)
    start = 1
    if after is not None:
        anchor = db.execute(
            select(ListMember.first_order, ListMember.id).where(
                _scope(ListMember, family_id, child_id),
                ListMember.id == after,
                ListMember.list_id == list_id,
                ListMember.active == true(),
            )
        ).first()
        if anchor is None or anchor.id != after:
            raise InvalidCursor("分页已失效")
        start = anchor.first_order + 1
    rows = _members(db, group, subject_name, start=start, limit=limit + 1)
    return _page(ListEntryPage, rows, limit, scope)


def sample_entries(
    db: Session,
    family_id: str,
    child_id: str,
    list_id: str,
    *,
    previous: Sequence[ListEntry] | None = None,
    limit: int = 20,
) -> list[ListEntry]:
    """Reuse a trusted pick supplied by the caller, never write progress or scheduling."""
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("片段长度无效")
    group, subject_name = _get_list(db, family_id, child_id, list_id)
    if previous is not None:
        if len(previous) > limit:
            raise ValueError("片段长度无效")
        actual = [
            entry
            for _, entry in _members(
                db, group, subject_name, start=1, limit=limit, selected=previous
            )
        ]
        if actual != list(previous):
            raise ConflictError("取材范围已失效")
        return actual
    last = group.next_order - 1
    if not last:
        return []
    start = 1 + secrets.randbelow(last)
    return [entry for _, entry in _members(db, group, subject_name, start=start, limit=limit)]


def purge_education(db: Session, family_id: str, child_id: str | None) -> None:
    """Participate only in the authorized worker's frozen family or child deletion."""
    if not family_id or child_id == "":
        raise ValueError("清理范围无效")
    if db.info.get("education_schema_ready") is False:
        return
    mysql = db.get_bind().dialect.name == "mysql"
    for table in (ListOccurrence, ListMember, KnowledgeList, ContentPart, ContentRevision):
        terms = [table.family_id == family_id]
        if child_id is not None:
            terms.append(table.child_id == child_id)
        # Retain indexed equality above. Legacy MySQL collations can fold case and padding.
        if mysql:
            terms.append(cast(table.family_id, BINARY) == family_id.encode())
            if child_id is not None:
                terms.append(cast(table.child_id, BINARY) == child_id.encode())
        db.execute(delete(table).where(*terms).execution_options(synchronize_session=False))
