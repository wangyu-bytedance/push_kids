"""Run the same application on an isolated, migrated MySQL 5.7."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi.testclient import TestClient

from tests.integration import test_mistake_notebook as notebook
from tests.integration.test_notification_resilience import (
    mysql_notification_app,  # noqa: F401, F811
)


def test_mysql_racing_commands_and_page_plan(mysql_notification_app):  # noqa: F811
    app = mysql_notification_app
    with TestClient(app) as client:
        h = {"X-Family-ID": "mysql-mistakes"}
        child = client.post(
            "/api/v1/children", headers=h, json={"name": "甲", "daily_budget_minutes": 15}
        ).json()
        cid = child["id"]
        body = notebook.body_for(client, h, cid)
        url = f"/api/v1/children/{cid}/mistakes"
        barrier = Barrier(4)

        def submit(i):
            barrier.wait(10)
            r = client.post(url, headers=notebook.command(h, f"new-event-{i}"), json=body)
            assert r.status_code == 201, r.text
            return r.json()["id"]

        with ThreadPoolExecutor(4) as pool:
            ids = set(pool.map(submit, range(4)))
        assert len(ids) == 1
        assert client.get(url, headers=h).json()["total"] == 1
        assert (
            client.delete(
                "/api/v1/mistakes/" + ids.pop() + "?confirmed=true", headers=h
            ).status_code
            == 204
        )
        notebook.test_bounded_50k_notebook_scale_and_index(app, client, h, child)
        notebook.test_child_and_family_erasure_covers_real_media(app, client)


def test_mysql_photo_learning_and_erasure(mysql_notification_app):  # noqa: F811
    app = mysql_notification_app
    with TestClient(app) as client:
        h = {"X-Family-ID": "mysql-mistake-learning"}
        child = client.post(
            "/api/v1/children", headers=h, json={"name": "甲", "daily_budget_minutes": 15}
        ).json()
        notebook.test_photo_learning_keeps_only_independent_confirmed_evidence(
            app, client, h, child
        )
