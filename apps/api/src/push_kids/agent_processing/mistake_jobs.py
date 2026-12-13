"""Use the existing job lease, retry, cancellation and writeback policy."""

import hashlib
import json
from pathlib import Path
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from push_kids.agent_processing.completion_contracts import complete_attempt
from push_kids.agent_processing.mistake_extraction import ExtractedSheet, MistakeExtractor
from push_kids.persistence.models import AgentJob, LearningSubmission
from push_kids.platform.errors import ConflictError


class MistakeSink(Protocol):
    def __call__(
        self, db: Session, submission: LearningSubmission, sheet: ExtractedSheet
    ) -> None: ...


def run_mistake(
    db: Session,
    sub: LearningSubmission,
    job: AgentJob,
    paths: list[Path],
    extractor: MistakeExtractor | None,
    sink: MistakeSink | None,
    lock_scope,
) -> None:
    if not sink or not extractor:
        raise ConflictError("错题识别暂不可用")
    family, child, sid, jid = str(sub.family_id), str(sub.child_id), str(sub.id), str(job.id)
    attempt, lease = job.attempts, job.lease_until
    settings = json.loads(str(sub.input_text))
    if "contract_version" in settings:
        raise ConflictError("新版材料不能通过旧版任务处理")
    db.commit()
    checks = settings.pop("checks")
    if len(paths) != len(checks):
        raise ConflictError("题图数量已变化")
    for path, expected in zip(paths, checks, strict=True):
        with path.open("rb") as picture:
            if hashlib.file_digest(picture, "sha256").hexdigest() != expected:
                raise ConflictError("题图内容已变化")
    result = extractor(paths, settings)
    if len(result.model_dump_json().encode()) > 65536:
        raise ValueError("错题内容过多，请分批上传")
    if not lock_scope(db, family, child):
        db.rollback()
        return
    leased = db.scalar(
        select(AgentJob)
        .where(AgentJob.family_id == family, AgentJob.id == jid)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    current = db.scalar(
        select(LearningSubmission)
        .where(
            LearningSubmission.family_id == family,
            LearningSubmission.child_id == child,
            LearningSubmission.id == sid,
            LearningSubmission.intake_kind == "mistake",
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if (
        not current
        or not leased
        or current.state != "analyzing"
        or not lease
        or attempt is None
        or leased.attempts != attempt
        or leased.lease_until != lease
    ):
        db.rollback()
        return
    complete_attempt(db, leased, current, attempt, lease)
    sink(db, current, result)
    db.commit()


def job_for_input(db: Session, family: str, sid: str) -> AgentJob | None:
    return db.scalar(
        select(AgentJob)
        .where(AgentJob.family_id == family, AgentJob.submission_id == sid)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def enqueue(db: Session, family: str, sid: str, job: AgentJob | None) -> None:
    from push_kids.platform.time import utcnow

    if job:
        if job.state not in ("failed", "succeeded"):
            raise ConflictError("任务已在处理中")
        job.state = "queued"
        job.attempts = 0
        job.available_at = utcnow()
        job.lease_until = None
    else:
        db.add(AgentJob(family_id=family, submission_id=sid))


def cancel(db: Session, family: str, sid: str) -> None:
    job = job_for_input(db, family, sid)
    if job:
        job.state = "cancelled"
        job.lease_until = None
