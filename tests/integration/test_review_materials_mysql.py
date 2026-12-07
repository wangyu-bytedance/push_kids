"""Exercise the enabled bank on the disposable MySQL 5.7 fixture."""

import asyncio
import os
from datetime import timedelta
from threading import Barrier

import pytest
from push_kids.agent_processing.review_material_worker import ReviewMaterialWorker
from push_kids.knowledge.review_models import ReviewMaterial
from push_kids.platform.time import utcnow
from sqlalchemy import event, select

from tests.integration import test_review_materials as scenarios
from tests.integration import test_supersession_mysql as mysql

client = mysql.client
family_headers = mysql.family_headers

pytestmark = pytest.mark.skipif(
    not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL5.7 not configured"
)


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("PUSH_KIDS_REVIEW_MATERIALS_ENABLED", "true")
    yield from mysql.app.__wrapped__(tmp_path, monkeypatch)


@pytest.mark.parametrize(
    "scenario",
    [
        scenarios.test_analysis_exposes_bound_review_material,
        scenarios.test_today_draws_confirmed_bank_and_fills_only_unoccupied_slots,
        scenarios.test_review_selection_seeks_by_topic_and_rotates_with_growing_bank,
    ],
)
def test_review_materials_mysql(scenario, client, app, family_headers, child):
    scenario(client, app, family_headers, child)


def test_mysql_initial_claim_has_one_winner(client, app, family_headers, child):
    scenarios._manually_confirm(
        client, family_headers, child, "数学", "两数相加", "把两个数合起来求总数"
    )
    database = app.state.database
    first = app.state.review_material_worker
    second = ReviewMaterialWorker(database, app.state.settings)
    selected = Barrier(2, timeout=5)

    def wait_after_candidate_selection(conn, cursor, statement, parameters, context, executemany):
        if "ORDER BY knowledge_review_materials.available_at" in statement:
            selected.wait()

    async def claim_both():
        return await asyncio.gather(
            asyncio.to_thread(first._claim), asyncio.to_thread(second._claim)
        )

    event.listen(database.engine, "after_cursor_execute", wait_after_candidate_selection)
    try:
        claims = asyncio.run(claim_both())
    finally:
        event.remove(database.engine, "after_cursor_execute", wait_after_candidate_selection)
    (winner,) = [work for _, work in claims if work is not None]
    with database.session_factory() as db:
        material = db.scalars(select(ReviewMaterial)).one()
        assert material.status == "running"
        assert material.attempts == 1
        assert material.lease_token == winner.token


def test_only_current_mysql_lease_writes_after_another_instance_recovers(
    client, app, family_headers, child, monkeypatch
):
    scenarios._manually_confirm(
        client, family_headers, child, "数学", "两数相加", "把两个数合起来求总数"
    )
    database = app.state.database
    prior = app.state.review_material_worker
    replacement = ReviewMaterialWorker(database, app.state.settings)
    entered = asyncio.Event()
    release = asyncio.Event()
    original = prior.provider.exam_points

    async def stalled(subject, topic, rules):
        points = await original(subject, topic, rules)
        entered.set()
        await release.wait()
        return tuple(point.model_copy(update={"label": "已过期的模型结果"}) for point in points)

    async def race():
        old_step = asyncio.create_task(prior.process_one())
        try:
            await asyncio.wait_for(entered.wait(), 3)
            assert not await replacement.process_one()
            with database.session_factory() as db:
                material = db.scalars(select(ReviewMaterial)).one()
                assert material.attempts == 1
                material.lease_until = utcnow() - timedelta(seconds=1)
                db.commit()
            assert await replacement.process_one()
        finally:
            release.set()
            await old_step

    monkeypatch.setattr(prior.provider, "exam_points", stalled)
    asyncio.run(race())
    with database.session_factory() as db:
        material = db.scalars(select(ReviewMaterial)).one()
        assert material.status == "queued"
        assert material.points_prepared
        assert material.revision == 2
        assert "已过期的模型结果" not in material.exam_points_json
