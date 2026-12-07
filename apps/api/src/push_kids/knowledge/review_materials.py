from __future__ import annotations

import json
from collections.abc import Iterable
from hashlib import sha256
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.knowledge.review_material_contracts import (
    MAX_RULES,
    MAX_SUBMISSION_MATERIALS,
    EditReviewMaterial,
    ExamPoint,
    Rule,
)
from push_kids.knowledge.review_models import ReviewMaterial, ReviewQuestion
from push_kids.persistence.models import Child, KnowledgeItem, LearningSubmission, Subject
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import ConflictError, NotFoundError
from push_kids.platform.time import utcnow

VISIBLE_STATES = ("pending_confirmation", "confirmed")
MAX_RETRIES = 3


def queue_now():
    # MySQL 5.7 DATETIME rounds fractional seconds. Use the same precision for
    # scheduling and comparison to make newly queued work immediately eligible.
    return utcnow().replace(microsecond=0)


def enabled(db: Session) -> bool:
    return bool(db.info.get("review_materials_enabled"))


def rules_for(material: ReviewMaterial) -> tuple[Rule, ...]:
    return tuple(Rule.model_validate(item) for item in json.loads(material.rules_json or "[]"))


def points_for(material: ReviewMaterial) -> tuple[ExamPoint, ...]:
    return tuple(
        ExamPoint.model_validate(item) for item in json.loads(material.exam_points_json or "[]")
    )


def encode(items: Iterable[Rule | ExamPoint]) -> str:
    return json.dumps([item.model_dump(mode="json") for item in items], ensure_ascii=False)


def point_key(point: ExamPoint) -> str:
    identity = [normalize_knowledge_name(point.label), normalize_knowledge_name(point.rule)]
    return sha256(json.dumps(identity, ensure_ascii=False).encode()).hexdigest()


def equivalent_questions(db: Session, material: ReviewMaterial, key: str) -> list[str]:
    if material.knowledge_id is None:
        return []
    return list(
        db.scalars(
            select(ReviewQuestion.prompt)
            .join(ReviewMaterial, ReviewMaterial.id == ReviewQuestion.material_id)
            .where(
                ReviewQuestion.family_id == material.family_id,
                ReviewQuestion.child_id == material.child_id,
                ReviewQuestion.exam_point_key == key,
                ReviewMaterial.family_id == material.family_id,
                ReviewMaterial.child_id == material.child_id,
                ReviewMaterial.knowledge_id == material.knowledge_id,
                ReviewMaterial.id != material.id,
            )
            .order_by(ReviewQuestion.id)
            .limit(2)
        )
    )


def adopt_material(db: Session, material: ReviewMaterial, knowledge_id: str) -> None:
    material.knowledge_id = knowledge_id
    questions = db.scalars(
        select(ReviewQuestion)
        .where(
            ReviewQuestion.family_id == material.family_id,
            ReviewQuestion.child_id == material.child_id,
            ReviewQuestion.material_id == material.id,
        )
        .order_by(ReviewQuestion.ordinal)
        .limit(24)
    )
    kept: dict[str, list[str]] = {}
    for question in questions:
        key = str(question.exam_point_key)
        if key not in kept:
            kept[key] = equivalent_questions(db, material, key)
        normalized = normalize_knowledge_name(str(question.prompt))
        if len(kept[key]) >= 2 or normalized in map(normalize_knowledge_name, kept[key]):
            db.delete(question)
        else:
            question.knowledge_id = knowledge_id
            kept[key].append(str(question.prompt))


def retitle_material(db: Session, material: ReviewMaterial, name: str, subject_name: str) -> None:
    if material.name == name and material.subject_name == subject_name:
        return
    db.execute(
        delete(ReviewQuestion).where(
            ReviewQuestion.family_id == material.family_id,
            ReviewQuestion.child_id == material.child_id,
            ReviewQuestion.material_id == material.id,
        )
    )
    material.name = name
    material.subject_name = subject_name
    material.revision = int(material.revision or 1) + 1
    material.checked_points_json = "[]"
    reset_job(material)


def reset_job(material: ReviewMaterial) -> None:
    material.status = "queued" if material.rules_json != "[]" else "needs_confirmation"
    if material.points_prepared and material.exam_points_json == "[]":
        material.status = "needs_confirmation"
    material.attempts = 0
    material.lease_token = None
    material.lease_until = None
    material.error_code = None
    material.available_at = queue_now()


def new_material(
    db: Session,
    *,
    family_id: str,
    child_id: str,
    source_key: str,
    name: str,
    subject_name: str,
    evidence: Iterable[str],
    submission_id: str | None = None,
    knowledge_id: str | None = None,
    knowledge_index: int | None = None,
    review_id: str | None = None,
    review_key: str | None = None,
) -> ReviewMaterial:
    texts = list(dict.fromkeys(text.strip()[:300] for text in evidence if text.strip()))
    material = ReviewMaterial(
        family_id=family_id,
        child_id=child_id,
        source_key=source_key,
        name=name,
        subject_name=subject_name,
        submission_id=submission_id,
        knowledge_id=knowledge_id,
        knowledge_index=knowledge_index,
        review_id=review_id,
        review_key=review_key,
        rules_json=encode(Rule(id=uuid4().hex, text=text) for text in texts[:MAX_RULES]),
        status="queued" if texts else "needs_confirmation",
        available_at=queue_now(),
    )
    db.add(material)
    return material


def enqueue_historical(
    db: Session, knowledge: KnowledgeItem, rules: list[str], source_key: str
) -> ReviewMaterial:
    key = f"h:{knowledge.id}:{source_key}"
    existing = db.scalar(
        select(ReviewMaterial).where(
            ReviewMaterial.family_id == knowledge.family_id,
            ReviewMaterial.child_id == knowledge.child_id,
            ReviewMaterial.source_key == key,
        )
    )
    if existing is not None:
        return existing
    subject = db.scalar(
        select(Subject.name).where(
            Subject.id == knowledge.subject_id, Subject.child_id == knowledge.child_id
        )
    )
    if subject is None:
        raise NotFoundError("知识点科目不存在")
    return new_material(
        db,
        family_id=str(knowledge.family_id),
        child_id=str(knowledge.child_id),
        source_key=key,
        name=str(knowledge.name),
        subject_name=subject,
        evidence=rules,
        knowledge_id=str(knowledge.id),
    )


def revert_historical(db: Session, family_id: str, knowledge_id: str, source_key: str) -> None:
    db.execute(
        delete(ReviewMaterial).where(
            ReviewMaterial.family_id == family_id,
            ReviewMaterial.knowledge_id == knowledge_id,
            ReviewMaterial.source_key == f"h:{knowledge_id}:{source_key}",
        )
    )


def submission_scope(
    db: Session, family_id: str, submission_id: str, *, write: bool = False
) -> LearningSubmission:
    if not enabled(db):
        raise NotFoundError("复习资料未启用")
    query = (
        select(LearningSubmission, Child)
        .join(
            Child,
            (Child.id == LearningSubmission.child_id)
            & (Child.family_id == LearningSubmission.family_id),
        )
        .where(
            LearningSubmission.id == submission_id,
            LearningSubmission.family_id == family_id,
            Child.deleting.is_(False),
        )
    )
    # Edits serialize with confirmation on the submission row.
    if write:
        query = query.with_for_update().execution_options(populate_existing=True)
    row = db.execute(query).one_or_none()
    if row is None:
        raise NotFoundError("学习记录不存在")
    submission, child = row
    if write and (not child.active or submission.state != "pending_confirmation"):
        raise ConflictError("这份学习记录无法编辑")
    return submission


def submission_materials(
    db: Session, family_id: str, submission_id: str, *, lock: bool = False
) -> list[ReviewMaterial]:
    query = (
        select(ReviewMaterial)
        .where(ReviewMaterial.family_id == family_id, ReviewMaterial.submission_id == submission_id)
        .order_by(ReviewMaterial.source_key)
        .limit(MAX_SUBMISSION_MATERIALS)
    )
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return list(db.scalars(query))


def material_view(material: ReviewMaterial) -> dict:
    fields = (
        "id",
        "knowledge_index",
        "review_id",
        "review_key",
        "knowledge_id",
        "name",
        "subject_name",
        "revision",
        "edit_version",
        "status",
    )
    return {
        **{field: getattr(material, field) for field in fields},
        "rules": rules_for(material),
        "exam_points": points_for(material),
    }


def edit_material(
    db: Session, family_id: str, submission_id: str, material_id: str, edit: EditReviewMaterial
) -> dict:
    begin_sqlite_write(db)
    submission = submission_scope(db, family_id, submission_id, write=True)
    material = db.scalar(
        select(ReviewMaterial)
        .where(
            ReviewMaterial.id == material_id,
            ReviewMaterial.family_id == family_id,
            ReviewMaterial.child_id == submission.child_id,
            ReviewMaterial.submission_id == submission_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if material is None:
        raise NotFoundError("复习资料不存在")
    if edit.revision != material.revision:
        raise ConflictError("复习资料已更新，请刷新后再编辑")
    old_rules = {rule.id: rule.text for rule in rules_for(material)}
    old_points = {point.id: point for point in points_for(material)}
    new_rules = {rule.id: rule.text for rule in edit.rules}
    kept_ids = {
        point.id
        for point in edit.exam_points
        if old_points.get(point.id) == point
        and all(old_rules.get(rule_id) == new_rules.get(rule_id) for rule_id in point.rule_ids)
    }
    if tuple(edit.rules) == rules_for(material) and tuple(edit.exam_points) == points_for(material):
        return material_view(material)
    points = [
        point if point.id in kept_ids else point.model_copy(update={"id": uuid4().hex})
        for point in edit.exam_points
    ]
    db.execute(
        delete(ReviewQuestion).where(
            ReviewQuestion.family_id == family_id,
            ReviewQuestion.child_id == submission.child_id,
            ReviewQuestion.material_id == material_id,
            ReviewQuestion.exam_point_id.not_in(kept_ids),
        )
    )
    material.revision = int(material.revision or 1) + 1
    material.rules_json = encode(edit.rules)
    material.edit_version = int(material.edit_version or 1) + 1
    material.exam_points_json = encode(points)
    material.checked_points_json = json.dumps(
        sorted(kept_ids.intersection(json.loads(material.checked_points_json or "[]")))
    )
    # A parent may edit evidence before the background job has proposed any exam points.
    material.points_prepared = bool(material.points_prepared or points)
    material.explicit_retries = 0
    reset_job(material)
    db.commit()
    return material_view(material)
