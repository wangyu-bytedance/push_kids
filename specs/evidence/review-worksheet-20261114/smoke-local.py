"""Exercise actual dashboard → queued job → Ark → detail with only synthetic data."""

import argparse
import json
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from fastapi.testclient import TestClient
from push_kids.bootstrap.app import create_app
from push_kids.persistence.models import (
    KnowledgeItem,
    LearningRecord,
    ReviewFeedback,
    ReviewItem,
    Subject,
)
from push_kids.platform.config import Settings
from push_kids.platform.time import local_date
from push_kids.review_worksheets.models import ReviewWorksheet
from sqlalchemy import func, select


def run(search_enabled: bool) -> dict:
    with TemporaryDirectory(prefix="worksheet-smoke-") as tmp:
        settings = Settings(
            PUSH_KIDS_ENV="development",
            PUSH_KIDS_DATABASE_URL=f"sqlite:///{Path(tmp) / 'worksheet.db'}",
            PUSH_KIDS_MEDIA_ROOT=Path(tmp) / "uploads",
            PUSH_KIDS_MEDIA_BACKEND="local",
            PUSH_KIDS_AI_PROVIDER="ark",
            PUSH_KIDS_RUN_WORKER=True,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
            PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED=True,
            PUSH_KIDS_REVIEW_WORKSHEET_SEARCH_ENABLED=search_enabled,
        )
        if not settings.ark_api_key or not settings.ark_api_key.get_secret_value().strip():
            raise SystemExit("No local Ark credential available")
        app = create_app(settings)
        family_id = "worksheet-smoke-family"
        today = local_date()
        headers = {"X-Family-ID": family_id}
        with TestClient(app) as client:
            profile = client.post(
                "/api/v1/children",
                headers=headers,
                json={"name": "合成昵称", "grade": "小学三年级", "subject_names": ["数学"]},
            )
            assert profile.status_code == 201, profile.status_code
            child_id = profile.json()["id"]
            with app.state.database.session_factory() as db:
                subject_id = db.scalar(
                    select(Subject.id).where(
                        Subject.family_id == family_id,
                        Subject.child_id == child_id,
                        Subject.name == "数学",
                    )
                )
                assert subject_id, "synthetic math subject was not seeded"
                topic = KnowledgeItem(
                    family_id=family_id,
                    child_id=child_id,
                    subject_id=subject_id,
                    name="同分母分数大小比较",
                    normalized_name="同分母分数大小比较",
                    review_method="独立比较两个同分母分数",
                    estimated_minutes=2,
                )
                db.add(topic)
                db.flush()
                review = ReviewItem(
                    family_id=family_id,
                    child_id=child_id,
                    knowledge_item_id=topic.id,
                    due_date=today - timedelta(days=1),
                )
                db.add(review)
                db.flush()
                review_id = review.id
                db.commit()

            base = f"/api/v1/children/{child_id}"
            started = monotonic()
            dashboard = client.get(f"{base}/dashboard", headers=headers)
            assert dashboard.status_code == 200, dashboard.status_code
            view = dashboard.json()
            dashboard_ms = round((monotonic() - started) * 1000)
            assert view["review_worksheet_enabled"] is True
            plan = view["review_selection"]
            assert plan["selected_count"] == 1, plan["selected_count"]
            scope = {"day": today.isoformat(), "plan_id": plan["plan_id"]}
            worksheet = f"{base}/review-worksheets/today"
            started = monotonic()
            queued = client.post(worksheet, json=scope, headers=headers)
            reservation_ms = round((monotonic() - started) * 1000)
            assert queued.status_code == 200, queued.status_code
            assert queued.json()["state"] in {"queued", "running"}
            states = [queued.json()["state"]]
            for _ in range(100):
                sleep(1)
                detail = client.get(
                    worksheet, params={**scope, "include_questions": "true"}, headers=headers
                )
                assert detail.status_code == 200, detail.status_code
                result = detail.json()
                if states[-1] != result["state"]:
                    states.append(result["state"])
                if result["state"] not in {"queued", "running"}:
                    break
            if states[-1] != "succeeded":
                with app.state.database.session_factory() as db:
                    row = db.scalar(
                        select(ReviewWorksheet).where(ReviewWorksheet.family_id == family_id)
                    )
                    assert row is not None
                    raise AssertionError(
                        f"states={states} error={row.safe_error_code} attempts={row.attempts} "
                        f"can_retry={result['available_retry']}"
                    )
            assert result["question_count"] == len(result["questions"]) == 1
            assert result["questions"][0]["knowledge_name"] == "同分母分数大小比较"
            if not search_enabled:
                assert result["search_status"] == "not_requested"
                assert result["questions"][0]["source"] is None
            with app.state.database.session_factory() as db:
                assert db.get(ReviewItem, review_id).review_count == 0
                assert db.scalar(select(func.count()).select_from(LearningRecord)) == 0
                assert db.scalar(select(func.count()).select_from(ReviewFeedback)) == 0
            question = result["questions"][0]
            return {
                "search_configured": search_enabled,
                "search_status": result["search_status"],
                "source_domain": question["source"]["domain"] if question["source"] else None,
                "dashboard_ms": dashboard_ms,
                "reservation_ms": reservation_ms,
                "elapsed_generation_ms": round((monotonic() - started) * 1000),
                "states": states,
                "reply_bytes": len(detail.content),
                "review_unchanged": True,
                "prompt": question["prompt"],
                "answer": question["answer"],
                "explanation": question["explanation"],
            }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-search", action="store_true")
    print(json.dumps(run(not parser.parse_args().no_search), ensure_ascii=False, indent=2))
