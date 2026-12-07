"""Exercise the worksheet against actual plan materialization and parent feedback."""

import asyncio
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from push_kids.bootstrap.app import create_app
from push_kids.persistence.models import KnowledgeItem, LearningRecord, ReviewFeedback, ReviewItem
from push_kids.planning import scheduling
from push_kids.platform.config import Settings
from push_kids.platform.time import local_date
from sqlalchemy import func, select


@pytest.mark.parametrize("mode", ["due", "early", "parent_scheduled"])
def test_today_executes_only_plan_selected_learning_and_keeps_existing_feedback(
    tmp_path, monkeypatch, mode
):
    app = create_app(
        Settings(
            PUSH_KIDS_ENV="test",
            PUSH_KIDS_DATABASE_URL=f"sqlite:///{tmp_path / 'actual-plan.db'}",
            PUSH_KIDS_MEDIA_ROOT=tmp_path / "media",
            PUSH_KIDS_RUN_WORKER=False,
            PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
            PUSH_KIDS_AI_PROVIDER="test",
            PUSH_KIDS_EMPTY_DAY_EARLY_REVIEW_ENABLED=mode == "early",
            PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED=True,
        )
    )
    today = local_date()
    family = "worksheet-actual-plan"
    headers = {"X-Family-ID": family, "X-Client-Capabilities": "empty-day-v1"}
    with TestClient(app) as client:
        profile = client.post(
            "/api/v1/children",
            headers=headers,
            json={"name": "合成孩子", "subject_names": ["数学"], "daily_budget_minutes": 15},
        )
        assert profile.status_code == 201
        child = profile.json()["id"]
        base = f"/api/v1/children/{child}"
        subject_response = client.get(f"{base}/subjects", headers=headers)
        assert subject_response.status_code == 200
        math = next(item["id"] for item in subject_response.json() if item["name"] == "数学")
        activity = client.post(
            "/api/v1/subjects",
            headers=headers,
            json={"child_id": child, "name": "合成活动", "kind": "activity"},
        )
        assert activity.status_code == 201

        active_points = ["同分母分数大小比较", "两位数加法", "认识长方形"]
        selected_points = set(active_points if mode != "parent_scheduled" else active_points[:1])
        rows = {}
        with app.state.database.session_factory() as db:
            subjects = [(point, math) for point in sorted(selected_points)] + [
                ("未选入今天的知识", math),
                ("应排除的活动", activity.json()["id"]),
            ]
            for title, subject in subjects:
                item = KnowledgeItem(
                    family_id=family,
                    child_id=child,
                    subject_id=subject,
                    name=title,
                    normalized_name=title,
                    estimated_minutes=3,
                )
                db.add(item)
                db.flush()
                early = mode == "early" and title in selected_points
                due = (
                    today
                    if (mode == "due" and title in selected_points) or subject != math
                    else today + timedelta(days=1 if early else 8)
                )
                row = ReviewItem(
                    family_id=family,
                    child_id=child,
                    knowledge_item_id=item.id,
                    due_date=due,
                    queue_eligible_on=due,
                    last_reviewed_on=today - timedelta(days=8) if early else None,
                    review_count=2 if early else 0,
                    step=2 if early else 0,
                    interval_days=9 if early else 0,
                )
                db.add(row)
                db.flush()
                rows[title] = row.id
            db.commit()
        if mode == "parent_scheduled":
            yesterday = today - timedelta(days=1)
            with monkeypatch.context() as clock:
                clock.setattr(scheduling, "local_date", lambda: yesterday)
                review_id = rows[active_points[0]]
                arranged = client.post(
                    f"{base}/reviews/{review_id}/schedule",
                    headers={**headers, "Idempotency-Key": "worksheet-synthetic-schedule"},
                    json={
                        "action": "tomorrow",
                        "base_day": yesterday.isoformat(),
                        "expected_version": 0,
                    },
                )
                assert arranged.status_code == 200
        dashboard = client.get(f"{base}/dashboard", headers=headers)
        assert dashboard.status_code == 200
        plan = dashboard.json()["review_selection"]
        assert plan["selected_count"] == len(selected_points)
        assert plan["early_count"] == (len(selected_points) if mode == "early" else 0)

        def learning_state():
            with app.state.database.session_factory() as db:
                reviews = {
                    (r.id, r.due_date, r.review_count, r.state_version)
                    for r in db.scalars(select(ReviewItem).where(ReviewItem.family_id == family))
                }
                return (
                    reviews,
                    db.scalar(select(func.count()).select_from(LearningRecord)),
                    db.scalar(select(func.count()).select_from(ReviewFeedback)),
                )

        before = learning_state()
        endpoint = f"{base}/review-worksheets/today"
        scope = {"day": today.isoformat(), "plan_id": plan["plan_id"]}
        assert client.post(endpoint, headers=headers, json=scope).json()["state"] == "queued"
        assert asyncio.run(app.state.worksheet_worker.process_one())

        def details():
            result = client.get(
                endpoint, headers=headers, params={**scope, "include_questions": True}
            )
            assert result.status_code == 200
            return result.json()["questions"]

        questions = details()
        assert {q["knowledge_name"] for q in questions} == selected_points
        assert learning_state() == before

        if mode == "due":
            for name, action in zip(
                active_points, ["complete", "partial", "reinforce"], strict=True
            ):
                review_id = rows[name]
                feedback = client.post(
                    f"/api/v1/reviews/{review_id}/feedback",
                    headers=headers,
                    json={"action": action},
                )
                assert feedback.status_code == 200
            assert details() == questions
            assert learning_state()[1:] == (0, 3)
