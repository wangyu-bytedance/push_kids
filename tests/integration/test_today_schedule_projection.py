"""TODAY-SCHEDULES-SPEC-01: characterize the APIs reused by the shared day panel."""

from datetime import UTC, date, datetime, time, timedelta

from fastapi.testclient import TestClient
from push_kids.notifications.planner import NotificationPlanner
from push_kids.persistence.models import NotificationDelivery
from push_kids.platform.time import SHANGHAI, local_date
from sqlalchemy import event, select

from tests.integration.test_notification_channel import _actor, _create_family, _grant, _join

DAY = date(2026, 1, 5)


def _post(client, headers, path, payload):
    response = client.post(f"/api/v1/{path}", headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _event(client, headers, child_id, **overrides):
    return _post(
        client,
        headers,
        "calendar-events",
        {
            "child_id": child_id,
            "name": "同名安排",
            "event_date": DAY.isoformat(),
            "start_time": "17:00",
            "end_time": "18:00",
            "repeat_weekly": True,
            **overrides,
        },
    )


def _sources(client, headers, child_id):
    subject = _post(
        client,
        headers,
        "subjects",
        {"child_id": child_id, "name": "同名安排", "kind": "activity"},
    )
    activity = _post(
        client,
        headers,
        "activity-schedules",
        {
            "child_id": child_id,
            "subject_id": subject["id"],
            "weekdays": [DAY.weekday()],
            "start_time": "17:00",
            "end_time": "18:00",
        },
    )
    travel = _post(
        client,
        headers,
        "travel-arrangements",
        {
            "child_id": child_id,
            "name": "同名安排",
            "weekdays": [DAY.weekday()],
            "start_time": "17:00",
            "end_time": "18:00",
        },
    )
    calendar = _event(client, headers, child_id)
    return {"calendar": calendar, "activity_schedule": activity, "travel_arrangement": travel}


def _day(client, headers, child_id, day=DAY):
    response = client.get(
        f"/api/v1/children/{child_id}/schedule", headers=headers, params={"day": day.isoformat()}
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["day"] == day.isoformat()
    assert all(item["day"] == day.isoformat() for item in payload["items"])
    return payload["items"]


def _identities(items):
    return {(item["source"], item["id"]) for item in items}


def test_same_names_keep_every_source_and_repeated_occurrence_identity(
    client, family_headers, child
):
    sources = _sources(client, family_headers, child["id"])
    another = _event(client, family_headers, child["id"])
    expected = {(source, row["id"]) for source, row in sources.items()} | {
        ("calendar", another["id"])
    }
    for target in (DAY, DAY + timedelta(days=7)):
        items = _day(client, family_headers, child["id"], target)
        assert len(items) == 4
        assert _identities(items) == expected
        assert {item["name"] for item in items} == {"同名安排"}
        assert all(item["has_conflict"] and len(item["conflicts"]) == 3 for item in items)
        assert {item["event_date"] for item in items if item["source"] == "calendar"} == {
            DAY.isoformat()
        }
        assert items == _day(client, family_headers, child["id"], target)


def test_selected_schedule_day_is_separate_from_dashboard_and_travel_is_not_a_todo(
    client, family_headers, child
):
    sources = _sources(client, family_headers, child["id"])
    task = _post(
        client,
        family_headers,
        f"children/{child['id']}/daily-tasks",
        {"name": "每日阅读", "target_minutes": 10},
    )
    _post(
        client,
        family_headers,
        "activity-records",
        {
            "child_id": child["id"],
            "subject_id": sources["activity_schedule"]["subject_id"],
            "occurred_at": datetime.combine(local_date(), time(12), tzinfo=SHANGHAI).isoformat(),
            "duration_minutes": 30,
        },
    )
    report_url = f"/api/v1/children/{child['id']}/report"
    report_before = client.get(report_url, headers=family_headers)
    assert report_before.status_code == 200, report_before.text
    assert report_before.json()["overview"]["activity_records"] == 1
    dashboard_url = f"/api/v1/children/{child['id']}/dashboard"
    before = client.get(dashboard_url, headers=family_headers, params={"day": DAY.isoformat()})
    assert before.status_code == 200, before.text
    baseline = before.json()
    assert _identities(baseline["schedule_items"]) == {
        (source, row["id"]) for source, row in sources.items() if source != "travel_arrangement"
    }
    assert baseline["todo_count"] == 0
    assert [item["id"] for item in baseline["daily_tasks"]["items"]] == [task["id"]]
    assert baseline["daily_tasks"]["remaining_count"] == 1
    assert _day(client, family_headers, child["id"], DAY + timedelta(days=1)) == []
    assert len(_day(client, family_headers, child["id"], DAY + timedelta(days=7))) == 3
    after = client.get(dashboard_url, headers=family_headers, params={"day": DAY.isoformat()})
    assert after.status_code == 200, after.text
    assert after.json() == baseline
    report_after = client.get(report_url, headers=family_headers)
    assert report_after.status_code == 200, report_after.text
    assert report_after.json() == report_before.json()


def test_series_edits_and_failed_validation_only_affect_the_selected_source(
    client, family_headers, child
):
    sources = _sources(client, family_headers, child["id"])
    event_id = sources["calendar"]["id"]
    url = f"/api/v1/calendar-events/{event_id}"
    baseline = _day(client, family_headers, child["id"])
    rejected = client.patch(url, headers=family_headers, json={"start_time": "19:00"})
    assert rejected.status_code == 422
    assert _day(client, family_headers, child["id"]) == baseline
    updated = client.patch(url, headers=family_headers, json={"name": "已修改系列"})
    assert updated.status_code == 200, updated.text
    for target in (DAY, DAY + timedelta(days=7)):
        items = _day(client, family_headers, child["id"], target)
        assert [(item["id"], item["name"]) for item in items if item["source"] == "calendar"] == [
            (event_id, "已修改系列")
        ]
        assert {item["name"] for item in items if item["source"] != "calendar"} == {"同名安排"}
    assert client.delete(url, headers=family_headers).status_code == 204
    expected = {(source, row["id"]) for source, row in sources.items() if source != "calendar"}
    for target in (DAY, DAY + timedelta(days=7)):
        assert _identities(_day(client, family_headers, child["id"], target)) == expected


def test_schedule_scope_viewer_and_archived_reads_preserve_all_sources(client):
    family = _create_family(client)
    child_id = family["children"][0]["id"]
    manager = _actor("parent-a")
    sources = _sources(client, manager, child_id)
    request_id = _join(client, "grandparent-b", "奶奶")
    approved = client.post(
        f"/api/v1/family-requests/{request_id}/approve",
        headers={**manager, "Idempotency-Key": "schedule-viewer-approval"},
        json={"role": "viewer"},
    )
    assert approved.status_code == 200, approved.text
    baseline = _day(client, manager, child_id)
    viewer = _actor("grandparent-b")
    assert _day(client, viewer, child_id) == baseline
    for source, path in (
        ("calendar", "calendar-events"),
        ("activity_schedule", "activity-schedules"),
        ("travel_arrangement", "travel-arrangements"),
    ):
        url = f"/api/v1/{path}/{sources[source]['id']}"
        assert client.delete(url, headers=viewer).status_code == 403
        assert client.patch(url, headers=viewer, json={"name": "禁止修改"}).status_code == 403
    assert _day(client, manager, child_id) == baseline
    outsider = {"X-Family-ID": "other-family"}
    assert (
        client.get(
            f"/api/v1/children/{child_id}/schedule",
            headers=outsider,
            params={"day": DAY.isoformat()},
        ).status_code
        == 404
    )
    sibling = _post(client, manager, "children", {"name": "另一个孩子", "daily_budget_minutes": 15})
    assert _day(client, manager, sibling["id"]) == []
    assert client.post(f"/api/v1/children/{child_id}/archive", headers=manager).status_code == 200
    assert _day(client, manager, child_id) == baseline
    rejected = client.post(
        "/api/v1/calendar-events",
        headers=manager,
        json={
            "child_id": child_id,
            "name": "归档后不可新建",
            "event_date": DAY.isoformat(),
            "start_time": "19:00",
            "end_time": "20:00",
        },
    )
    assert rejected.status_code == 409
    assert _day(client, manager, child_id) == baseline


def test_day_read_returns_full_cross_source_cap_with_constant_queries(
    client, app, family_headers, child
):
    sources = _sources(client, family_headers, child["id"])

    def measured_read():
        statements = []

        def capture(_conn, _cursor, statement, *_args):
            if statement.lstrip().upper().startswith("SELECT"):
                statements.append(statement)

        event.listen(app.state.database.engine, "before_cursor_execute", capture)
        try:
            items = _day(client, family_headers, child["id"])
        finally:
            event.remove(app.state.database.engine, "before_cursor_execute", capture)
        return items, len(statements)

    small, small_queries = measured_read()
    assert len(small) == 3
    extra_ids = {
        _event(client, family_headers, child["id"], name=f"有界日程 {index}")["id"]
        for index in range(17)
    }
    full, full_queries = measured_read()
    assert len(full) == 20
    assert _identities(full) == {(source, row["id"]) for source, row in sources.items()} | {
        ("calendar", identifier) for identifier in extra_ids
    }
    assert 0 < small_queries == full_queries <= 8
    assert full == sorted(
        full, key=lambda item: (item["start_time"], item["end_time"], item["source"], item["id"])
    )


def test_reopening_day_does_not_queue_or_duplicate_existing_schedule_notifications(
    notification_app,
):
    with TestClient(notification_app) as client:
        family = _create_family(client)
        child_id = family["children"][0]["id"]
        headers = _actor("parent-a")
        _sources(client, headers, child_id)
        _grant(client, "parent-a", ["schedule_reminder"])
        now = datetime.combine(DAY, time(15), tzinfo=SHANGHAI).astimezone(UTC)
        with notification_app.state.database.session_factory() as db:
            planned = NotificationPlanner.plan_schedule_reminders(db, now)
            assert planned.queued == 2
            before = list(
                db.scalars(select(NotificationDelivery).order_by(NotificationDelivery.id))
            )
            identities = [(row.id, row.dedupe_key, row.state, row.scheduled_at) for row in before]
        for target in (DAY, DAY + timedelta(days=1), DAY + timedelta(days=7), DAY):
            _day(client, headers, child_id, target)
        with notification_app.state.database.session_factory() as db:
            after = list(db.scalars(select(NotificationDelivery).order_by(NotificationDelivery.id)))
            assert [
                (row.id, row.dedupe_key, row.state, row.scheduled_at) for row in after
            ] == identities
            assert NotificationPlanner.plan_schedule_reminders(db, now).queued == 0
