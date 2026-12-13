"""Education API assembly. No external provider, auto-save or progress by default."""

import sqlite3
from dataclasses import dataclass
from functools import partial
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException

from push_kids.agent_processing.worker import stop_education_job
from push_kids.children.service import ChildrenService
from push_kids.curriculum_progress import router as progress
from push_kids.knowledge import education_router as knowledge
from push_kids.learning import education_router as learning
from push_kids.learning.education_service import authorize, batch_counts, cancel_drafts
from push_kids.material_analysis import router as material
from push_kids.material_analysis.contracts import (
    ActorScope,
    Capabilities,
    Capabilities03,
    Error,
    ErrorBody,
    Id,
    encode_success,
)
from push_kids.material_analysis.service import batch_snapshot, current_batch
from push_kids.mistakes import router as mistakes
from push_kids.mistakes.intake import cancel_pending as cancel_mistakes
from push_kids.persistence.education_operations import Operations
from push_kids.platform.context import RequestContext, request_context
from push_kids.platform.dependencies import get_db
from push_kids.platform.errors import AppError

DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[RequestContext, Depends(request_context)]
_BASE = "/children/{child_id}/education"
_ERRORS = {
    401: ("unauthenticated",),
    403: ("forbidden",),
    404: ("not_found",),
    409: (
        "stale_revision",
        "selection_conflict",
        "idempotency_conflict",
        "client_upgrade_required",
        "capability_unavailable",
        "consent_required",
        "in_use",
        "job_busy",
    ),
    410: ("gone",),
    413: ("needs_split",),
    422: ("invalid_input", "invalid_cursor", "invalid_evidence"),
    429: ("rate_limited",),
    500: ("internal_error",),
    503: ("dependency_failed", "lookup_unavailable"),
}


class _Failure(Exception):
    def __init__(self, status: int, code: str = ""):
        self.status = 422 if status == 400 else status if status in _ERRORS else 500
        allowed = _ERRORS[self.status]
        self.code = code if code in allowed else allowed[0]


async def _failure(request: Request, exc: Exception) -> Response:
    assert isinstance(exc, _Failure)
    body = Error(
        error=ErrorBody.model_validate(
            {
                "code": exc.code,
                "request_id": uuid4().hex,
                "message": "当前请求无法完成，请核对后重试",
                "retryable": exc.status in (429, 503),
            }
        )
    )
    return Response(
        body.model_dump_json(),
        media_type="application/json",
        status_code=exc.status,
        headers={"Cache-Control": "no-store"},
    )


def _enabled(request: Request) -> bool:
    return request.state.education_enabled


def _enabled03(request: Request) -> bool:
    return _enabled(request) and request.state.education_03


@dataclass(frozen=True)
class EducationAccess:
    """Server-owned rollout snapshot. No recognition, assisted checking or automatic writes."""

    readable: bool = False
    allow_cancel: bool = False
    allow_confirmation: bool = False
    allow_attempt_actions: bool = False

    def permits(self, operation: str) -> bool:
        if operation == "cancelPending":
            return self.allow_cancel
        if operation == "actOnAttempt":
            return self.allow_attempt_actions
        return self.allow_confirmation and operation in {
            "editAggregate",
            "confirmLearning",
            "continueSaving",
        }


def install_education(app: FastAPI, *, prefix: str) -> None:
    """Register once with all features disabled, including on a fully migrated server."""
    app.state.education_access = EducationAccess()

    async def gate(request: Request, response: Response, db: DB):
        response.headers["Cache-Control"] = "no-store"
        caps = request.headers.getlist("X-Client-Capabilities")
        if len(caps) != 1 or len(caps[0]) > 512:
            raise _Failure(409, "client_upgrade_required")
        flags = {value.strip(" ") for value in caps[0].split(",")}
        if "education-2" not in flags:
            raise _Failure(409, "client_upgrade_required")
        access: EducationAccess = request.app.state.education_access
        request.state.education_access = access
        request.state.education_enabled = (
            access.readable and db.info.get("education_schema_ready") is True
        )
        request.state.education_03 = "education-2.1" in flags
        op = request.scope["route"].operation_id
        if op in {"educationCapabilities", "readBatch"} and request.query_params:
            raise _Failure(422)
        if op != "educationCapabilities" and not _enabled(request):
            raise _Failure(409, "capability_unavailable")
        if request.method != "GET":
            if not access.permits(op):
                raise _Failure(409, "capability_unavailable")
            if op == "cancelPending" and not _enabled03(request):
                raise _Failure(409, "client_upgrade_required")
            if len(request.headers.getlist("Idempotency-Key")) != 1:
                raise _Failure(422)
        try:
            yield
        except AppError as exc:
            raise _Failure(exc.status_code, exc.code) from None
        except HTTPException as exc:
            raise _Failure(exc.status_code) from None
        except (ValueError, RequestValidationError):
            raise _Failure(422) from None
        except Exception:
            raise _Failure(500) from None

    router = APIRouter(dependencies=[Depends(gate, scope="function")])
    app.add_exception_handler(_Failure, _failure)

    @router.get(_BASE + "/capabilities", operation_id="educationCapabilities")
    def capabilities(request: Request, db: DB, actor: Actor, child_id: Id):
        scope = ActorScope(
            family_id=actor.family_id, child_id=child_id, actor_id=actor.member_id or "local"
        )
        authorize(db, scope, write=False, existing_learning=True)
        profile = ChildrenService.get_child(db, scope.family_id, child_id)
        active = _enabled(request)
        access: EducationAccess = request.state.education_access
        can_cancel = access.allow_cancel and _enabled03(request)
        data = Capabilities(
            learning=active,
            mistake=active,
            progress=False,
            assisted=False,
            auto_save=False,
            writable=active
            and profile.active is True
            and (access.allow_confirmation or access.allow_attempt_actions or can_cancel)
            and actor.role in {"manager", "editor"},
            content_versions=[],
        )
        # Negotiation describes the response shape even when every rollout flag is off.
        if request.state.education_03:
            data = Capabilities03(**data.model_dump(), contract_revision="EDU-CONTRACTS-03")
        return Response(
            encode_success(data),
            media_type="application/json",
            headers={"Cache-Control": "no-store"},
        )

    def batch_read_snapshot(db: DB) -> None:
        # This dependency runs before request_context. sqlite3's legacy mode
        # does not start a read transaction on SELECT, even after autobegin.
        if db.get_bind().dialect.name == "sqlite":
            connection = db.connection()
            driver = connection.connection.driver_connection
            if not isinstance(driver, sqlite3.Connection):
                raise RuntimeError("SQLite snapshot unavailable")
            if not driver.in_transaction:
                connection.exec_driver_sql("BEGIN")
        else:
            db.connection(execution_options={"isolation_level": "REPEATABLE READ"})

    @router.get(
        _BASE + "/batches/{batch_id}",
        operation_id="readBatch",
        dependencies=[Depends(batch_read_snapshot)],
    )
    def read_batch(request: Request, db: DB, actor: Actor, child_id: Id, batch_id: Id):
        scope = ActorScope(
            family_id=actor.family_id, child_id=child_id, actor_id=actor.member_id or "local"
        )
        read = batch_snapshot if _enabled03(request) else current_batch
        _, batch = read(
            db, scope, batch_id, counts=lambda session, i: batch_counts(session, scope, i)
        )
        return Response(
            encode_success(batch),
            media_type="application/json",
            headers={"Cache-Control": "no-store"},
        )

    router.include_router(
        material.build_router(
            enabled=_enabled,
            enabled03=_enabled03,
            registry=Operations({"editQuestion", "cancelPending"}),
            cancel_learning=partial(cancel_drafts, registry=Operations({"confirmLearning"})),
            cancel_mistake=cancel_mistakes,
            stop_job=stop_education_job,
            counts=batch_counts,
        )
    )
    router.include_router(knowledge.build_router(enabled=_enabled))
    router.include_router(
        learning.build_router(
            enabled=_enabled,
            enabled03=_enabled03,
            registry=Operations(
                {
                    "startLearning",
                    "finalizeLearning",
                    "retryPending",
                    "editAggregate",
                    "confirmLearning",
                    "continueSaving",
                    "confirmBackfill",
                }
            ),
        )
    )
    router.include_router(
        mistakes.build_router(
            enabled=_enabled,
            registry=Operations(
                {"startMistake", "recognizeMistakes", "decideMistake", "actOnAttempt"}
            ),
        )
    )
    router.include_router(
        progress.build_router(
            enabled=_enabled,
            enabled03=_enabled03,
            registry=Operations(
                {"decideProgress", "selectBackfill", "confirmBackfill", "cancelSelection"}
            ),
        )
    )
    app.include_router(router, prefix=prefix)
