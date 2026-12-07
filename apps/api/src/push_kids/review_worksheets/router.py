"""Transport validation for the current-day worksheet contract."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from push_kids.platform.context import RequestContext, request_context
from push_kids.platform.dependencies import get_db
from push_kids.review_worksheets import service

router = APIRouter(tags=["review_worksheets"])


class WorksheetRequest(BaseModel):
    day: date
    plan_id: str = Field(min_length=1, max_length=36)


class WorksheetRetryRequest(WorksheetRequest):
    failed_attempt: int = Field(ge=1, le=3)


@router.get("/children/{child_id}/review-worksheets/today")
def today(
    child_id: str,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
    day: date,
    plan_id: Annotated[str, Query(min_length=1, max_length=36)],
    include_questions: bool = False,
):
    return service.today(
        db, context.family_id, child_id, day, plan_id, include_questions=include_questions
    )


@router.post("/children/{child_id}/review-worksheets/today")
def ensure_today(
    child_id: str,
    body: WorksheetRequest,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return service.ensure_today(db, context.family_id, child_id, body.day, body.plan_id)


@router.post("/children/{child_id}/review-worksheets/today/retry")
def retry_today(
    child_id: str,
    body: WorksheetRetryRequest,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return service.retry_today(
        db, context.family_id, child_id, body.day, body.plan_id, body.failed_attempt
    )
