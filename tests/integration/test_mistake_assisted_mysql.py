"""Assisted replays and conflicting parent commands against a migrated isolated server."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi.testclient import TestClient
from test_mistake_assisted import begin, decide

from tests.integration.test_notification_resilience import (
    mysql_notification_app,  # noqa: F401, F811
)


def test_mysql_one_parent_decision_per_revision(mysql_notification_app):  # noqa: F811
    app = mysql_notification_app
    with TestClient(app) as client:
        h = {"X-Family-ID": "isolated-assist"}
        child = client.post(
            "/api/v1/children", headers=h, json={"name": "甲", "daily_budget_minutes": 15}
        ).json()
        cid = child["id"]
        url, result = begin(app, client, h, cid, "uncertain", "wrong", "correct")
        assert result["pending_count"] == 1
        barrier = Barrier(2)

        def run(choice):
            barrier.wait(10)
            return decide(client, h, url, result, 0, choice, "parent-" + choice)

        choices = ["wrong", "correct"]
        with ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(run, choices))
        statuses = [r.status_code for r in replies]
        assert sorted(statuses) == [200, 409]
        winner = choices[statuses.index(200)]
        current = client.get(url, headers=h).json()
        assert current["revision"] == result["revision"] + 1
        assert current["saved_count"] == (2 if winner == "wrong" else 1)
        assert decide(client, h, url, result, 0, winner, "parent-" + winner).json() == current
        with ThreadPoolExecutor(2) as pool:
            replies = list(
                pool.map(lambda _: run_correction(client, h, url, current, barrier), range(2))
            )
        assert [r.status_code for r in replies] == [200, 200]
        assert replies[0].json() == replies[1].json()
        assert replies[0].json()["saved_count"] == current["saved_count"] - 1
        assert (
            client.get("/api/v1/mistakes/" + result["saved_ids"][0], headers=h).status_code == 404
        )


def run_correction(client, h, url, result, barrier):
    barrier.wait(10)
    return decide(client, h, url, result, 1, "correct", "correction-replay")
