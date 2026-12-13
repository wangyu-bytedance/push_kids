from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.orm import Session

from push_kids.agent_processing.curriculum_options import CatalogOptions
from push_kids.children.curriculum_options import read_options
from push_kids.children.curriculum_preferences import (
    CurriculumPreferences,
    CurriculumPreferencesView,
    CurriculumPreferenceUpdate,
)
from push_kids.children.grade_confirmation import GradeConfirmationService
from push_kids.children.schemas import (
    ChildCreate,
    ChildUpdate,
    ChildView,
    GradeConfirmation,
    GradeConfirmationResult,
    GradeConfirmations,
    SubjectCreate,
    SubjectUpdate,
    SubjectView,
)
from push_kids.children.service import ChildrenService
from push_kids.platform.context import RequestContext, family_id, manager_context, request_context
from push_kids.platform.dependencies import get_db

router = APIRouter(tags=["children"])


@router.get("/children/{child_id}/curriculum-options", response_model=CatalogOptions)
def curriculum_options(
    child_id: str,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
    subject_id: Annotated[str, Query(min_length=1, max_length=36)],
):
    return read_options(db, context.family_id, child_id, subject_id)


@router.get("/children/{child_id}/curriculum-preferences", response_model=CurriculumPreferencesView)
def curriculum_preferences(
    child_id: str,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return CurriculumPreferences.read(db, context.family_id, child_id)


@router.put("/children/{child_id}/curriculum-preferences", response_model=CurriculumPreferencesView)
def update_curriculum_preferences(
    child_id: str,
    body: CurriculumPreferenceUpdate,
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=100)],
):
    return CurriculumPreferences.update(db, context, child_id, body, idempotency_key)


@router.get("/children/grade-confirmations", response_model=GradeConfirmations)
def grade_confirmations(
    context: Annotated[RequestContext, Depends(request_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return GradeConfirmationService.pending(
        db, context.family_id, can_confirm=context.role in {"manager", "editor"}
    )


@router.post("/children/{child_id}/grade-confirmation", response_model=GradeConfirmationResult)
def confirm_grade(
    child_id: str,
    body: GradeConfirmation,
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
):
    return GradeConfirmationService.confirm(db, family, child_id, body)


@router.get("/children", response_model=list[ChildView])
def list_children(
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
    include_archived: bool = False,
):
    return ChildrenService.list_children(db, family, include_archived)


@router.post("/children", response_model=ChildView, status_code=201)
def create_child(
    body: ChildCreate,
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
):
    return ChildrenService.create_child(db, family, body)


@router.patch("/children/{child_id}", response_model=ChildView)
def update_child(
    child_id: str,
    body: ChildUpdate,
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
):
    return ChildrenService.update_child(db, family, child_id, body)


@router.post("/children/{child_id}/archive", response_model=ChildView)
def archive_child(
    child_id: str,
    context: Annotated[RequestContext, Depends(manager_context)],
    db: Annotated[Session, Depends(get_db)],
):
    """Archiving hides a profile from the whole family, so it stays a manager decision."""
    return ChildrenService.archive_child(db, context.family_id, child_id, context.actor_binding_id)


@router.post("/children/{child_id}/restore", response_model=ChildView)
def restore_child(
    child_id: str,
    context: Annotated[RequestContext, Depends(manager_context)],
    db: Annotated[Session, Depends(get_db)],
):
    return ChildrenService.restore_child(db, context.family_id, child_id, context.actor_binding_id)


@router.get("/children/{child_id}/subjects", response_model=list[SubjectView])
def list_subjects(
    child_id: str,
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
):
    return ChildrenService.list_subjects(db, family, child_id)


@router.post("/subjects", response_model=SubjectView, status_code=201)
def create_subject(
    body: SubjectCreate,
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
):
    return ChildrenService.create_subject(db, family, body)


@router.patch("/subjects/{subject_id}", response_model=SubjectView)
def update_subject(
    subject_id: str,
    body: SubjectUpdate,
    family: Annotated[str, Depends(family_id)],
    db: Annotated[Session, Depends(get_db)],
):
    return ChildrenService.update_subject(db, family, subject_id, body)
