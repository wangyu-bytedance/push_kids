from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from datetime import timedelta
from time import monotonic
from typing import ParamSpec, TypeVar
from uuid import NAMESPACE_URL, uuid4, uuid5

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from push_kids.agent_processing.review_material_provider import (
    ReviewMaterialGenerationError,
    build_review_material_provider,
)
from push_kids.agent_processing.worksheet_provider import contains_review_name, sanitize_review_text
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.knowledge.review_material_contracts import (
    MAX_EXAM_POINTS,
    ExamPoint,
    GeneratedQuestion,
    Rule,
)
from push_kids.knowledge.review_materials import (
    VISIBLE_STATES,
    encode,
    equivalent_questions,
    point_key,
    points_for,
    queue_now,
    rules_for,
)
from push_kids.knowledge.review_models import ReviewMaterial, ReviewQuestion
from push_kids.persistence.models import Child, Family, KnowledgeItem, LearningSubmission
from push_kids.platform.database import Database, begin_sqlite_write
from push_kids.platform.time import utcnow

logger = logging.getLogger("push_kids.review_materials")
MAX_ATTEMPTS = 3
LEASE = timedelta(seconds=90)
MAX_RETRY_AFTER_SECONDS = 300
_P = ParamSpec("_P")
_R = TypeVar("_R")


@dataclass(frozen=True)
class Work:
    material_id: str
    family_id: str
    child_id: str
    submission_id: str | None
    token: str
    revision: int
    subject: str
    topic: str
    rules: tuple[Rule, ...]
    point: ExamPoint | None
    known_names: tuple[str, ...]


def _lock_scope(
    db: Session, family_id: str, child_id: str, submission_id: str | None
) -> Child | None:
    family = db.scalar(select(Family).where(Family.id == family_id).with_for_update())
    if family is not None and family.status != "active":
        return None
    child = db.scalar(
        select(Child).where(Child.id == child_id, Child.family_id == family_id).with_for_update()
    )
    if child is None or child.deleting:
        return None
    if not submission_id:
        return child
    state = db.scalar(
        select(LearningSubmission.state)
        .where(
            LearningSubmission.id == submission_id,
            LearningSubmission.family_id == family_id,
            LearningSubmission.child_id == child_id,
        )
        .with_for_update()
    )
    return child if state in VISIBLE_STATES else None


def _clean_point(point: ExamPoint, names: tuple[str, ...]) -> ExamPoint | None:
    fields = {
        "label": sanitize_review_text(point.label, names, 100),
        "rule": sanitize_review_text(point.rule, names, 300),
        "example": sanitize_review_text(point.example, names, 300),
    }
    if not fields["label"] or not fields["rule"]:
        return None
    return point.model_copy(update=fields)


def _material(db: Session, material_id: str, family_id: str, child_id: str):
    return db.scalar(
        select(ReviewMaterial)
        .where(
            ReviewMaterial.id == material_id,
            ReviewMaterial.family_id == family_id,
            ReviewMaterial.child_id == child_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def _current_knowledge(db: Session, material: ReviewMaterial) -> bool:
    if not material.knowledge_id:
        return True
    return (
        db.scalar(
            select(KnowledgeItem.id).where(
                KnowledgeItem.id == material.knowledge_id,
                KnowledgeItem.family_id == material.family_id,
                KnowledgeItem.child_id == material.child_id,
                KnowledgeItem.review_status != "superseded",
            )
        )
        is not None
    )


def _release(material: ReviewMaterial, status: str) -> None:
    material.status = status
    material.lease_token = None
    material.lease_until = None


def _remaining(material: ReviewMaterial) -> list[ExamPoint]:
    checked = set(json.loads(material.checked_points_json or "[]"))
    return [point for point in points_for(material) if point.id not in checked]


def _finish(db: Session, material: ReviewMaterial) -> None:
    question = db.scalar(
        select(ReviewQuestion.id)
        .where(
            ReviewQuestion.family_id == material.family_id,
            ReviewQuestion.child_id == material.child_id,
            ReviewQuestion.material_id == material.id,
        )
        .limit(1)
    )
    _release(material, "ready" if question else "needs_confirmation")


class ReviewMaterialWorker:
    def __init__(self, db: Database, settings) -> None:
        self.db = db
        self.provider = build_review_material_provider(settings)
        self.poll_seconds = max(settings.worker_poll_seconds, 1.0)
        self._rate_limited_until = 0.0
        self.stopped = asyncio.Event()

    def stop(self) -> None:
        self.stopped.set()

    async def run(self) -> None:
        while not self.stopped.is_set():
            try:
                if await self.process_one():
                    continue
            except Exception as exc:
                logger.warning("review_material_loop_failed error_type=%s", type(exc).__name__)
            with suppress(TimeoutError):
                await asyncio.wait_for(self.stopped.wait(), timeout=self.poll_seconds)

    def _claim(self) -> tuple[bool, Work | None]:
        with self.db.session_factory() as db:
            begin_sqlite_write(db)
            now = queue_now()
            due = or_(
                (ReviewMaterial.status == "queued") & (ReviewMaterial.available_at <= now),
                (ReviewMaterial.status == "running") & (ReviewMaterial.lease_until <= now),
            )
            row = db.execute(
                select(
                    ReviewMaterial.id,
                    ReviewMaterial.family_id,
                    ReviewMaterial.child_id,
                    ReviewMaterial.submission_id,
                )
                .where(due)
                .order_by(ReviewMaterial.available_at, ReviewMaterial.id)
                .limit(1)
            ).one_or_none()
            if row is None:
                return False, None
            material_id, family_id, child_id, submission_id = row
            child = _lock_scope(db, family_id, child_id, submission_id)
            material = _material(db, material_id, family_id, child_id)
            if material is None:
                return True, None
            if (
                material.status not in {"queued", "running"}
                or (material.status == "running" and material.lease_until > now)
                or (material.status == "queued" and material.available_at > now)
            ):
                return True, None
            if child is None or not _current_knowledge(db, material):
                _release(material, "cancelled")
                db.commit()
                return True, None
            if material.attempts >= MAX_ATTEMPTS:
                _release(material, "failed")
                material.error_code = "lease_expired"
                db.commit()
                return True, None
            recovering_lease = material.status == "running"
            remaining = _remaining(material) if material.points_prepared else []
            while (
                remaining and len(equivalent_questions(db, material, point_key(remaining[0]))) >= 2
            ):
                checked = json.loads(material.checked_points_json or "[]")
                material.checked_points_json = json.dumps([*checked, remaining.pop(0).id])
                material.attempts = 0
            if material.points_prepared and not remaining:
                _finish(db, material)
                db.commit()
                return True, None
            material.status = "running"
            material.attempts += 1
            material.lease_token = uuid4().hex
            material.lease_until = now + LEASE
            work = Work(
                material_id,
                family_id,
                child_id,
                submission_id,
                material.lease_token,
                material.revision,
                material.subject_name,
                material.name,
                rules_for(material),
                remaining[0] if remaining else None,
                (str(child.name),),
            )
            db.commit()
            if recovering_lease:
                logger.info("review_material_lease_recovered material_id=%s", material_id)
            return True, work

    @staticmethod
    async def _db_phase(function: Callable[_P, _R], *args: _P.args, **kwargs: _P.kwargs) -> _R:
        task = asyncio.create_task(asyncio.to_thread(function, *args, **kwargs))
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            # A database thread must finish its transaction before shutdown disposes the engine.
            try:
                await asyncio.shield(task)
            except Exception as exc:
                logger.warning(
                    "review_material_cancelled_db_phase_failed type=%s", type(exc).__name__
                )
            raise

    async def process_one(self) -> bool:
        if monotonic() < self._rate_limited_until:
            return False
        found, work = await self._db_phase(self._claim)
        if work is None:
            return found
        result: tuple[GeneratedQuestion, ...] | tuple[ExamPoint, ...]
        try:
            subject = sanitize_review_text(work.subject, work.known_names, 40)
            topic = sanitize_review_text(work.topic, work.known_names, 120)
            rules = tuple(
                rule.model_copy(update={"text": cleaned})
                for rule in work.rules
                if (cleaned := sanitize_review_text(rule.text, work.known_names, 300))
            )
            async with asyncio.timeout(LEASE.total_seconds() - 10):
                if work.point:
                    clean_point = _clean_point(work.point, work.known_names)
                    questions = (
                        await self.provider.questions(subject, topic, rules, clean_point)
                        if clean_point and set(clean_point.rule_ids) <= {rule.id for rule in rules}
                        else ()
                    )
                    result = tuple(
                        question
                        for question in questions
                        if not any(
                            contains_review_name(text, work.known_names)
                            for text in (
                                question.prompt,
                                question.answer,
                                question.explanation,
                            )
                        )
                    )
                else:
                    points = await self.provider.exam_points(subject, topic, rules)
                    result = tuple(
                        point
                        for point in points
                        if not any(
                            contains_review_name(text, work.known_names)
                            for text in (
                                point.label,
                                point.rule,
                                point.example,
                            )
                        )
                    )
        except ReviewMaterialGenerationError as exc:
            if exc.reason == "rate_limited":
                delay = max(5, min(MAX_RETRY_AFTER_SECONDS, exc.retry_after))
                self._rate_limited_until = monotonic() + delay
            await self._db_phase(
                self._write,
                work,
                (),
                error=str(exc.reason)[:40],
                retryable=exc.retryable,
                retry_after=exc.retry_after,
            )
        except TimeoutError:
            await self._db_phase(self._write, work, (), error="timeout", retryable=True)
        except Exception as exc:
            logger.warning("review_material_provider_failed error_type=%s", type(exc).__name__)
            await self._db_phase(self._write, work, (), error="provider_error", retryable=True)
        else:
            await self._db_phase(self._write, work, result)
        return True

    def _write(
        self, work: Work, result: tuple, *, error=None, retryable=False, retry_after=None
    ) -> None:
        with self.db.session_factory() as db:
            begin_sqlite_write(db)
            active = _lock_scope(db, work.family_id, work.child_id, work.submission_id)
            material = _material(db, work.material_id, work.family_id, work.child_id)
            if (
                not active
                or material is None
                or not _current_knowledge(db, material)
                or material.revision != work.revision
                or material.lease_token != work.token
                or material.lease_until <= utcnow()
            ):
                return
            if error:
                logger.info(
                    "review_material_failed material_id=%s attempt=%s reason=%s",
                    material.id,
                    material.attempts,
                    error,
                )
                retry = retryable and material.attempts < MAX_ATTEMPTS
                _release(material, "queued" if retry else "failed")
                material.error_code = error
                delay = max(
                    5 * material.attempts, min(MAX_RETRY_AFTER_SECONDS, int(retry_after or 0))
                )
                material.available_at = queue_now() + timedelta(seconds=delay)
            elif work.point:
                checked = json.loads(material.checked_points_json or "[]")
                material.checked_points_json = json.dumps([*checked, work.point.id])
                key = point_key(work.point)
                existing = {
                    normalize_knowledge_name(prompt)
                    for prompt in equivalent_questions(db, material, key)
                }
                for index, question in enumerate(result[:2], start=1):
                    normalized = normalize_knowledge_name(question.prompt)
                    if len(existing) >= 2:
                        break
                    if normalized in existing:
                        continue
                    existing.add(normalized)
                    db.add(
                        ReviewQuestion(
                            family_id=work.family_id,
                            child_id=work.child_id,
                            material_id=work.material_id,
                            knowledge_id=material.knowledge_id,
                            exam_point_id=work.point.id,
                            exam_point_key=key,
                            exam_point_label=work.point.label,
                            ordinal=index,
                            prompt=question.prompt,
                            answer=question.answer,
                            explanation=question.explanation,
                        )
                    )
                material.attempts = 0
                material.error_code = None
                material.available_at = queue_now()
                _release(material, "queued")
                if not _remaining(material):
                    db.flush()
                    _finish(db, material)
            else:
                known = {rule.id for rule in work.rules}
                points = [
                    point.model_copy(
                        update={"id": uuid5(NAMESPACE_URL, f"{work.material_id}:{point.id}").hex}
                    )
                    for point in result[:MAX_EXAM_POINTS]
                    if set(point.rule_ids) <= known
                ]
                material.exam_points_json = encode(points)
                material.points_prepared = True
                material.revision += 1
                material.attempts = 0
                material.error_code = None
                material.available_at = queue_now()
                _release(material, "queued" if points else "needs_confirmation")
            db.commit()
