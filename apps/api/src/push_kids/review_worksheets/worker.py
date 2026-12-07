"""Durable local worksheet worker; cloud activation needs a supported executor."""

import asyncio
import json
import logging
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from datetime import date, timedelta
from time import monotonic
from typing import ParamSpec, TypeVar
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select, update

from push_kids.agent_processing.worksheet_contracts import (
    WorksheetGeneration,
    WorksheetGenerationError,
    WorksheetInput,
)
from push_kids.agent_processing.worksheet_provider import validate_worksheet_source
from push_kids.children.grade_policy import canonical_grade
from push_kids.persistence.models import Child, Family
from push_kids.planning.worksheet_projection import selected_worksheet_items
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import AppError
from push_kids.review_worksheets.clock import database_now
from push_kids.review_worksheets.models import ReviewWorksheet, ReviewWorksheetQuestion

logger = logging.getLogger(__name__)
_KINDS = {"calculation", "fill_blank", "short_answer", "oral"}
_SHANGHAI = ZoneInfo("Asia/Shanghai")
_P = ParamSpec("_P")
_R = TypeVar("_R")


@dataclass(frozen=True)
class ClaimedWorksheet:
    id: str
    family_id: str
    child_id: str
    plan_id: str
    day: date
    token: str
    grade: str | None
    known_names: tuple[str, ...]
    inputs: tuple[WorksheetInput, ...]
    row_ids: tuple[str, ...]
    attempt: int


@dataclass(frozen=True)
class AttemptOutcome:
    state: str
    citations: int | None
    failure_code: str


class ReviewWorksheetWorker:
    def __init__(self, database, provider, *, search_enabled: bool, poll_seconds: float = 1):
        self.database = database
        self.provider = provider
        self.search_enabled = search_enabled
        self.poll_seconds = poll_seconds
        self._stop = asyncio.Event()
        self._process_lock = asyncio.Lock()
        self._maintenance_at = 0.0
        self._running = False
        self._healthy = False

    @property
    def is_ready(self) -> bool:
        return self._running and self._healthy and not self._stop.is_set()

    def stop(self) -> None:
        self._stop.set()

    async def run(self) -> None:
        self._running = True
        self._healthy = False
        try:
            while not self._stop.is_set():
                delay = self.poll_seconds
                try:
                    processed = await self.process_one()
                except Exception as exc:
                    self._healthy = False
                    logger.error("worksheet_worker_iteration_failed type=%s", type(exc).__name__)
                    processed = False
                    delay = max(delay, 1.0)
                if not processed:
                    with suppress(asyncio.TimeoutError):
                        await asyncio.wait_for(self._stop.wait(), timeout=delay)
        finally:
            self._healthy = False
            self._running = False

    @staticmethod
    async def _db_phase(function: Callable[_P, _R], *args: _P.args, **kwargs: _P.kwargs) -> _R:
        task = asyncio.create_task(asyncio.to_thread(function, *args, **kwargs))
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            # A thread cannot be stopped at its transaction boundary. Join it before
            # the worker exits so the engine is not disposed during a late commit.
            try:
                await asyncio.shield(task)
            except Exception as exc:
                logger.error("worksheet_cancelled_db_phase_failed type=%s", type(exc).__name__)
            raise

    async def process_one(self) -> bool:
        async with self._process_lock:
            return await self._process_one()

    async def _process_one(self) -> bool:
        if monotonic() >= self._maintenance_at:
            await self._db_phase(self.purge_expired)
            self._maintenance_at = monotonic() + 30
        claim = await self._db_phase(self._claim_one)
        self._healthy = True
        if claim is None:
            return False
        started = monotonic()
        search_calls: int | None = None
        generation_calls: int | None = None
        outcome: AttemptOutcome | None = None
        try:
            result = await asyncio.wait_for(
                self.provider.generate(
                    claim.inputs,
                    claim.grade,
                    search_enabled=self.search_enabled and claim.grade is not None,
                    known_names=claim.known_names,
                    deadline=monotonic() + 45,
                ),
                timeout=45,
            )
            search_calls = result.search_calls
            generation_calls = result.generation_calls
        except WorksheetGenerationError as exc:
            outcome = await self._db_phase(self._fail, claim, exc.reason, retryable=exc.retryable)
        except TimeoutError:
            outcome = await self._db_phase(self._fail, claim, "generation_timeout", retryable=True)
        except asyncio.CancelledError:
            outcome = await self._db_phase(
                self._fail, claim, "generation_unavailable", retryable=True
            )
            raise
        except Exception:
            outcome = await self._db_phase(
                self._fail, claim, "generation_unavailable", retryable=True
            )
        else:
            outcome = await self._db_phase(self._complete, claim, result)
        finally:
            recorded = outcome or AttemptOutcome("error", None, "internal_error")
            duration_ms = min(max(int((monotonic() - started) * 1000), 0), 120_000)
            logger.info(
                "worksheet_attempt outcome=%s duration_ms=%d attempt=%s "
                "search_calls=%s generation_calls=%s citations=%s failure_code=%s",
                recorded.state,
                duration_ms,
                self._metric_count(claim.attempt, 3),
                self._metric_count(search_calls, 1),
                self._metric_count(generation_calls, 1),
                self._metric_count(recorded.citations, 6),
                recorded.failure_code,
            )
        return True

    @staticmethod
    def _metric_count(value: int | None, maximum: int) -> str:
        return str(value) if type(value) is int and 0 <= value <= maximum else "unknown"

    def _claim_one(self) -> ClaimedWorksheet | None:
        with self.database.session_factory() as db:
            now = database_now(db)
            queued = db.execute(
                select(
                    ReviewWorksheet.id,
                    ReviewWorksheet.family_id,
                    ReviewWorksheet.child_id,
                    ReviewWorksheet.available_at,
                )
                .where(ReviewWorksheet.state == "queued", ReviewWorksheet.available_at <= now)
                .order_by(ReviewWorksheet.available_at, ReviewWorksheet.id)
                .with_hint(
                    ReviewWorksheet, "FORCE INDEX (ix_worksheet_claim)", dialect_name="mysql"
                )
                .limit(1)
            ).first()
            expired = db.execute(
                select(
                    ReviewWorksheet.id,
                    ReviewWorksheet.family_id,
                    ReviewWorksheet.child_id,
                    ReviewWorksheet.lease_until,
                )
                .where(ReviewWorksheet.state == "running", ReviewWorksheet.lease_until < now)
                .order_by(ReviewWorksheet.lease_until, ReviewWorksheet.id)
                .with_hint(
                    ReviewWorksheet, "FORCE INDEX (ix_worksheet_lease)", dialect_name="mysql"
                )
                .limit(1)
            ).first()
            candidate = min(
                (item for item in (queued, expired) if item is not None),
                key=lambda item: (item[3], item[0]),
                default=None,
            )
        if candidate is None:
            return None
        worksheet_id, family_id, child_id, _ = candidate
        with self.database.session_factory() as db:
            begin_sqlite_write(db)
            family = db.scalar(select(Family).where(Family.id == family_id).with_for_update())
            child = db.scalar(
                select(Child)
                .where(Child.family_id == family_id, Child.id == child_id)
                .with_for_update()
            )
            worksheet = db.scalar(
                select(ReviewWorksheet)
                .where(
                    ReviewWorksheet.id == worksheet_id,
                    ReviewWorksheet.family_id == family_id,
                    ReviewWorksheet.child_id == child_id,
                )
                .with_for_update()
                .execution_options(populate_existing=True)
            )
            now = database_now(db)
            if worksheet is None or worksheet.state not in {"queued", "running"}:
                return None
            if worksheet.state == "running" and (
                worksheet.lease_until is None or worksheet.lease_until >= now
            ):
                return None
            if worksheet.state == "queued" and worksheet.available_at > now:
                return None
            if (
                not db.info.get("review_worksheets_enabled", False)
                or (family is not None and family.status != "active")
                or child is None
                or not child.active
                or child.deleting
                or worksheet.plan_date != now.astimezone(_SHANGHAI).date()
            ):
                worksheet.state = "cancelled"
                worksheet.safe_error_code = "scope_unavailable"
                worksheet.lease_token = worksheet.lease_until = None
                db.commit()
                return None
            if worksheet.attempts >= 2 + worksheet.explicit_retries:
                worksheet.state = "failed"
                worksheet.failed_attempt = worksheet.attempts
                worksheet.safe_error_code = "attempts_exhausted"
                worksheet.lease_token = worksheet.lease_until = None
                db.commit()
                return None
            try:
                valid = selected_worksheet_items(
                    db, family_id, child_id, worksheet.plan_id, worksheet.plan_date, current=True
                )
            except AppError:
                worksheet.state = "cancelled"
                worksheet.safe_error_code = "plan_unavailable"
                worksheet.lease_token = worksheet.lease_until = None
                db.commit()
                return None
            valid_by_id = {item.id: item for item in valid}
            rows = list(
                db.scalars(
                    select(ReviewWorksheetQuestion)
                    .where(
                        ReviewWorksheetQuestion.family_id == family_id,
                        ReviewWorksheetQuestion.child_id == child_id,
                        ReviewWorksheetQuestion.worksheet_id == worksheet_id,
                    )
                    .order_by(ReviewWorksheetQuestion.ordinal, ReviewWorksheetQuestion.id)
                    .limit(7)
                )
            )
            if len(rows) > 6:
                raise RuntimeError("worksheet question cap exceeded")
            selected = [
                (row, valid_by_id[row.plan_item_id])
                for row in rows
                if row.plan_item_id in valid_by_id
            ]
            if not selected:
                worksheet.state = "cancelled"
                worksheet.safe_error_code = "items_unavailable"
                worksheet.lease_token = worksheet.lease_until = None
                db.commit()
                return None
            token = str(uuid4())
            previous_state = worksheet.state
            expected_attempts = int(worksheet.attempts)
            claim_scope = [
                ReviewWorksheet.id == worksheet_id,
                ReviewWorksheet.family_id == family_id,
                ReviewWorksheet.child_id == child_id,
                ReviewWorksheet.state == previous_state,
                ReviewWorksheet.attempts == expected_attempts,
            ]
            if previous_state == "running":
                claim_scope.extend(
                    [
                        ReviewWorksheet.lease_token == worksheet.lease_token,
                        ReviewWorksheet.lease_until < now,
                    ]
                )
            else:
                claim_scope.append(ReviewWorksheet.available_at <= now)
            claim_result = db.execute(
                update(ReviewWorksheet)
                .where(*claim_scope)
                .values(
                    state="running",
                    attempts=expected_attempts + 1,
                    lease_token=token,
                    lease_until=now + timedelta(seconds=90),
                    updated_at=now,
                )
            )
            if getattr(claim_result, "rowcount", 0) != 1:
                db.rollback()
                return None
            claim = ClaimedWorksheet(
                id=worksheet.id,
                family_id=family_id,
                child_id=child_id,
                plan_id=worksheet.plan_id,
                day=worksheet.plan_date,
                token=token,
                grade=canonical_grade(child.grade),
                known_names=(child.name,),
                inputs=tuple(
                    WorksheetInput(
                        alias=f"q{row.ordinal + 1}",
                        subject=item.subject_name,
                        knowledge_title=item.knowledge_name,
                        review_action=item.review_method,
                    )
                    for row, item in selected
                ),
                row_ids=tuple(row.id for row, _ in selected),
                attempt=expected_attempts + 1,
            )
            db.commit()
            return claim

    def _locked_current(self, db, claim: ClaimedWorksheet):
        begin_sqlite_write(db)
        family = db.scalar(select(Family).where(Family.id == claim.family_id).with_for_update())
        child = db.scalar(
            select(Child)
            .where(Child.family_id == claim.family_id, Child.id == claim.child_id)
            .with_for_update()
        )
        worksheet = db.scalar(
            select(ReviewWorksheet)
            .where(
                ReviewWorksheet.id == claim.id,
                ReviewWorksheet.family_id == claim.family_id,
                ReviewWorksheet.child_id == claim.child_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        now = database_now(db)
        if (
            worksheet is None
            or worksheet.state != "running"
            or worksheet.lease_token != claim.token
            or worksheet.lease_until is None
            or worksheet.lease_until <= now
        ):
            return None, now
        if (
            not db.info.get("review_worksheets_enabled", False)
            or (family is not None and family.status != "active")
            or child is None
            or not child.active
            or child.deleting
            or worksheet.plan_date != now.astimezone(_SHANGHAI).date()
        ):
            worksheet.state = "cancelled"
            worksheet.safe_error_code = "scope_unavailable"
            worksheet.lease_token = worksheet.lease_until = None
            db.commit()
            return None, now
        return worksheet, now

    def _complete(self, claim: ClaimedWorksheet, result: WorksheetGeneration) -> AttemptOutcome:
        aliases = [item.alias for item in claim.inputs]
        by_alias = {item.alias: item for item in result.questions}
        if len(by_alias) != len(result.questions) or not set(by_alias) <= set(aliases):
            return self._fail(claim, "unsafe_output", retryable=False)
        if result.search_status not in {"used", "no_reference", "unavailable", "not_requested"}:
            return self._fail(claim, "unsafe_output", retryable=False)
        for question in result.questions:
            if (
                question.question_type not in _KINDS
                or not 1 <= len(question.prompt) <= 240
                or not 1 <= len(question.answer) <= 120
                or not 1 <= len(question.explanation) <= 240
            ):
                return self._fail(claim, "unsafe_output", retryable=False)
            if question.source is not None and not validate_worksheet_source(question.source):
                return self._fail(claim, "unsafe_output", retryable=False)
        # Leave room for server-owned subject/knowledge labels and response metadata.
        if len(json.dumps(result.model_dump(), ensure_ascii=False).encode("utf-8")) > 19 * 1024:
            return self._fail(claim, "unsafe_output", retryable=False)
        with self.database.session_factory() as db:
            worksheet, now = self._locked_current(db, claim)
            if worksheet is None:
                return AttemptOutcome("stale", None, "lease_lost")
            try:
                valid = selected_worksheet_items(
                    db, claim.family_id, claim.child_id, claim.plan_id, claim.day, current=True
                )
            except AppError:
                worksheet.state = "cancelled"
                worksheet.safe_error_code = "plan_unavailable"
                worksheet.lease_token = worksheet.lease_until = None
                db.commit()
                return AttemptOutcome("cancelled", 0, "plan_unavailable")
            valid_ids = {item.id for item in valid}
            rows = list(
                db.scalars(
                    select(ReviewWorksheetQuestion)
                    .where(
                        ReviewWorksheetQuestion.family_id == claim.family_id,
                        ReviewWorksheetQuestion.child_id == claim.child_id,
                        ReviewWorksheetQuestion.worksheet_id == claim.id,
                    )
                    .order_by(ReviewWorksheetQuestion.ordinal, ReviewWorksheetQuestion.id)
                    .limit(7)
                )
            )
            if len(rows) > 6:
                raise RuntimeError("worksheet question cap exceeded")
            claimed_ids = set(claim.row_ids)
            used = 0
            citations = 0
            for row in rows:
                if row.id not in claimed_ids or row.plan_item_id not in valid_ids:
                    db.delete(row)
                    continue
                generated_question = by_alias.get(f"q{row.ordinal + 1}")
                if generated_question is None:
                    db.delete(row)
                    continue
                row.kind = generated_question.question_type
                row.prompt = generated_question.prompt
                row.answer = generated_question.answer
                row.explanation = generated_question.explanation
                source = generated_question.source
                row.source_title = source.title if source else None
                row.source_domain = source.domain if source else None
                row.source_url = source.url if source else None
                citations += int(source is not None)
                used += 1
            worksheet.state = "succeeded" if used else "cancelled"
            worksheet.search_status = (
                "no_reference"
                if result.search_status == "used" and not citations
                else result.search_status
            )
            worksheet.safe_error_code = None if used else "items_unavailable"
            worksheet.lease_token = worksheet.lease_until = None
            worksheet.updated_at = now
            db.commit()
            return AttemptOutcome(
                "succeeded" if used else "cancelled",
                citations,
                "none" if used else "items_unavailable",
            )

    def _fail(self, claim: ClaimedWorksheet, reason: str, *, retryable: bool) -> AttemptOutcome:
        with self.database.session_factory() as db:
            worksheet, now = self._locked_current(db, claim)
            if worksheet is None:
                return AttemptOutcome("stale", None, "lease_lost")
            if retryable and worksheet.attempts < 2 + worksheet.explicit_retries:
                worksheet.state = "queued"
                worksheet.available_at = now + timedelta(seconds=10)
            else:
                worksheet.state = "failed"
                worksheet.failed_attempt = worksheet.attempts
            worksheet.safe_error_code = (
                "terminal_failure"
                if not retryable and reason != "unsafe_output"
                else reason
                if reason
                in {
                    "unsafe_output",
                    "generation_timeout",
                    "generation_unavailable",
                    "attempts_exhausted",
                }
                else "generation_unavailable"
            )
            worksheet.lease_token = worksheet.lease_until = None
            worksheet.updated_at = now
            db.commit()
            return AttemptOutcome(worksheet.state, None, worksheet.safe_error_code)

    def purge_expired(self) -> int:
        with self.database.session_factory() as db:
            now = database_now(db)
            today = now.astimezone(_SHANGHAI).date()
            ids = list(
                db.scalars(
                    select(ReviewWorksheet.id)
                    .where(ReviewWorksheet.plan_date < today)
                    .order_by(ReviewWorksheet.plan_date, ReviewWorksheet.id)
                    .limit(50)
                )
            )
            if ids:
                db.execute(
                    delete(ReviewWorksheetQuestion).where(
                        ReviewWorksheetQuestion.worksheet_id.in_(ids)
                    )
                )
                db.execute(delete(ReviewWorksheet).where(ReviewWorksheet.id.in_(ids)))
                db.commit()
            return len(ids)
