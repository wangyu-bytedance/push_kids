"""Knowledge-owned confirmation clock and bounded context, independent of its consumers."""

from sqlalchemy import Column, Date, ForeignKey, Integer, String, delete, func, or_, select
from sqlalchemy.orm import Session

from push_kids.knowledge.math_concepts import (
    DECOMPOSITION_ALIASES,
    DECOMPOSITION_CATEGORY,
    DECOMPOSITION_EXCLUDED_CATEGORIES,
    DECOMPOSITION_NAME,
    DECOMPOSITION_NUMBERS,
    DECOMPOSITION_PARALLEL_PATTERN,
    DECOMPOSITION_QUALIFIED_PATTERN,
    is_number_decomposition,
)
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.persistence.models import Base, Child, KnowledgeItem, Subject
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import local_date


class KnowledgeInputClock(Base):
    __tablename__ = "knowledge_input_clocks"
    family_id = Column(String(80), primary_key=True)
    child_id = Column(String(36), ForeignKey("children.id"), primary_key=True)
    observed_since = Column(Date, nullable=False)
    last_new_confirmed_on = Column(Date, nullable=True)
    input_revision = Column(Integer, nullable=False, default=0)


def decomposition_alias_predicate():
    """Bounded legacy names shared by migration suggestions and draft confirmation."""
    # Limit the name-pattern check to numeric prefixes of the tenant's identity index.
    # Keep the original separators for cases like 6、7, whose search name loses punctuation.
    compound_name = func.replace(func.replace(KnowledgeItem.name, " ", ""), "　", "")
    numeric_prefix = or_(
        *(KnowledgeItem.normalized_name.like(number + "%") for number in DECOMPOSITION_NUMBERS)
    )
    compound = numeric_prefix & compound_name.regexp_match(DECOMPOSITION_PARALLEL_PATTERN)
    qualified = or_(
        numeric_prefix, KnowledgeItem.normalized_name.like(DECOMPOSITION_NAME + "%")
    ) & compound_name.regexp_match(DECOMPOSITION_QUALIFIED_PATTERN)
    return or_(KnowledgeItem.normalized_name.in_(DECOMPOSITION_ALIASES), compound, qualified)


def decomposition_category_predicate():
    return or_(
        KnowledgeItem.category.is_(None),
        ~or_(
            *(
                KnowledgeItem.category.contains(marker)
                for marker in DECOMPOSITION_EXCLUDED_CATEGORIES
            )
        ),
    )


def decomposition_identity(
    db: Session,
    *,
    family_id: str,
    child_id: str,
    subject_id: str,
    name: str,
    selected_id: str | None,
) -> KnowledgeItem | None:
    """Resolve under the confirmation Child lock without merging old review progress."""
    by_subject = (
        select(KnowledgeItem)
        .where(
            KnowledgeItem.family_id == family_id,
            KnowledgeItem.child_id == child_id,
            KnowledgeItem.subject_id == subject_id,
            decomposition_category_predicate(),
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    scoped = by_subject.where(KnowledgeItem.review_status == "normal")
    if selected_id:
        row = db.scalar(scoped.where(KnowledgeItem.id == selected_id))
        if row is None or not is_number_decomposition("数学", str(row.name), str(row.category)):
            raise ValueError("关联知识点与所选科目或编辑内容不一致，请取消关联后重试")
        return row
    # Prefer an established canonical identity, including a parent-selected category.
    canonical = list(
        db.scalars(scoped.where(KnowledgeItem.normalized_name == DECOMPOSITION_NAME).limit(2))
    )
    if len(canonical) == 1:
        return canonical[0]
    # An exact legacy title remains a concrete way to choose an older item in existing clients.
    exact = list(
        db.scalars(
            scoped.where(KnowledgeItem.normalized_name == normalize_knowledge_name(name)).limit(2)
        )
    )
    if len(exact) == 1:
        return exact[0]
    aliases = list(db.scalars(scoped.where(decomposition_alias_predicate()).limit(2)))
    if len(aliases) == 1:
        return aliases[0]
    if len(aliases) > 1 or len(canonical) > 1 or len(exact) > 1:
        raise ConflictError(
            "已有多项数的分合复习，请把该条名称改为要关联的已有条目完整名称，或先移除此条并确认其他内容"
        )
    # A superseded canonical row still owns its unique identity. A later confirmed
    # occurrence can reference it without reactivating automatic scheduling.
    return db.scalar(
        by_subject.where(
            KnowledgeItem.normalized_name == DECOMPOSITION_NAME,
            KnowledgeItem.category == DECOMPOSITION_CATEGORY,
            KnowledgeItem.review_status == "superseded",
        )
    )


def record_confirmation(db: Session, family_id: str, child_id: str, *, new_knowledge: bool) -> None:
    """Called under the caller's Child lock, in the same confirmation transaction."""
    clock = db.scalar(
        select(KnowledgeInputClock)
        .where(
            KnowledgeInputClock.family_id == family_id,
            KnowledgeInputClock.child_id == child_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    today = local_date()
    if clock is None:
        clock = KnowledgeInputClock(
            family_id=family_id, child_id=child_id, observed_since=today, input_revision=0
        )
        db.add(clock)
    clock.input_revision = int(clock.input_revision or 0) + 1
    if new_knowledge:
        clock.last_new_confirmed_on = today


def invalidate_input(db: Session, family_id: str, child_id: str) -> None:
    record_confirmation(db, family_id, child_id, new_knowledge=False)


def get_context(db: Session, family_id: str, child_id: str, *, child: Child | None = None) -> dict:
    """Reuse a caller's locked child snapshot, validating its scope before reading context."""
    if child is None:
        child = db.scalar(select(Child).where(Child.family_id == family_id, Child.id == child_id))
    if child is None or child.family_id != family_id or child.id != child_id:
        return {}
    clock = db.get(KnowledgeInputClock, (family_id, child_id))
    subjects = list(
        db.execute(
            select(Subject.id, Subject.name)
            .where(
                Subject.family_id == family_id,
                Subject.child_id == child_id,
                Subject.active.is_(True),
                Subject.kind == "learning",
            )
            .order_by(Subject.id)
            .limit(30)
        )
    )
    rows = list(
        db.execute(
            select(
                KnowledgeItem.id,
                KnowledgeItem.subject_id,
                KnowledgeItem.name,
                KnowledgeItem.category,
                KnowledgeItem.created_at,
            )
            .where(
                KnowledgeItem.family_id == family_id,
                KnowledgeItem.child_id == child_id,
                KnowledgeItem.review_status == "normal",
                KnowledgeItem.subject_id.in_([s.id for s in subjects]),
            )
            .order_by(KnowledgeItem.created_at.desc(), KnowledgeItem.id.desc())
            .limit(20)
        )
    )
    return {
        "grade": child.grade,
        "active": bool(child.active and not child.deleting),
        "observed_since": clock.observed_since.isoformat()
        if clock and clock.observed_since
        else None,
        "last_new_confirmed_on": clock.last_new_confirmed_on.isoformat()
        if clock and clock.last_new_confirmed_on
        else None,
        "input_revision": int(clock.input_revision or 0) if clock else 0,
        "subjects": [{"id": s.id, "name": s.name} for s in subjects],
        "knowledge": [
            {
                "alias": f"K{i + 1}",
                "id": k.id,
                "subject_id": k.subject_id,
                "name": k.name,
                "category": k.category,
                "confirmed_at": k.created_at.isoformat(),
            }
            for i, k in enumerate(rows)
        ],
        "coverage": "recent_confirmed_max20",
        "truncated": len(rows) == 20,
    }


def purge_context(db: Session, family_id: str, child_id: str | None = None) -> None:
    query = delete(KnowledgeInputClock).where(KnowledgeInputClock.family_id == family_id)
    if child_id:
        query = query.where(KnowledgeInputClock.child_id == child_id)
    db.execute(query)
