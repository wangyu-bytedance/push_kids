"""Family-scoped worksheet reservation, reads, retries, and owner purge."""

from datetime import date
from typing import cast
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from push_kids.children.service import ChildrenService
from push_kids.persistence.models import Child, Family
from push_kids.planning.worksheet_projection import (
    WorksheetPlanItem,
    selected_worksheet_items,
)
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import ConflictError
from push_kids.review_worksheets.bank import snapshot
from push_kids.review_worksheets.clock import database_now
from push_kids.review_worksheets.models import ReviewWorksheet, ReviewWorksheetQuestion

_SHANGHAI = ZoneInfo("Asia/Shanghai")
_LABEL_CONTROLS = dict.fromkeys((*range(32), *range(127, 160)))


def first_six_across_subjects(items: list[WorksheetPlanItem]) -> list[WorksheetPlanItem]:
    """Cover different subjects first, then remaining items in original plan order."""
    pending = [item for item in items if item.state == "pending"]
    first: list[WorksheetPlanItem] = []
    seen: set[str] = set()
    for item in pending:
        if item.subject_id not in seen:
            first.append(item)
            seen.add(item.subject_id)
    chosen = first[:6]
    chosen_ids = {item.id for item in chosen}
    for item in pending:
        if len(chosen) == 6:
            break
        if item.id not in chosen_ids:
            chosen.append(item)
            chosen_ids.add(item.id)
    return chosen


def _today(db: Session, day: date) -> None:
    if day != database_now(db).astimezone(_SHANGHAI).date():
        raise ConflictError("题单只可用于上海当日复习")


def _enabled(db: Session) -> None:
    if not db.info.get("review_worksheets_enabled", False):
        raise ConflictError("今日复习题单暂未开启")


def _family_active(db: Session, family_id: str, *, lock: bool) -> None:
    query = select(Family).where(Family.id == family_id)
    if lock:
        query = query.with_for_update()
    family = db.scalar(query.execution_options(populate_existing=True))
    if family is not None and family.status != "active":
        raise ConflictError("家庭资料暂不能用于题单")


def _active_child(db: Session, family_id: str, child_id: str, *, lock: bool) -> Child:
    if lock:
        child = db.scalar(
            select(Child)
            .where(Child.family_id == family_id, Child.id == child_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if child is None:
            return ChildrenService.require_active_child(db, family_id, child_id)
        if child.deleting or not child.active:
            raise ConflictError("此档案暂不能生成题单")
        return child
    child = ChildrenService.get_child(db, family_id, child_id)
    db.refresh(child)
    if child.deleting or not child.active:
        raise ConflictError("此档案暂不能查看题单")
    return child


def _worksheet(
    db: Session, family_id: str, child_id: str, day: date, *, lock: bool = False
) -> ReviewWorksheet | None:
    query = select(ReviewWorksheet).where(
        ReviewWorksheet.family_id == family_id,
        ReviewWorksheet.child_id == child_id,
        ReviewWorksheet.plan_date == day,
    )
    if lock:
        query = query.with_for_update()
    query = query.execution_options(populate_existing=True)
    return db.scalar(query)


def _rows(
    db: Session, family_id: str, child_id: str, worksheet_id: str
) -> list[ReviewWorksheetQuestion]:
    return list(
        db.scalars(
            select(ReviewWorksheetQuestion)
            .where(
                ReviewWorksheetQuestion.family_id == family_id,
                ReviewWorksheetQuestion.child_id == child_id,
                ReviewWorksheetQuestion.worksheet_id == worksheet_id,
            )
            .order_by(ReviewWorksheetQuestion.ordinal, ReviewWorksheetQuestion.id)
            .limit(7)
        )
    )


def _summary(
    db: Session,
    family_id: str,
    child_id: str,
    day: date,
    plan_id: str,
    worksheet: ReviewWorksheet | None,
    valid: list[WorksheetPlanItem],
    *,
    include_questions: bool,
) -> dict:
    eligible = {item.id: item for item in valid}
    rows = _rows(db, family_id, child_id, cast(str, worksheet.id)) if worksheet else []
    selected = [row for row in rows if row.plan_item_id in eligible]
    if len(rows) > 6:
        raise RuntimeError("worksheet question cap exceeded")
    current = valid if worksheet else [item for item in valid if item.state == "pending"]
    if not current:
        state = "empty"
    elif worksheet is None:
        state = "idle"
    elif not selected:
        state = "empty"
    else:
        state = cast(str, worksheet.state)
    if state == "succeeded" and any(
        not row.prompt or not row.answer or not row.explanation or not row.kind for row in selected
    ):
        raise RuntimeError("stored worksheet is incomplete")
    questions = []
    search_status = worksheet.search_status if worksheet else "not_requested"
    if search_status == "used" and not any(
        row.source_url and row.source_domain and row.source_title for row in selected
    ):
        search_status = "no_reference"
    if state == "succeeded" and include_questions:
        for row in selected:
            item = eligible[cast(str, row.plan_item_id)]
            source = None
            if row.source_url and row.source_domain and row.source_title:
                source = {
                    "title": row.source_title,
                    "domain": row.source_domain,
                    "url": row.source_url,
                }
            questions.append(
                {
                    "id": row.id,
                    # Display labels are owned by the plan, and can contain legacy controls
                    # whose JSON escapes take more than four bytes per code point.
                    "subject_name": item.subject_name.translate(_LABEL_CONTROLS)[:40],
                    "knowledge_name": item.knowledge_name.translate(_LABEL_CONTROLS)[:120],
                    "kind": row.kind,
                    "prompt": row.prompt,
                    "answer": row.answer,
                    "explanation": row.explanation,
                    "source": source,
                }
            )
    return {
        "day": day.isoformat(),
        "plan_id": plan_id,
        "state": state,
        "question_count": len(selected),
        "eligible_count": len(current),
        "available_retry": bool(
            worksheet
            and state == "failed"
            and worksheet.explicit_retries == 0
            and worksheet.safe_error_code not in {"unsafe_output", "terminal_failure"}
        ),
        "failed_attempt": worksheet.failed_attempt if worksheet and state == "failed" else None,
        "search_status": search_status,
        "questions": questions,
    }


def today(
    db: Session,
    family_id: str,
    child_id: str,
    day: date,
    plan_id: str,
    *,
    include_questions: bool = False,
) -> dict:
    _enabled(db)
    if db.info.get("review_materials_enabled"):
        begin_sqlite_write(db)
        _today(db, day)
        _family_active(db, family_id, lock=True)
        _active_child(db, family_id, child_id, lock=True)
        result = snapshot(
            db, family_id, child_id, day, plan_id, include_questions=include_questions
        )
        db.commit()
        return result
    _today(db, day)
    _family_active(db, family_id, lock=False)
    _active_child(db, family_id, child_id, lock=False)
    valid = selected_worksheet_items(db, family_id, child_id, plan_id, day)
    worksheet = _worksheet(db, family_id, child_id, day)
    if worksheet and worksheet.plan_id != plan_id:
        raise ConflictError("当日计划已变化")
    return _summary(
        db,
        family_id,
        child_id,
        day,
        plan_id,
        worksheet,
        valid,
        include_questions=include_questions,
    )


def ensure_today(db: Session, family_id: str, child_id: str, day: date, plan_id: str) -> dict:
    _enabled(db)
    if db.info.get("review_materials_enabled"):
        return today(db, family_id, child_id, day, plan_id)
    begin_sqlite_write(db)
    _today(db, day)
    _family_active(db, family_id, lock=True)
    _active_child(db, family_id, child_id, lock=True)
    valid = selected_worksheet_items(db, family_id, child_id, plan_id, day, current=True)
    worksheet = _worksheet(db, family_id, child_id, day, lock=True)
    if worksheet is None:
        chosen = first_six_across_subjects(valid)
        if chosen:
            try:
                with db.begin_nested():
                    worksheet = ReviewWorksheet(
                        family_id=family_id,
                        child_id=child_id,
                        plan_id=plan_id,
                        plan_date=day,
                        state="queued",
                        available_at=database_now(db),
                    )
                    db.add(worksheet)
                    db.flush()
                    for ordinal, item in enumerate(chosen):
                        db.add(
                            ReviewWorksheetQuestion(
                                family_id=family_id,
                                child_id=child_id,
                                worksheet_id=worksheet.id,
                                plan_item_id=item.id,
                                ordinal=ordinal,
                            )
                        )
                    db.flush()
            except IntegrityError:
                worksheet = _worksheet(db, family_id, child_id, day, lock=True)
                if worksheet is None:
                    raise
    if worksheet and worksheet.plan_id != plan_id:
        raise ConflictError("当日计划已变化")
    db.commit()
    return today(db, family_id, child_id, day, plan_id)


def retry_today(
    db: Session,
    family_id: str,
    child_id: str,
    day: date,
    plan_id: str,
    failed_attempt: int,
) -> dict:
    _enabled(db)
    if db.info.get("review_materials_enabled"):
        raise ConflictError("请在知识点下重试备题")
    begin_sqlite_write(db)
    _today(db, day)
    _family_active(db, family_id, lock=True)
    _active_child(db, family_id, child_id, lock=True)
    valid = selected_worksheet_items(db, family_id, child_id, plan_id, day, current=True)
    worksheet = _worksheet(db, family_id, child_id, day, lock=True)
    if worksheet is None or worksheet.plan_id != plan_id:
        raise ConflictError("没有可重试的题单")
    selected = _rows(db, family_id, child_id, cast(str, worksheet.id))
    if not any(row.plan_item_id in {item.id for item in valid} for row in selected):
        raise ConflictError("题单内容已失效")
    result = db.execute(
        update(ReviewWorksheet)
        .where(
            ReviewWorksheet.id == worksheet.id,
            ReviewWorksheet.family_id == family_id,
            ReviewWorksheet.child_id == child_id,
            ReviewWorksheet.state == "failed",
            ReviewWorksheet.failed_attempt == failed_attempt,
            ReviewWorksheet.explicit_retries == 0,
            ReviewWorksheet.safe_error_code.not_in(("unsafe_output", "terminal_failure")),
        )
        .values(
            state="queued",
            explicit_retries=1,
            failed_attempt=None,
            safe_error_code=None,
            available_at=database_now(db),
            updated_at=database_now(db),
        )
    )
    if getattr(result, "rowcount", 0) != 1:
        raise ConflictError("失败版本已变化或重试次数已用尽")
    db.commit()
    return today(db, family_id, child_id, day, plan_id)


def purge_data(db: Session, family_id: str, child_id: str | None) -> None:
    scope = [ReviewWorksheet.family_id == family_id]
    if child_id is not None:
        scope.append(ReviewWorksheet.child_id == child_id)
    ids = select(ReviewWorksheet.id).where(*scope)
    db.execute(
        delete(ReviewWorksheetQuestion).where(
            ReviewWorksheetQuestion.family_id == family_id,
            ReviewWorksheetQuestion.worksheet_id.in_(ids),
        )
    )
    db.execute(delete(ReviewWorksheet).where(*scope))
