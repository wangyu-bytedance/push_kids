from __future__ import annotations

import json
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Header, Query, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy.orm import Session

from push_kids.learning.draft_contracts import DiscardDraft, DraftView, SaveDraft
from push_kids.learning.media_router import router as media_router
from push_kids.learning.schemas import (
    ConfirmationResult,
    ConfirmSubmission,
    Correction,
    IntakeOptions,
    ManualLearning,
    ManualReplacement,
    MediaClaimRequest,
    MediaUploadTicket,
    MediaUploadTicketRequest,
    PhotoDraftCreate,
    ResolutionCommand,
    ResolveSelection,
    SubmissionCreate,
    SubmissionDetailView,
    SubmissionView,
)
from push_kids.learning.service import LearningService
from push_kids.media.store import LocalMediaStore, WeChatCloudMediaStore
from push_kids.platform.context import RequestContext, family_id, request_context
from push_kids.platform.dependencies import get_db
from push_kids.platform.errors import ConflictError

router = APIRouter(tags=["learning"])
router.include_router(media_router)


def _idempotency_header():
    return Header(
        alias="Idempotency-Key", min_length=8, max_length=100, pattern=r"^[A-Za-z0-9._:-]+$"
    )


@router.post("/submissions", response_model=SubmissionView, status_code=202)
def create_manual_submission(
    body: SubmissionCreate,
    request: Request,
    context: Annotated[RequestContext, Depends(request_context)],
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[
        str | None,
        Header(
            alias="Idempotency-Key", min_length=8, max_length=100, pattern=r"^[A-Za-z0-9._:-]+$"
        ),
    ] = None,
):
    item = LearningService.create_manual(
        db,
        family,
        body,
        idempotency_key,
        context=context,
        enabled=request.app.state.settings.automatic_intake_enabled,
    )
    if item.id is None:
        raise RuntimeError("submission id was not generated")
    return LearningService.get_view(db, family, item.id)


@router.post("/submissions/photo-drafts", response_model=SubmissionView, status_code=202)
def create_photo_draft(
    body: PhotoDraftCreate,
    request: Request,
    context: Annotated[RequestContext, Depends(request_context)],
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str | None, _idempotency_header()] = None,
):
    item = LearningService.create_photo_draft(
        db,
        family,
        body,
        idempotency_key,
        context=context,
        enabled=request.app.state.settings.automatic_intake_enabled,
    )
    if item.id is None:
        raise RuntimeError("submission id was not generated")
    return LearningService.get_view(db, family, item.id)


@router.post("/media/upload-tickets", response_model=MediaUploadTicket, status_code=201)
def create_media_upload_ticket(
    body: MediaUploadTicketRequest,
    request: Request,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str, _idempotency_header()],
):
    settings = request.app.state.settings
    return LearningService.issue_media_ticket(
        db,
        context,
        body,
        idempotency_key,
        settings.upload_max_bytes,
        settings.media_ticket_ttl_seconds,
    )


@router.post("/media/claims", response_model=SubmissionView)
def claim_media(
    body: MediaClaimRequest,
    request: Request,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
):
    store = request.app.state.media_store
    if not isinstance(store, WeChatCloudMediaStore):
        raise ValueError("云存储上传仅在微信云环境可用")
    item = LearningService.claim_media(db, store, context, body)
    if item.id is None:
        raise RuntimeError("submission id was not generated")
    if item.intake_kind == "mistake":
        return SubmissionView.model_validate(item)
    return LearningService.get_view(db, context.family_id, item.id)


@router.post("/submissions/upload", response_model=SubmissionView, status_code=202)
async def create_photo_submission(
    request: Request,
    child_id: Annotated[str, Form()],
    occurred_at: Annotated[datetime, Form()],
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
    files: Annotated[list[UploadFile], File()],
    context: Annotated[RequestContext, Depends(request_context)],
    save_mode: Annotated[str, Form()] = "manual_confirm",
    intake_mode: Annotated[str, Form()] = "learning",
    curriculum_context: Annotated[str | None, Form(max_length=1000)] = None,
    save_intent: Annotated[bool, Form()] = False,
    input_revision: Annotated[int | None, Form()] = None,
    expected_media_count: Annotated[int | None, Form(ge=1, le=9)] = None,
    record_another_event: Annotated[bool, Form()] = False,
    input_text: Annotated[str | None, Form()] = None,
    defer_analysis: Annotated[bool, Form()] = False,
    idempotency_key: Annotated[
        str | None,
        Header(
            alias="Idempotency-Key", min_length=8, max_length=100, pattern=r"^[A-Za-z0-9._:-]+$"
        ),
    ] = None,
):
    if request.app.state.settings.is_cloud:
        raise ConflictError("云环境请使用对象存储直传")
    media_store = LocalMediaStore(
        request.app.state.settings.media_root, request.app.state.settings.upload_max_bytes
    )
    fields = await request.form()
    if {"trusted_result", "family_id"} & set(fields):
        raise RequestValidationError(
            [{"type": "extra_forbidden", "loc": ["body"], "msg": "不能指定家庭或识别结果"}]
        )
    try:
        options = IntakeOptions.model_validate(
            dict(
                save_mode=save_mode,
                save_intent=save_intent,
                input_revision=input_revision,
                intake_mode=intake_mode,
                record_another_event=record_another_event,
                curriculum_context=json.loads(curriculum_context) if curriculum_context else None,
            )
        )
    except (ValueError, ValidationError):
        raise RequestValidationError(
            [{"type": "value_error", "loc": ["body"], "msg": "请核对上传选项"}]
        ) from None
    item = await LearningService.create_upload(
        db,
        media_store,
        family,
        child_id,
        occurred_at,
        input_text,
        files,
        idempotency_key,
        enqueue=not defer_analysis,
        options=options,
        context=context,
        enabled=request.app.state.settings.automatic_intake_enabled,
        expected=expected_media_count,
    )
    if item.id is None:
        raise RuntimeError("submission id was not generated")
    return LearningService.get_view(db, family, item.id)


@router.post("/submissions/{submission_id}/media", response_model=SubmissionView)
async def append_submission_media(
    submission_id: str,
    request: Request,
    file: Annotated[UploadFile, File()],
    context: Annotated[RequestContext, Depends(request_context)],
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
):
    if request.app.state.settings.is_cloud:
        raise ConflictError("云环境请使用对象存储直传")
    media_store = LocalMediaStore(
        request.app.state.settings.media_root, request.app.state.settings.upload_max_bytes
    )
    item = await LearningService.append_media(
        db, media_store, family, submission_id, file, context=context
    )
    if item.id is None:
        raise RuntimeError("submission id was not generated")
    if item.intake_kind == "mistake":
        return SubmissionView.model_validate(item)
    return LearningService.get_view(db, family, item.id)


@router.post("/submissions/{submission_id}/finalize", response_model=SubmissionView)
def finalize_submission(
    submission_id: str,
    context: Annotated[RequestContext, Depends(request_context)],
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
):
    item = LearningService.finalize_upload(db, family, submission_id, context=context)
    if item.id is None:
        raise RuntimeError("submission id was not generated")
    return LearningService.get_view(db, family, item.id)


@router.get("/submissions", response_model=list[SubmissionView])
def list_submissions(
    child_id: str,
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
    response: Response,
    state: str | None = None,
    pending_only: bool = False,
    offset: Annotated[int, Query(ge=0)] = 0,
    cursor: Annotated[str | None, Query(max_length=1500)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
):
    page = LearningService.list_page(
        db,
        family,
        child_id,
        state=state,
        pending_only=pending_only,
        offset=offset,
        cursor=cursor,
        limit=limit,
    )
    response.headers["X-Result-Limit"] = str(limit)
    if page["next_cursor"]:
        response.headers["X-Next-Cursor"] = page["next_cursor"]
    return page["items"]


@router.get("/children/{child_id}/learning-intake")
def intake_capabilities(
    child_id: str,
    request: Request,
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
):
    return LearningService.intake_capabilities(
        db, family, child_id, request.app.state.settings.automatic_intake_enabled
    )


@router.post("/submissions/manual-learning", response_model=SubmissionDetailView)
def manual_learning(
    body: ManualLearning,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
    key: Annotated[str, _idempotency_header()],
):
    return LearningService.manual_learning(db, context, key, body)


@router.post("/submissions/{submission_id}/manual-learning", response_model=SubmissionDetailView)
def manual_takeover(
    submission_id: str,
    body: ManualReplacement,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
    key: Annotated[str, _idempotency_header()],
):
    return LearningService.manual_learning(db, context, key, body, submission_id)


@router.post("/submissions/{submission_id}/corrections", response_model=SubmissionDetailView)
def correct_submission(
    submission_id: str,
    body: Correction,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
    key: Annotated[str, _idempotency_header()],
):
    return LearningService.correct(db, context, submission_id, body, key)


@router.get("/submissions/{submission_id}/edit-draft", response_model=DraftView)
def read_edited_draft(
    submission_id: str,
    response: Response,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
):
    response.headers["Cache-Control"] = "private, no-store"
    return LearningService.edit_draft(db, context, submission_id)


@router.put("/submissions/{submission_id}/edit-draft", response_model=DraftView)
def keep_edited_draft(
    submission_id: str,
    body: SaveDraft,
    response: Response,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
    key: Annotated[str, _idempotency_header()],
):
    response.headers["Cache-Control"] = "private, no-store"
    return LearningService.edit_draft(db, context, submission_id, body, key)


@router.get("/submissions/{submission_id}", response_model=SubmissionDetailView)
def get_submission(
    submission_id: str,
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
):
    return LearningService.get_view(db, family, submission_id)


@router.post(
    "/submissions/{submission_id}/knowledge-resolutions", response_model=SubmissionDetailView
)
def resolve_submission(
    submission_id: str,
    body: ResolveSelection,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
    key: Annotated[str, _idempotency_header()],
):
    return LearningService.resolve(db, context, submission_id, body, key)


@router.post("/submissions/{submission_id}/save-retry", response_model=SubmissionDetailView)
def retry_save(
    submission_id: str,
    body: ResolutionCommand,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
    key: Annotated[str, _idempotency_header()],
):
    return LearningService.resolve(db, context, submission_id, body, key)


@router.post("/submissions/{submission_id}/confirm", response_model=ConfirmationResult)
def confirm_submission(
    submission_id: str,
    request: Request,
    body: ConfirmSubmission,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return LearningService.confirm(
        db,
        context.family_id,
        submission_id,
        body,
        actor=context.member_id or "local",
        canonical_required=request.app.state.settings.automatic_intake_enabled,
        coverage_enabled=request.app.state.settings.coverage_enabled,
    )


@router.post("/submissions/{submission_id}/retry", response_model=SubmissionView)
def retry_submission(
    submission_id: str,
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
):
    return LearningService.retry(db, family, submission_id)


@router.post("/submissions/{submission_id}/cancel", response_model=SubmissionView)
def cancel_submission(
    submission_id: str,
    request: Request,
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
    body: DiscardDraft | None = None,
):
    return LearningService.cancel(db, request.app.state.media_store, family, submission_id, body)
