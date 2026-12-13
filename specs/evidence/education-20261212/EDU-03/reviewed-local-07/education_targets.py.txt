"""Immutable target projections and exact source edges in the caller's transaction."""

import hashlib
import json
from collections.abc import Mapping, Sequence
from datetime import datetime

from pydantic import TypeAdapter
from sqlalchemy import (
    CHAR,
    ColumnElement,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    and_,
    delete,
    func,
    insert,
    literal,
    select,
    tuple_,
)
from sqlalchemy.orm import Mapped, Session, mapped_column

from push_kids.knowledge.catalog_contracts import KnowledgeScope
from push_kids.knowledge.catalog_repository import validate_scope
from push_kids.knowledge.content_contracts import Id, Point, TargetProposal
from push_kids.knowledge.curriculum_directory_contracts import Resolution
from push_kids.persistence.models import Base, Child, Family, Subject, new_id
from push_kids.persistence.types import UTCDateTime
from push_kids.platform.errors import ConflictError, NotFoundError
from push_kids.platform.time import utcnow

_SCOPE = ("family_id", "child_id")
_ID: TypeAdapter[str] = TypeAdapter(Id)


class _ScopedRow:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    family_id: Mapped[str] = mapped_column(String(80))
    child_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("children.id", ondelete="RESTRICT"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


def _link(column: str, table: str) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        [*_SCOPE, column], [f"edu_{table}.{key}" for key in (*_SCOPE, "id")], ondelete="RESTRICT"
    )


class EducationTarget(_ScopedRow, Base):
    __tablename__ = "edu_targets"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_targets_scope"),
        UniqueConstraint(
            *_SCOPE, "input_id", "proposal_revision", "ordinal", name="uq_edu_targets_order"
        ),
        Index(
            "ix_edu_targets_semantic",
            *_SCOPE,
            "input_id",
            "proposal_revision",
            "subject_id",
            "semantic_key",
            "id",
        ),
        Index("ix_edu_targets_subject", *_SCOPE, "subject_id"),
        Index("ix_edu_targets_content", *_SCOPE, "content_id"),
        _link("input_id", "inputs"),
        _link("content_id", "contents"),
    )
    input_id: Mapped[str] = mapped_column(String(36))
    proposal_revision: Mapped[int] = mapped_column(Integer)
    subject_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("subjects.id", ondelete="RESTRICT"), index=True
    )
    ordinal: Mapped[int] = mapped_column(Integer)
    semantic_key: Mapped[str | None] = mapped_column(CHAR(64))
    content_id: Mapped[str] = mapped_column(String(36))
    proposal: Mapped[str] = mapped_column(Text)
    resolution: Mapped[str] = mapped_column(Text)


class EducationSupport(_ScopedRow, Base):
    __tablename__ = "edu_support"
    __table_args__ = (
        UniqueConstraint(*_SCOPE, "id", name="uq_edu_support_scope"),
        UniqueConstraint(*_SCOPE, "target_id", "edge_digest", name="uq_edu_support_edge"),
        Index("ix_edu_support_order", *_SCOPE, "target_id", "reading_order", "source_id", "id"),
        Index("ix_edu_support_source", *_SCOPE, "source_id", "target_id"),
        Index("ix_edu_support_question", *_SCOPE, "question_row_id"),
        _link("target_id", "targets"),
        _link("question_row_id", "questions"),
        _link("source_id", "sources"),
    )
    target_id: Mapped[str] = mapped_column(String(36))
    question_row_id: Mapped[str] = mapped_column(String(36))
    source_id: Mapped[str] = mapped_column(String(36))
    support_group: Mapped[str | None] = mapped_column(String(36))
    point_code: Mapped[str | None] = mapped_column(String(80))
    edge_digest: Mapped[str] = mapped_column(CHAR(64))
    reading_order: Mapped[int] = mapped_column(Integer)


def _check_pair(scope: KnowledgeScope, target: TargetProposal, result: Resolution) -> None:
    if (
        target.subject_id != scope.subject_id
        or target.target_id != result.target_id
        or set(target.question_ids) != set(result.question_ids)
        or (
            result.coverage_eligible
            and (
                result.identity_state not in ("new", "equivalent")
                or not result.canonical_id
                or not result.origin.citations
                or any(
                    not c.entry_id
                    or not c.directory_revision
                    or c.objective != target.goal
                    or c.quote != target.goal
                    for c in result.origin.citations
                )
                or len({c.directory_revision for c in result.origin.citations}) != 1
                or len({c.entry_id for c in result.origin.citations})
                != len(result.origin.citations)
            )
        )
    ):
        raise ConflictError("知识目标与查证结果不一致")


def _edges(target: TargetProposal) -> list[tuple[str, str | None, str | None]]:
    edges: list[tuple[str, str | None, str | None]] = [
        (source, point.code, point.support_group)
        for point in target.focus
        for source in point.source_ids
    ]
    covered = {e[0] for e in edges}
    if len(set(edges)) != len(edges) or not covered.issubset(target.source_ids):
        raise ConflictError("考点与材料依据不一致")
    edges.extend((s, None, None) for s in target.source_ids if s not in covered)
    return edges


def _digest(question_row_id: str, source_id: str, group: str | None, code: str | None) -> str:
    raw = json.dumps(
        [question_row_id, source_id, group, code], ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(raw.encode()).hexdigest()


def _intact(edge: EducationSupport) -> bool:
    return (
        1 <= edge.reading_order <= 100
        and (edge.point_code is None) == (edge.support_group is None)
        and edge.edge_digest
        == _digest(edge.question_row_id, edge.source_id, edge.support_group, edge.point_code)
    )


def stage_target(
    db: Session,
    scope: KnowledgeScope,
    *,
    input_id: str,
    proposal_revision: int,
    ordinal: int,
    target: TargetProposal,
    result: Resolution,
    semantic_key: str | None,
    sources: Mapping[str, tuple[str, str, int]],
) -> None:
    """Stage one target after the caller locks the input and verifies its 01 source map.

    Sources map each ID to the logical question, physical row and reading order.
    Neither question IDs nor row identifiers come from a model or client.
    """
    validate_scope(db, scope)
    target = TargetProposal.model_validate_json(target.model_dump_json())
    result = Resolution.model_validate_json(result.model_dump_json())
    _check_pair(scope, target, result)
    if (
        type(ordinal) is not int
        or not 1 <= ordinal <= 400
        or type(proposal_revision) is not int
        or not 1 <= proposal_revision <= 2147483647
        or (
            semantic_key is not None
            and (len(semantic_key) != 64 or any(c not in "0123456789abcdef" for c in semantic_key))
        )
        or (result.coverage_eligible and not semantic_key)
        or not set(target.source_ids).issubset(sources)
        or {sources[s][0] for s in target.source_ids} != set(target.question_ids)
    ):
        raise ConflictError("知识目标来源或版本无法核实")
    proposal, resolution = target.model_dump_json(), result.model_dump_json()
    if max(len(proposal.encode()), len(resolution.encode())) > 48 * 1024:
        raise ConflictError("知识目标过长，请分批核对")
    rows = []
    for source_id, code, group in _edges(target):
        _, question_row_id, order = sources[source_id]
        if not question_row_id or type(order) is not int or not 1 <= order <= 100:
            raise ConflictError("题目定位无效")
        rows.append(
            dict(
                family_id=scope.family_id,
                child_id=scope.child_id,
                target_id=target.target_id,
                source_id=source_id,
                question_row_id=question_row_id,
                point_code=code,
                support_group=group,
                edge_digest=_digest(question_row_id, source_id, group, code),
                reading_order=order,
            )
        )
    row = dict(
        family_id=scope.family_id,
        child_id=scope.child_id,
        id=target.target_id,
        input_id=input_id,
        proposal_revision=proposal_revision,
        subject_id=scope.subject_id,
        ordinal=ordinal,
        semantic_key=semantic_key,
        content_id=target.content_id,
        proposal=proposal,
        resolution=resolution,
    )
    db.execute(insert(EducationTarget), [row])
    db.execute(insert(EducationSupport), rows)


def read_targets(
    db: Session,
    scope: KnowledgeScope,
    *,
    input_id: str,
    proposal_revision: int,
    target_ids: Sequence[str],
) -> dict[str, tuple[TargetProposal, Resolution, str | None]]:
    """Read one exact fragment. Missing or stale members cannot become partial consent."""
    if (
        isinstance(target_ids, str)
        or not 1 <= len(target_ids) <= 20
        or len(set(target_ids)) != len(target_ids)
    ):
        raise ValueError("expected 1..20 distinct targets")
    validate_scope(db, scope)
    rows = db.scalars(
        select(EducationTarget)
        .where(
            EducationTarget.family_id == scope.family_id,
            EducationTarget.child_id == scope.child_id,
            EducationTarget.subject_id == scope.subject_id,
            EducationTarget.input_id == input_id,
            EducationTarget.proposal_revision == proposal_revision,
            EducationTarget.id.in_(target_ids),
        )
        .order_by(EducationTarget.ordinal, EducationTarget.id)
        .limit(len(target_ids))
    )
    found = {}
    for row in rows:
        target = TargetProposal.model_validate_json(row.proposal)
        result = Resolution.model_validate_json(row.resolution)
        if (
            (row.family_id, row.child_id, row.subject_id, row.input_id)
            != (scope.family_id, scope.child_id, scope.subject_id, input_id)
            or row.content_id != target.content_id
            or row.id != target.target_id
        ):
            raise NotFoundError("未找到对应知识目标")
        _check_pair(scope, target, result)
        found[row.id] = (target, result, row.semantic_key)
    if set(found) != set(target_ids):
        raise NotFoundError("未找到对应知识目标")
    return found


def read_support(
    db: Session,
    scope: KnowledgeScope,
    *,
    input_id: str,
    proposal_revision: int,
    target_ids: Sequence[str],
) -> dict[str, list[tuple[str, str, str, int, str | None, str | None]]]:
    """Return the exact internal fragment, at most 20 targets × 20 points × 20 sources.

    Each edge carries its PK, physical question row, source, order, point and group.
    The material owner verifies physical-to-logical question bindings before use.
    """
    targets = read_targets(
        db, scope, input_id=input_id, proposal_revision=proposal_revision, target_ids=target_ids
    )
    remaining = {key: set(_edges(target)) for key, (target, _, _) in targets.items()}
    found: dict[str, list[tuple[str, str, str, int, str | None, str | None]]] = {
        key: [] for key in targets
    }
    edge = EducationSupport
    rows = db.scalars(
        select(edge)
        .where(
            edge.family_id == scope.family_id,
            edge.child_id == scope.child_id,
            edge.target_id.in_(target_ids),
        )
        .order_by(edge.target_id, edge.reading_order, edge.source_id, edge.id)
        .limit(sum(map(len, remaining.values())) + 1)
        .execution_options(populate_existing=True)
    )
    for row in rows:
        key = (row.source_id, row.point_code, row.support_group)
        if (
            (row.family_id, row.child_id) != (scope.family_id, scope.child_id)
            or row.target_id not in remaining
            or key not in remaining[row.target_id]
            or not _intact(row)
        ):
            raise ConflictError("来源与目标不符，请重新核对")
        remaining[row.target_id].remove(key)
        found[row.target_id].append(
            (
                row.id,
                row.question_row_id,
                row.source_id,
                row.reading_order,
                row.point_code,
                row.support_group,
            )
        )
    if any(remaining.values()):
        raise ConflictError("目标来源不完整")
    return found


def _hex(value: str) -> str:
    # HEX on UTF-8 bytes keeps SQLite and case-insensitive MySQL in the same order.
    return value.encode().hex().upper()


def _target_scope(scope: KnowledgeScope):
    """Indexed tenant predicates plus exact ID checks for both bounded projections."""
    target = EducationTarget
    return (
        target.family_id == scope.family_id,
        target.child_id == scope.child_id,
        target.subject_id == scope.subject_id,
        Subject.kind == "learning",
        Subject.family_id == target.family_id,
        Subject.child_id == target.child_id,
        Child.family_id == target.family_id,
        func.hex(target.family_id) == _hex(scope.family_id),
        func.hex(target.child_id) == _hex(scope.child_id),
        func.hex(target.subject_id) == _hex(scope.subject_id),
        func.hex(Subject.id) == _hex(scope.subject_id),
        func.hex(Subject.family_id) == _hex(scope.family_id),
        func.hex(Subject.child_id) == _hex(scope.child_id),
        func.hex(Child.id) == _hex(scope.child_id),
        func.hex(Child.family_id) == _hex(scope.family_id),
        func.hex(Subject.name) == _hex(scope.subject_name),
    )


def _check_slice(target_ids: Sequence[str], proposal_revision: int) -> None:
    if (
        isinstance(target_ids, str)
        or not 1 <= len(target_ids) <= 400
        or any(not isinstance(t, str) or not 1 <= len(t) <= 36 for t in target_ids)
        or len(set(target_ids)) != len(target_ids)
        or type(proposal_revision) is not int
        or not 1 <= proposal_revision <= 2147483647
    ):
        raise ValueError("目标或版本范围无效")


def read_target_manifest(
    db: Session,
    family_id: str,
    child_id: str,
    *,
    input_id: str,
    proposal_revision: int,
    allow_empty: bool = False,
) -> tuple[tuple[int, str, str], ...]:
    """Read all staged targets under the caller's authorized, locked input.

    Only the host checking pre-staging or a sealed no-target batch may allow zero rows.
    A contiguous prefix cannot prove that the worker staged its final shard.
    The publisher must also verify the expected stage outputs before publication.
    """
    if (
        type(allow_empty) is not bool
        or not isinstance(family_id, str)
        or not family_id.strip()
        or len(family_id) > 80
        or type(proposal_revision) is not int
        or not 1 <= proposal_revision <= 2147483647
    ):
        raise ValueError("目标清单范围无效")
    try:
        _ID.validate_python(child_id, strict=True)
        _ID.validate_python(input_id, strict=True)
    except ValueError:
        raise ValueError("目标清单标识无效") from None
    t = EducationTarget
    # Keep every target, even when the last one has an invalid subject. A filtered
    # join could make the remaining prefix appear to be a complete batch.
    rows = db.execute(
        select(
            t.family_id,
            t.child_id,
            t.input_id,
            t.proposal_revision,
            t.ordinal,
            t.subject_id,
            t.id,
            Subject.id,
        )
        .outerjoin(
            Subject,
            and_(
                Subject.id == t.subject_id,
                Subject.family_id == t.family_id,
                Subject.child_id == t.child_id,
                func.hex(Subject.family_id) == _hex(family_id),
                func.hex(Subject.child_id) == _hex(child_id),
                Subject.kind == "learning",
            ),
        )
        .where(
            t.family_id == family_id,
            t.child_id == child_id,
            t.input_id == input_id,
            t.proposal_revision == proposal_revision,
        )
        .order_by(t.ordinal)
        .limit(401)
    ).all()
    if not rows:
        if allow_empty:
            return ()
        raise NotFoundError("未找到对应知识目标")
    if len(rows) > 400:
        raise ConflictError("目标清单超限")
    manifest: list[tuple[int, str, str]] = []
    for expected, (family, child, source, version, ordinal, subject, tid, owner) in enumerate(
        rows, 1
    ):
        if type(version) is not int or (family, child, source, version) != (
            family_id,
            child_id,
            input_id,
            proposal_revision,
        ):
            raise NotFoundError("未找到对应知识目标")
        if type(ordinal) is not int or ordinal != expected or subject != owner:
            raise ConflictError("目标清单序号或科目不一致")
        try:
            _ID.validate_python(subject, strict=True)
            _ID.validate_python(tid, strict=True)
        except ValueError:
            raise ConflictError("目标清单标识无效") from None
        manifest.append((ordinal, subject, tid))
    return tuple(manifest)


def read_ordinals(
    db: Session,
    scope: KnowledgeScope,
    *,
    input_id: str,
    proposal_revision: int,
    target_ids: Sequence[str],
) -> dict[str, int]:
    """Return the original batch ordinals, never a position within a selected shard."""
    _check_slice(target_ids, proposal_revision)
    target = EducationTarget
    rows = db.execute(
        select(target.id, target.ordinal)
        .join(Subject, Subject.id == target.subject_id)
        .join(Child, Child.id == Subject.child_id)
        .where(
            *_target_scope(scope),
            target.input_id == input_id,
            func.hex(target.input_id) == _hex(input_id),
            target.proposal_revision == proposal_revision,
            target.id.in_(target_ids),
        )
        .order_by(target.ordinal, target.id)
        .limit(len(target_ids))
    )
    found = {tid: ordinal for tid, ordinal in rows}
    if set(found) != set(target_ids):
        raise NotFoundError("未找到对应知识目标")
    if any(not 1 <= n <= 400 for n in found.values()):
        raise ConflictError("目标序号无效")
    return found


def _page_rows(
    db: Session,
    scope: KnowledgeScope,
    input_id: str,
    proposal_revision: int,
    target_ids: Sequence[str],
    limit: int,
    after: tuple | None,
    *,
    points: bool,
):
    """Read one aggregate projection in one statement, including the empty-page guard."""
    _check_slice(target_ids, proposal_revision)
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("目标或分页范围无效")
    edge, target = EducationSupport, EducationTarget
    tenant = (edge.family_id == scope.family_id, edge.child_id == scope.child_id)
    code = func.hex(func.coalesce(edge.point_code, ""))
    tid = func.hex(edge.target_id)
    keys = (
        (code, func.hex(edge.support_group), tid)
        if points
        else (edge.reading_order, tid, code, func.hex(edge.source_id), func.hex(edge.id))
    )
    # An observed point can have multiple supporting sources. Collapse those
    # before applying LIMIT, never collapse distinct groups or targets.
    if points:
        page = (
            select(func.min(edge.id).label("pk"), func.count().label("n"))
            .where(edge.point_code.is_not(None), edge.support_group.is_not(None))
            .group_by(*keys)
        )
    else:
        page = select(edge.id.label("pk"), literal(1).label("n"))
    page = page.add_columns(*(key.label(f"k{i}") for i, key in enumerate(keys))).where(
        *tenant, edge.target_id.in_(target_ids)
    )
    anchor: ColumnElement[bool] = literal(True)
    if after is not None:
        if (
            not isinstance(after, tuple)
            or len(after) != len(keys)
            or (not points and (type(after[0]) is not int or not 1 <= after[0] <= 100))
            or any(not isinstance(v, str) or len(v) > 80 for v in (after if points else after[1:]))
            or after[2 if points else 1] not in target_ids
        ):
            raise ValueError("分页位置无效")
        anchor_target = after[2 if points else 1]
        encoded = tuple(_hex(v) if isinstance(v, str) else v for v in after)
        anchor = (
            select(edge.id)
            .where(*tenant, edge.target_id == anchor_target, tuple_(*keys) == encoded)
            .exists()
        )
        page = page.where(tuple_(*keys) > encoded)
    window = page.order_by(*keys).limit(limit + 1).subquery()
    # The guard also catches a stale or foreign ID outside the current page.
    # No proposal, resolution, raw source or private material is read for members.
    guard = (
        select(func.count(target.id).label("total"), anchor.label("valid"))
        .select_from(target)
        .join(Subject, Subject.id == target.subject_id)
        .join(Child, Child.id == Subject.child_id)
        .where(
            *_target_scope(scope),
            target.input_id == input_id,
            target.proposal_revision == proposal_revision,
            func.hex(target.input_id) == _hex(input_id),
            func.hex(target.id).in_([_hex(t) for t in target_ids]),
        )
        .subquery()
    )
    stmt = (
        select(guard.c.total, guard.c.valid, window.c.n, edge)
        .select_from(guard)
        .outerjoin(window, and_(guard.c.total == len(target_ids), guard.c.valid))
        .outerjoin(edge, and_(*tenant, edge.id == window.c.pk))
    )
    if points:
        stmt = stmt.outerjoin(
            target,
            and_(
                target.family_id == scope.family_id,
                target.child_id == scope.child_id,
                target.input_id == input_id,
                target.proposal_revision == proposal_revision,
                target.subject_id == scope.subject_id,
                target.id == edge.target_id,
            ),
        ).add_columns(target.proposal)
    stmt = stmt.order_by(*(window.c[f"k{i}"] for i in range(len(keys))))
    for row in db.execute(stmt.execution_options(populate_existing=True)):
        if row.total != len(target_ids):
            raise NotFoundError("未找到对应知识目标")
        if not row.valid:
            raise ValueError("分页位置无效")
        if row.n is None:
            continue
        e = row[3]
        if (
            e is None
            or e.target_id not in target_ids
            or (e.family_id, e.child_id) != (scope.family_id, scope.child_id)
            or not _intact(e)
        ):
            raise ConflictError("目标来源不完整")
        yield e, row


def read_support_page(
    db: Session,
    scope: KnowledgeScope,
    *,
    input_id: str,
    proposal_revision: int,
    target_ids: Sequence[str],
    limit: int = 20,
    after: tuple | None = None,
) -> list[tuple[tuple[int, str, str, str, str], tuple[str, str, str, int, str | None, str | None]]]:
    """Read members plus one lookahead. Caller checks owners and encodes the cursor."""
    return [
        (
            (e.reading_order, e.target_id, e.point_code or "", e.source_id, e.id),
            (e.id, e.question_row_id, e.source_id, e.reading_order, e.point_code, e.support_group),
        )
        for e, _ in _page_rows(
            db, scope, input_id, proposal_revision, target_ids, limit, after, points=False
        )
    ]


def read_points_page(
    db: Session,
    scope: KnowledgeScope,
    *,
    input_id: str,
    proposal_revision: int,
    target_ids: Sequence[str],
    limit: int = 20,
    after: tuple | None = None,
) -> list[tuple[tuple[str, str, str], Point]]:
    """One point per code, group and target. Read proposals only for the bounded window."""
    result = []
    for edge, row in _page_rows(
        db, scope, input_id, proposal_revision, target_ids, limit, after, points=True
    ):
        if row.proposal is None:
            raise ConflictError("目标内容已变化")
        target = TargetProposal.model_validate_json(row.proposal)
        matched = [
            p
            for p in target.focus
            if (p.code, p.support_group) == (edge.point_code, edge.support_group)
        ]
        if (
            target.target_id != edge.target_id
            or target.subject_id != scope.subject_id
            or len(matched) != 1
            or row.n != len(matched[0].source_ids)
            or edge.source_id not in matched[0].source_ids
        ):
            raise ConflictError("考点来源已变化")
        point = matched[0]
        result.append(((point.code, point.support_group, target.target_id), point))
    return result


def read_occurrence_support(
    db: Session,
    scope: KnowledgeScope,
    *,
    support_ids: Sequence[str],
) -> dict[str, tuple[str, str, str, str, int, str | None, str | None]]:
    """Resolve the caller's authorized occurrence edges, including historical input IDs.

    The learning owner first checks the occurrence and receipt. The material owner
    resolves the physical question and source inside each returned input.
    """
    if (
        isinstance(support_ids, str)
        or not 1 <= len(support_ids) <= 50
        or any(not isinstance(s, str) or not 1 <= len(s) <= 36 for s in support_ids)
        or len(set(support_ids)) != len(support_ids)
    ):
        raise ValueError("来源分页范围无效")
    edge, target = EducationSupport, EducationTarget
    rows = db.execute(
        select(
            edge, target.input_id, target.subject_id, target.id, target.family_id, target.child_id
        )
        .select_from(edge)
        .join(target, target.id == edge.target_id)
        .join(Subject, Subject.id == target.subject_id)
        .join(Child, Child.id == Subject.child_id)
        .where(
            edge.family_id == scope.family_id,
            edge.child_id == scope.child_id,
            *_target_scope(scope),
            edge.id.in_(support_ids),
        )
        .limit(len(support_ids))
        .execution_options(populate_existing=True)
    )
    found = {}
    for e, input_id, subject_id, tid, family, child in rows:
        if (family, child, subject_id) != (scope.family_id, scope.child_id, scope.subject_id) or (
            e.family_id,
            e.child_id,
            e.target_id,
        ) != (family, child, tid):
            raise NotFoundError("未找到对应来源")
        if not _intact(e):
            raise ConflictError("来源与知识目标不一致")
        found[e.id] = (
            input_id,
            tid,
            e.question_row_id,
            e.source_id,
            e.reading_order,
            e.point_code,
            e.support_group,
        )
    if set(found) != set(support_ids):
        raise NotFoundError("未找到对应来源")
    return found


def purge_education(db: Session, family_id: str, child_id: str | None) -> None:
    """Participate in the deletion worker's authorized, frozen scope and transaction only."""
    if db.info.get("education_schema_ready") is False:
        return
    if not family_id or child_id == "":
        raise ConflictError("清理范围无效")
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
            .where(Child.family_id == family_id, Child.id == child_id, Child.deleting.is_(True))
            .with_for_update()
        ).first() == (family_id, child_id)
    if not frozen:
        raise ConflictError("清理范围尚未冻结")
    for model in (EducationSupport, EducationTarget):
        stmt = delete(model).where(
            model.family_id == family_id, func.hex(model.family_id) == _hex(family_id)
        )
        if child_id is not None:
            stmt = stmt.where(
                model.child_id == child_id, func.hex(model.child_id) == _hex(child_id)
            )
        db.execute(stmt.execution_options(synchronize_session=False))
