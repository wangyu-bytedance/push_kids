"""Inject learning's transaction boundary into the analysis worker."""

from datetime import datetime

from sqlalchemy.orm import Session

from push_kids.agent_processing.contracts import AnalysisProposal
from push_kids.learning.service import LearningService
from push_kids.persistence.models import AgentJob, LearningSubmission


def complete_analysis(
    db: Session,
    job: AgentJob,
    submission: LearningSubmission,
    proposal: AnalysisProposal | None,
    attempt: int,
    lease: datetime,
    *,
    automatic_enabled: bool,
) -> bool:
    return LearningService.complete_analysis(
        db, job, submission, proposal, attempt, lease, automatic_enabled=automatic_enabled
    )
