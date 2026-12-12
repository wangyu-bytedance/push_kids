"""Versioned family-owned textbook context, without claiming catalog verification."""

import hashlib
import json
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from push_kids.children.curriculum_models import CurriculumPreference, CurriculumPreferenceRequest
from push_kids.children.service import ChildrenService
from push_kids.persistence.models import Child, Subject
from push_kids.platform.context import RequestContext
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from push_kids.platform.time import utcnow

MAX_CURRICULUM_PREFERENCES = 20
_CONTEXT_FIELDS = ("publisher", "edition", "starting_grade", "grade", "volume", "term")


class CurriculumPreferenceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subject_id: str = Field(min_length=1, max_length=36)
    expected_revision: int = Field(ge=0)
    publisher: str | None = Field(default=None, max_length=80)
    edition: str | None = Field(default=None, max_length=80)
    starting_grade: str | None = Field(default=None, max_length=20)
    grade: str | None = Field(default=None, max_length=20)
    volume: str | None = Field(default=None, max_length=30)
    term: str | None = Field(default=None, max_length=50)

    @field_validator(*_CONTEXT_FIELDS)
    @classmethod
    def clean_context(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("请填写教材信息，清除请明确使用空值")
        return value


class CurriculumPreferenceView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    subject_id: str
    publisher: str | None
    edition: str | None
    starting_grade: str | None
    grade: str | None
    volume: str | None
    term: str | None
    match_status: Literal["unverified"] = "unverified"


class CurriculumPreferencesView(BaseModel):
    revision: int
    items: list[CurriculumPreferenceView] = Field(max_length=MAX_CURRICULUM_PREFERENCES)
    total_count: int = Field(ge=0, le=MAX_CURRICULUM_PREFERENCES)


class CurriculumPreferenceInputError(AppError):
    status_code = 422


class CurriculumPreferences:
    @staticmethod
    def _read(db: Session, family_id: str, child: Child) -> CurriculumPreferencesView:
        rows = list(
            db.scalars(
                select(CurriculumPreference)
                .where(
                    CurriculumPreference.family_id == family_id,
                    CurriculumPreference.child_id == child.id,
                )
                .order_by(CurriculumPreference.subject_id, CurriculumPreference.id)
                .limit(MAX_CURRICULUM_PREFERENCES + 1)
            )
        )
        if len(rows) > MAX_CURRICULUM_PREFERENCES:
            raise ConflictError("教材配置数量异常，请核对后再继续")
        if child.curriculum_revision is None:
            raise RuntimeError("教材配置缺少版本")
        current_revision = db.scalar(
            select(Child.curriculum_revision).where(
                Child.family_id == family_id,
                Child.id == child.id,
            )
        )
        if current_revision != child.curriculum_revision:
            raise ConflictError("教材配置已更新，请重新读取")
        return CurriculumPreferencesView(
            revision=child.curriculum_revision,
            items=[CurriculumPreferenceView.model_validate(row) for row in rows],
            total_count=len(rows),
        )

    @classmethod
    def read(cls, db: Session, family_id: str, child_id: str) -> CurriculumPreferencesView:
        child = ChildrenService.get_child(db, family_id, child_id)
        if child.deleting:
            raise ConflictError("这个孩子的资料正在清理")
        return cls._read(db, family_id, child)

    @classmethod
    def snapshot(cls, db: Session, family_id: str, child_id: str) -> CurriculumPreferencesView:
        """Read immutable values into the caller's input snapshot without committing."""
        return cls.read(db, family_id, child_id)

    @classmethod
    def update(
        cls,
        db: Session,
        context: RequestContext,
        child_id: str,
        body: CurriculumPreferenceUpdate,
        idempotency_key: str,
    ) -> CurriculumPreferencesView:
        if context.role not in {"manager", "editor"}:
            raise ForbiddenError("当前家庭角色只有查看权限")
        begin_sqlite_write(db)
        child = ChildrenService.lock_existing_data_scope(db, context.family_id, child_id)
        if not child.active:
            raise ConflictError("这个学习档案已归档，恢复后才能修改教材")
        key_hash = hashlib.sha256(idempotency_key.encode()).hexdigest()
        digest = hashlib.sha256(
            json.dumps(
                body.model_dump(exclude_unset=True),
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        previous = db.scalar(
            select(CurriculumPreferenceRequest).where(
                CurriculumPreferenceRequest.family_id == context.family_id,
                CurriculumPreferenceRequest.child_id == child_id,
                CurriculumPreferenceRequest.key_hash == key_hash,
            )
        )
        if previous:
            if previous.payload_digest != digest:
                raise ConflictError("相同请求标识不能用于另一份教材修改")
            if previous.response_json is None:
                raise RuntimeError("教材配置请求缺少收据")
            return CurriculumPreferencesView.model_validate_json(previous.response_json)
        if child.curriculum_revision != body.expected_revision:
            raise ConflictError("教材配置已更新，请刷新后核对")
        subject = db.scalar(
            select(Subject).where(
                Subject.family_id == context.family_id,
                Subject.child_id == child_id,
                Subject.id == body.subject_id,
            )
        )
        if subject is None:
            raise NotFoundError("没有找到这个科目")
        if subject.kind != "learning" or not subject.active:
            raise CurriculumPreferenceInputError("只能为在学的学习科目配置教材")
        current = cls._read(db, context.family_id, child)
        preference = db.scalar(
            select(CurriculumPreference).where(
                CurriculumPreference.family_id == context.family_id,
                CurriculumPreference.child_id == child_id,
                CurriculumPreference.subject_id == body.subject_id,
            )
        )
        if preference is None:
            if current.total_count >= MAX_CURRICULUM_PREFERENCES:
                raise ConflictError("每个学习档案最多配置20个科目的教材")
            preference = CurriculumPreference(
                family_id=context.family_id, child_id=child_id, subject_id=body.subject_id
            )
            db.add(preference)
        for field, value in body.model_dump(exclude_unset=True).items():
            if field in _CONTEXT_FIELDS:
                setattr(preference, field, value)
        preference.updated_at = utcnow()
        changed = db.execute(
            update(Child)
            .where(
                Child.family_id == context.family_id,
                Child.id == child_id,
                Child.curriculum_revision == body.expected_revision,
                Child.active.is_(True),
                Child.deleting.is_(False),
            )
            .values(curriculum_revision=Child.curriculum_revision + 1)
            .execution_options(synchronize_session=False)
        )
        if cast(CursorResult, changed).rowcount != 1:
            raise ConflictError("教材配置已更新，请刷新后核对")
        db.flush()
        db.refresh(child)
        result = cls._read(db, context.family_id, child)
        db.add(
            CurriculumPreferenceRequest(
                family_id=context.family_id,
                child_id=child_id,
                key_hash=key_hash,
                payload_digest=digest,
                result_revision=result.revision,
                response_json=result.model_dump_json(),
            )
        )
        db.commit()
        return result
