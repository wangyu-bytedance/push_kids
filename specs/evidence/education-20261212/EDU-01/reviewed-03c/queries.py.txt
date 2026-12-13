"""Scoped, bounded projections of the current material revision."""

import hashlib
import json
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, aliased

from push_kids.material_analysis.contracts import (
    FieldValue,
    ImageRef,
    QuestionDetail,
    QuestionPage,
    SourceRef,
    SourceRefPage,
    SourceSnapshot,
)
from push_kids.material_analysis.evidence import SHARED_ROLES, source_adapter, validate_fields
from push_kids.material_analysis.models import (
    MaterialField,
    MaterialInput,
    MaterialPage,
    MaterialQuestion,
    MaterialSource,
)
from push_kids.persistence.models import (
    Child,
    Family,
    LearningSubmission,
    MediaObject,
    SubmissionMedia,
)
from push_kids.platform.context import RequestContext
from push_kids.platform.errors import AppError, ConflictError, GoneError, NotFoundError
from push_kids.platform.pagination import decode_cursor, encode_cursor


class StaleRevision(ConflictError):
    code = "stale_revision"


class InvalidCursor(AppError):
    status_code = 422
    code = "invalid_cursor"


class NeedsSplit(AppError):
    status_code = 413
    code = "needs_split"


def encoded(data: object) -> bytes:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()


def _anchor(token: str | None, scope: list[object], limit: int) -> tuple[int, str] | None:
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("invalid_input")
    if token is None:
        return None
    try:
        a = decode_cursor(token, scope)
    except ValueError:
        raise InvalidCursor("请刷新列表") from None
    if (
        set(a) != {"n", "id"}
        or type(a["n"]) is not int
        or not 1 <= a["n"] <= 100
        or not isinstance(a["id"], str)
        or not 1 <= len(a["id"]) <= 36
    ):
        raise InvalidCursor("请刷新列表")
    return a["n"], a["id"]


def _bounded_page(rows: list[tuple[int, str, Any]], limit: int, scope: list[object]) -> dict:
    count = min(len(rows), limit)
    while True:
        token = None
        if count < len(rows):
            if not count:
                raise NeedsSplit("内容过长，请拆分材料")
            n, pk, _ = rows[count - 1]
            token = encode_cursor(scope, {"n": n, "id": pk})
        data = dict(
            snapshot=hashlib.sha256(encoded(scope)).hexdigest(),
            next_cursor=token,
            items=[r[2] for r in rows[:count]],
        )
        if len(encoded({"schema_version": "edu.2", "data": data})) <= 65536:
            return data
        count -= 1


class MaterialReader:
    """One instance per authenticated request. Historical receipt access is separate."""

    def __init__(
        self,
        db: Session,
        context: RequestContext,
        child_id: str,
        batch_id: str,
        revision: int | None,
        *,
        historical_input_id: str | None = None,
    ):
        self.db = db
        self.family = context.family_id
        self.child = child_id
        self.batch = batch_id
        result = db.execute(
            select(MaterialInput, LearningSubmission, Child, Family)
            .select_from(MaterialInput)
            .join(LearningSubmission, LearningSubmission.id == MaterialInput.submission_id)
            .join(Child, Child.id == MaterialInput.child_id)
            .outerjoin(Family, Family.id == MaterialInput.family_id)
            .where(
                self._scope(MaterialInput),
                MaterialInput.submission_id == batch_id,
                MaterialInput.active.is_(True)
                if historical_input_id is None
                else MaterialInput.id == historical_input_id,
                LearningSubmission.family_id == self.family,
                LearningSubmission.child_id == child_id,
                Child.family_id == self.family,
            )
            .limit(2)
            .execution_options(populate_existing=True)
        ).one_or_none()
        if not result:
            raise NotFoundError("没有找到材料")
        current, sub, child, family = result
        if (
            (current.family_id, current.child_id, current.submission_id)
            != (self.family, child_id, batch_id)
            or (sub.family_id, sub.child_id, sub.id) != (self.family, child_id, batch_id)
            or (child.family_id, child.id) != (self.family, child_id)
            or child.deleting
            or (family is not None and (family.id != self.family or family.status != "active"))
            or historical_input_id is None
            and (sub.state == "cancelled" or current.phase in ("cancelled", "stale"))
            or historical_input_id is not None
            and (current.id != historical_input_id or sub.intake_kind != "mistake")
        ):
            raise NotFoundError("没有找到材料")
        if revision is not None and (type(revision) is not int or current.revision != revision):
            raise StaleRevision("材料版本有变化，请刷新")
        self.current = current
        self.submission = sub
        self.kind = sub.intake_kind
        self._cursor = [
            "edu.2",
            self.family,
            self.child,
            context.member_id,
            context.role,
            batch_id,
            current.id,
            current.revision,
            current.proposal_revision,
            current.decision_revision,
            current.cancel_revision,
            current.digest,
            current.phase,
        ]

    def _scope(self, table: Any):
        return and_(table.family_id == self.family, table.child_id == self.child)

    def _question_stmt(self):
        q = MaterialQuestion
        parent = aliased(MaterialQuestion)
        count = (
            select(func.count(MaterialSource.id))
            .where(self._scope(MaterialSource), MaterialSource.question_row_id == q.id)
            .correlate(q)
            .scalar_subquery()
        )
        return (
            select(q, parent.question_id, count)
            .outerjoin(
                parent,
                and_(
                    self._scope(parent),
                    parent.input_id == self.current.id,
                    parent.id == q.parent_id,
                ),
            )
            .where(self._scope(q), q.input_id == self.current.id)
        )

    def _summary(self, q: MaterialQuestion, parent: str | None, count: int) -> dict:
        if (q.family_id, q.child_id, q.input_id) != (self.family, self.child, self.current.id) or (
            q.parent_id is not None and not parent
        ):
            raise NotFoundError("没有找到题目")
        summary = (q.statement or "")[:300].strip()
        return dict(
            question_id=q.question_id,
            parent_question_id=parent,
            display_locator=q.locator,
            reading_order=q.reading_order,
            subject_id=q.subject_id,
            subject_resolution=q.subject_resolution,
            transcription_status=q.transcription_status,
            summary=summary or None,
            source_count=count,
            issue=q.issue,
        )

    def _one(self, question_id: str) -> tuple[MaterialQuestion, dict]:
        row = self.db.execute(
            self._question_stmt().where(MaterialQuestion.question_id == question_id)
        ).one_or_none()
        if not row or row[0].question_id != question_id:
            raise NotFoundError("没有找到题目")
        return row[0], self._summary(*row)

    def questions(
        self, *, limit: int = 20, cursor: str | None = None, subject_id: str | None = None
    ) -> QuestionPage:
        q = MaterialQuestion
        count_at_read = self.db.scalar(
            select(func.count(q.id)).where(self._scope(q), q.input_id == self.current.id)
        )
        scope = [*self._cursor, "questions", subject_id, "reading_order,id", count_at_read]
        stmt = self._question_stmt()
        if subject_id is not None:
            stmt = stmt.where(q.subject_id == subject_id)
        anchor = _anchor(cursor, scope, limit)
        if anchor:
            n, pk = anchor
            check = self.db.execute(stmt.where(q.reading_order == n, q.id == pk)).one_or_none()
            if not check or check[0].id != pk or (subject_id and check[0].subject_id != subject_id):
                raise InvalidCursor("请刷新列表")
            stmt = stmt.where(or_(q.reading_order > n, and_(q.reading_order == n, q.id > pk)))
        result = []
        for row, parent, count in self.db.execute(
            stmt.order_by(q.reading_order, q.id).limit(limit + 1)
        ):
            if subject_id and row.subject_id != subject_id:
                raise NotFoundError("没有找到科目")
            result.append((row.reading_order, row.id, self._summary(row, parent, count)))
        return QuestionPage.model_validate(_bounded_page(result, limit, scope))

    def _refs(
        self, row_id: str, question_id: str, *, limit: int = 20, after: int = 0
    ) -> list[tuple[int, str, SourceRef]]:
        s, p = MaterialSource, MaterialPage
        rows = self.db.execute(
            select(s, p)
            .outerjoin(p, and_(self._scope(p), p.input_id == self.current.id, p.id == s.page_id))
            .where(self._scope(s), s.question_row_id == row_id, s.ordinal > after)
            .order_by(s.ordinal, s.id)
            .limit(min(limit, 20) + 1)
        )
        refs: list[tuple[int, str, SourceRef]] = []
        for row, page in rows:
            ref = source_adapter.validate_json(row.source_ref)
            if (
                len(refs) + after >= 20
                or row.question_row_id != row_id
                or ref.question_id != question_id
                or row.id != ref.source_id
                or row.ordinal != after + len(refs) + 1
            ):
                raise GoneError("题目来源已失效")
            if isinstance(ref, ImageRef):
                if page is None or (page.media_id, page.ordinal) != (
                    ref.media_id,
                    ref.page_ordinal,
                ):
                    raise GoneError("图片来源已失效")
                frozen = SourceSnapshot.model_validate_json(page.snapshot)
                if (
                    frozen.batch_id,
                    frozen.revision,
                    frozen.page.media_id,
                    frozen.page.page_ordinal,
                    frozen.page.transform_version,
                ) != (
                    self.batch,
                    self.current.revision,
                    ref.media_id,
                    ref.page_ordinal,
                    ref.transform_version,
                ):
                    raise GoneError("图片版本已变化")
            elif row.page_id is not None:
                raise GoneError("文字来源已失效")
            refs.append((row.ordinal, row.id, ref))
        return refs

    def question(self, question_id: str) -> QuestionDetail:
        row, data = self._one(question_id)
        shared = []
        if row.parent_id:
            shared = [
                pk
                for _, pk, ref in self._refs(row.parent_id, data["parent_question_id"])
                if ref.role in SHARED_ROLES
            ]
        roles = list(
            self.db.scalars(
                select(MaterialField.role)
                .where(self._scope(MaterialField), MaterialField.question_row_id == row.id)
                .order_by(MaterialField.role)
                .limit(9)
            )
        )
        return QuestionDetail.model_validate(
            dict(
                data,
                batch_id=self.batch,
                revision=self.current.revision,
                statement=row.statement,
                shared_source_ids=shared,
                field_roles=roles,
                proposal_revision=self.current.proposal_revision,
            )
        )

    def field(self, question_id: str, role: str) -> FieldValue:
        row, _ = self._one(question_id)
        value = self.db.scalar(
            select(MaterialField.value).where(
                self._scope(MaterialField),
                MaterialField.question_row_id == row.id,
                MaterialField.role == role,
            )
        )
        if value is None:
            raise NotFoundError("没有该项转写")
        field = FieldValue.model_validate_json(value)
        if field.role != role:
            raise NotFoundError("没有该项转写")
        refs = {pk: ref for _, pk, ref in self._refs(row.id, question_id)}
        try:
            validate_fields([field], refs, parent_edits=True)
        except ValueError:
            raise GoneError("转写来源已失效") from None
        return field

    def sources(
        self, question_id: str, *, limit: int = 20, cursor: str | None = None
    ) -> SourceRefPage:
        row, _ = self._one(question_id)
        scope = [*self._cursor, "sources", question_id, "ordinal,id"]
        anchor = _anchor(cursor, scope, limit)
        if anchor:
            s = MaterialSource
            pk = self.db.scalar(
                select(s.id).where(
                    self._scope(s), s.question_row_id == row.id, s.ordinal == anchor[0]
                )
            )
            if pk != anchor[1]:
                raise InvalidCursor("请刷新列表")
        refs = self._refs(row.id, question_id, limit=limit, after=anchor[0] if anchor else 0)
        return SourceRefPage.model_validate(
            _bounded_page([(n, pk, r.model_dump()) for n, pk, r in refs], limit, scope)
        )

    def preview_media(self, question_id: str, source_id: str) -> SubmissionMedia:
        row, _ = self._one(question_id)
        ref = next((ref for _, pk, ref in self._refs(row.id, question_id) if pk == source_id), None)
        if not isinstance(ref, ImageRef):
            raise NotFoundError("没有找到题图")
        media = self.db.scalar(
            select(SubmissionMedia).where(
                SubmissionMedia.id == ref.media_id, SubmissionMedia.submission_id == self.batch
            )
        )
        if not media or media.id != ref.media_id or media.submission_id != self.batch:
            raise GoneError("题图已失效")
        if media.media_object_id:
            obj = self.db.scalar(
                select(MediaObject).where(
                    MediaObject.family_id == self.family,
                    MediaObject.submission_id == self.batch,
                    MediaObject.id == media.media_object_id,
                    MediaObject.state == "claimed",
                )
            )
            if not obj or (obj.id, obj.submission_id, obj.family_id, obj.storage_ref) != (
                media.media_object_id,
                self.batch,
                self.family,
                media.path,
            ):
                raise GoneError("题图已失效")
        return media
