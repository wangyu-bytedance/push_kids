"""Opt-in public terms only. Never print model output or upstream payloads."""

import os
from time import monotonic

import pytest
from push_kids.agent_processing.curriculum_catalog import PublicQuery
from push_kids.agent_processing.curriculum_kebiao import KebiaoSearch
from push_kids.agent_processing.providers import build_provider
from push_kids.agent_processing.telemetry import AnalysisTrace
from push_kids.platform.config import Settings

from tests.integration.test_curriculum_learning import confirm, history, row_counts, submit

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.getenv("PUSH_KIDS_RUN_MCP_LIVE") != "1", reason="live MCP opt-in"),
]


@pytest.mark.asyncio
async def test_real_kebiao_public_topics():
    queries = [
        PublicQuery("math-fraction", "五年级"),
        PublicQuery("pinyin-tone", "一年级"),
        PublicQuery("english-alphabet", "三年级"),
        PublicQuery("english-present-simple", "五年级"),
    ]
    results = await KebiaoSearch().search_batch(queries, monotonic() + 10, AnalysisTrace.disabled())
    counts = [len(r.sources) for r in results]
    statuses = [r.status for r in results]
    print("kebiao filtered counts", counts, statuses)
    assert len(counts) == 4 and counts[0] and counts[1]
    assert set(statuses) <= {"ok", "no_match"}
    for row in results:
        assert len(row.sources) <= 2
        for source in row.sources:
            assert source.url.startswith("https://www.kebiao.org/standards/")
            assert "CC BY-NC 4.0" in source.title
            assert not source.url.endswith(("#MA-S3-SP-01.2", "#EN-S2-LK-03.2"))


def test_synthetic_lesson_through_ark_and_kebiao(app, client, family_headers):
    settings = Settings(
        PUSH_KIDS_AI_PROVIDER="ark",
        PUSH_KIDS_CURRICULUM_ENABLED=True,
        PUSH_KIDS_CURRICULUM_SEARCH_API_KEY=None,
        PUSH_KIDS_MCP_CONFIG=(
            '{"mcpServers":{"kebiao":{"type":"streamableHttp","url":"https://www.kebiao.org/mcp"}}}'
        ),
        ARK_BASE_URL="https://ark.cn-beijing.volces.com/api/v3",
    )
    if not settings.ark_api_key:
        pytest.skip("Ark credential unavailable")
    app.state.worker.provider = build_provider(settings)
    child = client.post(
        "/api/v1/children",
        headers=family_headers,
        json={"name": "合成样例", "grade": "小学五年级", "daily_budget_minutes": 15},
    )
    assert child.status_code == 201
    sid = submit(
        client,
        family_headers,
        child.json()["id"],
        "五年级数学学习了分数的大小比较，画图表示分数并比较了三分之一与三分之二的大小。",
    )
    assert app.state.worker.process_one()
    response = client.get(f"/api/v1/submissions/{sid}", headers=family_headers)
    assert response.status_code == 200
    draft = response.json()
    state = draft["state"]
    assert state == "pending_confirmation"
    assert row_counts(app) == (0, 0, 0)
    notes = draft.get("curriculum_notes") or []
    levels = [note["status"] for note in notes]
    assert "general_reference" in levels
    assert set(levels) <= {"general_reference", "unverified"}
    urls = [src["url"] for note in notes for src in note["sources"]]
    assert urls and all(url.startswith("https://www.kebiao.org/standards/MA-S3-") for url in urls)
    assert confirm(client, family_headers, draft).status_code == 200
    saved = history(client, family_headers, draft).json()["curriculum_notes"]
    assert [src["url"] for note in saved for src in note["sources"]] == urls
    assert row_counts(app)[0] == 1
