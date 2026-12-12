"""MR02/MR05 on an isolated migrated real MySQL 5.7 instance."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi.testclient import TestClient
from push_kids.mistakes.models import MistakeLearningLink
from push_kids.persistence.models import LearningRecord, ReviewItem
from sqlalchemy import func, select

from tests.integration import test_mistake_review as review
from tests.integration.test_mistake_notebook import create
from tests.integration.test_mistake_review import learn
from tests.integration.test_mistake_review_scale import (
    test_filtered_review_scale_and_plans as scale,
)
from tests.integration.test_notification_resilience import mysql_notification_app  # noqa: F401


def setup(client):
    h = {"X-Family-ID": "mysql-review"}
    child = client.post(
        "/api/v1/children", headers=h, json={"name": "甲", "daily_budget_minutes": 15}
    ).json()
    return h, child


def test_mysql_concurrent_cross_entry_confirmations(mysql_notification_app):  # noqa: F811
    app = mysql_notification_app
    with TestClient(app) as client:
        h, child = setup(client)
        q = create(client, h, child["id"], question="8的分与合：8可以分成3和几？")
        barrier = Barrier(4)

        def confirm(index):
            barrier.wait(10)
            result = learn(client, h, q, f"entry-confirm-{index // 2}")
            assert result.status_code == 200, result.text
            return result.json()["learning_record_id"]

        with ThreadPoolExecutor(4) as pool:
            assert len(set(pool.map(confirm, range(4)))) == 1
        with app.state.database.session_factory() as db:
            for model in (LearningRecord, ReviewItem, MistakeLearningLink):
                assert db.scalar(select(func.count()).select_from(model)) == 1


def test_mysql_receipt_recovery(mysql_notification_app):  # noqa: F811
    app = mysql_notification_app
    with TestClient(app) as client:
        h, child = setup(client)
        review.test_manual_receipt_replays_exact_old_attempt_including_old_receipt(
            app, client, h, child
        )


def test_mysql_correction_preserves_independent_learning(mysql_notification_app):  # noqa: F811
    app = mysql_notification_app
    with TestClient(app) as client:
        h, child = setup(client)
        review.test_corrected_attempt_loses_only_its_review_link_and_replay_is_rejected(
            app, client, h, child
        )


def test_mysql_filtered_review_scale_and_plans(mysql_notification_app):  # noqa: F811
    app = mysql_notification_app
    with TestClient(app) as client:
        h, child = setup(client)
        scale(app, client, h, child)
