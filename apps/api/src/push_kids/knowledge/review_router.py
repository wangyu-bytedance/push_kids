from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from push_kids.knowledge import review_materials, review_queries
from push_kids.knowledge.observed_queries import observed_points_page
from push_kids.knowledge.review_material_contracts import EditReviewMaterial
from push_kids.platform.context import RequestContext, request_context
from push_kids.platform.dependencies import get_db

router = APIRouter(tags=["review_materials"])
Actor = Annotated[RequestContext, Depends(request_context)]
DatabaseSession = Annotated[Session, Depends(get_db)]
Limit = Annotated[int, Query(ge=1, le=20)]
Cursor = Annotated[str | None, Query(min_length=1, max_length=36)]


@router.get("/children/{child_id}/knowledge/{knowledge_id}/observed-points")
def observed_points(
    child_id: str,
    knowledge_id: str,
    context: Actor,
    db: DatabaseSession,
    cursor: Annotated[str | None, Query(min_length=1, max_length=1500)] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
):
    return observed_points_page(
        db, context.family_id, child_id, knowledge_id, cursor=cursor, limit=limit
    )


@router.get("/submissions/{submission_id}/review-materials")
def list_materials(submission_id: str, context: Actor, db: DatabaseSession):
    submission = review_materials.submission_scope(db, context.family_id, submission_id)
    items = (
        review_materials.submission_materials(db, context.family_id, submission_id)
        if submission.state in review_materials.VISIBLE_STATES
        else []
    )
    return {"items": [review_materials.material_view(item) for item in items]}


@router.patch("/submissions/{submission_id}/review-materials/{material_id}")
def edit_material(
    submission_id: str,
    material_id: str,
    body: EditReviewMaterial,
    context: Actor,
    db: DatabaseSession,
):
    return review_materials.edit_material(db, context.family_id, submission_id, material_id, body)


@router.get("/review-materials/{material_id}/questions")
def material_questions(
    material_id: str, context: Actor, db: DatabaseSession, cursor: Cursor = None, limit: Limit = 10
):
    return review_queries.material_questions(
        db, context.family_id, material_id, cursor, limit, context.role in {"manager", "editor"}
    )


@router.get("/knowledge/{knowledge_id}/review-materials/questions")
def knowledge_questions(
    knowledge_id: str, context: Actor, db: DatabaseSession, cursor: Cursor = None, limit: Limit = 10
):
    return review_queries.knowledge_questions(
        db, context.family_id, knowledge_id, cursor, limit, context.role in {"manager", "editor"}
    )


@router.post("/review-materials/{material_id}/retry")
def retry_material(material_id: str, context: Actor, db: DatabaseSession):
    return review_queries.retry_material(db, context.family_id, material_id)
