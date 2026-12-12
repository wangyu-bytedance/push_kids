"""Analysis hands approved plans to the application without importing a consumer."""

from datetime import datetime
from typing import Protocol

from sqlalchemy.orm import Session

from push_kids.agent_processing.checkpoints import purge_stages
from push_kids.agent_processing.contracts import AnalysisProposal
from push_kids.persistence.models import AgentJob, JobState, LearningSubmission
from push_kids.platform.errors import ConflictError
from push_kids.platform.time import utcnow


class AnalysisCompletionSink(Protocol):
    def __call__(
        self,
        db: Session,
        job: AgentJob,
        submission: LearningSubmission,
        proposal: AnalysisProposal | None,
        attempt: int,
        lease: datetime,
    ) -> bool: ...


def complete_attempt(
    db: Session, job: AgentJob, submission: LearningSubmission, attempt: int, lease: datetime
) -> None:
    if (
        job.family_id != submission.family_id
        or job.submission_id != submission.id
        or job.state != JobState.running.value
        or job.attempts != attempt
        or job.lease_until != lease
        or lease <= utcnow()
    ):
        raise ConflictError("分析任务已失效")
    job.state = JobState.succeeded.value
    purge_stages(db, str(submission.family_id), submission_id=str(submission.id))
