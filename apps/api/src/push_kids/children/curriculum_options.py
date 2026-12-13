"""Children own authorized public scope selection and effective textbook interpretation."""

from datetime import date
from typing import Literal, cast

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.agent_processing.curriculum_options import (
    PUBLIC_SUBJECTS,
    CatalogOption,
    CatalogOptions,
    PublicCatalog,
)
from push_kids.children.grade_policy import canonical_grade, school_year
from push_kids.children.service import ChildrenService
from push_kids.children.term_policy import AcademicContext, current_volume
from push_kids.persistence.models import Child, Subject
from push_kids.platform.errors import AppError, ConflictError, NotFoundError
from push_kids.platform.time import local_date


class EffectiveCurriculum(BaseModel):
    subject_id: str
    publisher: str | None
    edition: str | None
    starting_grade: str | None
    grade: str | None
    volume: str | None
    term: str
    status: Literal["ready", "grade_pending", "unsupported", "needs_review"]


class CurriculumPreferenceInputError(AppError):
    status_code = 422


def catalog_for(db: Session) -> PublicCatalog | None:
    return cast(PublicCatalog | None, db.info.get("curriculum_catalog"))


def eligible_grade(child: Child, day: date) -> int | None:
    grade = canonical_grade(child.grade)
    grades = tuple(f"小学{number}年级" for number in "一二三四五六")
    if child.grade_confirmed_school_year != school_year(day) or grade not in grades:
        return None
    return grades.index(grade) + 1


def subject_scope(db: Session, family: str, child: str, subject_id: str) -> Subject:
    row = db.scalar(
        select(Subject).where(
            Subject.family_id == family,
            Subject.child_id == child,
            Subject.id == subject_id,
        )
    )
    if row is None:
        raise NotFoundError("没有找到这个科目")
    if row.kind != "learning" or not row.active:
        raise CurriculumPreferenceInputError("只能为在学的学习科目配置教材")
    return row


def read_options(db: Session, family: str, child_id: str, subject_id: str) -> CatalogOptions:
    child = ChildrenService.get_child(db, family, child_id)
    if child.deleting:
        raise ConflictError("这个孩子的资料正在清理")
    subject = subject_scope(db, family, child_id, subject_id)
    if subject.name not in PUBLIC_SUBJECTS:
        return CatalogOptions(status="unsupported", total_count=0, items=())
    grade = eligible_grade(child, local_date())
    if grade is None:
        status: Literal["grade_pending", "unsupported"] = (
            "unsupported"
            if canonical_grade(child.grade) and not str(child.grade).startswith("小学")
            else "grade_pending"
        )
        return CatalogOptions(status=status, total_count=0, items=())
    name = str(subject.name)
    source = catalog_for(db)
    # End the read transaction before any external I/O; no preference can be written here.
    db.rollback()
    if source is None:
        from push_kids.agent_processing.curriculum_options import CatalogUnavailable

        raise CatalogUnavailable("教材目录暂不可用，请稍后重试")
    return source.read(name, grade)


def matching_option(options: CatalogOptions | None, preference: dict) -> CatalogOption | None:
    if options is None:
        return None
    matches = [
        item
        for item in options.items
        if item.edition_name == preference["publisher"]
        and item.explicit_revision == preference["edition"]
        and item.starting_grade == preference["starting_grade"]
    ]
    return matches[0] if len(matches) == 1 else None


def effective_items(
    db: Session, child: Child, items: list[dict], context: AcademicContext
) -> list[EffectiveCurriculum]:
    ids = [item["subject_id"] for item in items]
    names = (
        dict(
            db.execute(
                select(Subject.id, Subject.name)
                .where(
                    Subject.family_id == child.family_id,
                    Subject.child_id == child.id,
                    Subject.id.in_(ids),
                    Subject.kind == "learning",
                    Subject.active.is_(True),
                )
                .order_by(Subject.id)
                .limit(20)
            )
            .tuples()
            .all()
        )
        if ids
        else {}
    )
    grade = eligible_grade(child, context.as_of)
    source = catalog_for(db)
    result = []
    for item in items:
        name = names.get(item["subject_id"])
        supported = name in PUBLIC_SUBJECTS
        options = source.peek(str(name), grade) if source and supported and grade else None
        chosen = matching_option(options, item)
        volume = (
            current_volume(chosen.available_volumes, context.default_volume) if chosen else None
        )
        status: Literal["ready", "grade_pending", "unsupported", "needs_review"] = (
            "unsupported"
            if not supported
            else "grade_pending"
            if grade is None
            else "ready"
            if volume
            else "needs_review"
        )
        result.append(
            EffectiveCurriculum(
                subject_id=item["subject_id"],
                publisher=item["publisher"],
                edition=item["edition"],
                starting_grade=item["starting_grade"],
                grade=canonical_grade(child.grade) if grade else None,
                volume=volume,
                term=context.term,
                status=status,
            )
        )
    return result
