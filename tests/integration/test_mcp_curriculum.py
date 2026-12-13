"""Exercise the staged factory and real analysis worker at the HTTP boundary."""

import io
import json
import logging
import os
import socket
from datetime import timedelta

import httpx
import pytest
from PIL import Image
from push_kids.agent_processing.providers import build_provider
from push_kids.persistence.models import AgentJob, LearningSubmission
from push_kids.platform.config import Settings
from push_kids.platform.time import utcnow
from pydantic import ValidationError
from sqlalchemy import select

from tests.integration.test_curriculum_learning import (
    confirm,
    get_draft,
    history,
    row_counts,
    submit,
)
from tests.integration.test_supersession_mysql import app as mysql_app
from tests.staged_analysis_fakes import StageFake

CONFIG = '{"mcpServers":{"kebiao":{"type":"streamableHttp","url":"https://www.kebiao.org/mcp"}}}'
EXCERPT = "可以用直观图形表示分数，比较两个分数的大小。"
URL = "https://www.kebiao.org/standards/MA-S3-NA-01#MA-S3-NA-01.3"


class FractionStages(StageFake):
    async def generate_stage(self, stage, instructions, payload, schema, images, deadline, trace):
        if schema.__name__ == "QuestionPage":
            return schema(
                status="content",
                needs_context=False,
                incomplete=False,
                excerpt="五年级数学",
                items=[
                    dict(
                        subject="数学",
                        locator="1",
                        stem="五年级数学练习用图形表示分数和比较分数大小",
                        target="分数的大小比较",
                        focus="比较分数大小",
                        form="看图比较",
                        confidence="high",
                    )
                ],
            )
        if schema.__name__ == "KnowledgePlan":
            assert payload["standards"] == {"c1": [EXCERPT]}
            return schema(
                summary="练习比较分数大小",
                omitted=[],
                items=[
                    dict(
                        groups=["c1"],
                        name="分数的大小比较",
                        category="计算",
                        display_kind="concept",
                        review_method="变式练习",
                        estimated_minutes=2,
                    )
                ],
                references=[dict(group="c1", choice=1)],
            )
        if stage == "curriculum_select":
            assert self.review_calls == 1
            return schema(selections=[{"target": 0, "concept": "math-fraction"}])
        if stage == "curriculum_summarize":
            assert payload["targets"][0]["sources"][0]["text"] == EXCERPT
            return schema(
                alignments=[
                    {
                        "target": 0,
                        "summary": "用图形表示分数，比较分数大小。",
                        "prompt": "",
                        "extension": "",
                        "canonical_name": "不应改名",
                        "citations": [
                            {"source": 1, "excerpt": EXCERPT, "support": "summary", "unit": None}
                        ],
                    }
                ]
            )
        result = await super().generate_stage(
            stage, instructions, payload, schema, images, deadline, trace
        )
        if stage in {"extract", "group", "merge"}:
            result.items[0].name = "分数的大小比较"
            if stage == "merge":
                result.summary = "练习比较分数大小"
            else:
                result.items[0].evidence = "五年级数学练习用图形表示分数和比较分数大小"
        return result


def tool_reply(method):
    if method == "initialize":
        return {
            "protocolVersion": "2025-11-25",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "kebiao", "version": "1.2.0"},
        }
    if method == "tools/list":
        return {
            "tools": [
                {
                    "name": "search_standards",
                    "inputSchema": {
                        "type": "object",
                        "required": ["query"],
                        "additionalProperties": False,
                        "properties": {
                            "query": {"type": "string"},
                            "stage": {"type": "string"},
                            "subject": {"type": "string"},
                            "limit": {"type": "integer", "minimum": 1, "maximum": 10},
                        },
                    },
                }
            ]
        }
    assert method == "tools/call"
    return {
        "isError": False,
        "content": [],
        "structuredContent": {
            "query": "分数",
            "results": [
                {
                    "subject": "数学",
                    "stage": "第三学段（5–6 年级）",
                    "code": "MA-S3-NA-01",
                    "matched_point": {
                        "code": "MA-S3-NA-01.3",
                        "url": URL,
                        "page": "课标第 27、28 页",
                        "text": EXCERPT,
                    },
                }
            ],
        },
    }


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "null",
        "{}",
        "[]",
        None,
        CONFIG.replace('"url":', '"url":"secret-source","url":'),
        CONFIG.replace("www.kebiao.org", "www.kebiao.org.evil.example"),
        CONFIG.replace("https:", "http:"),
        CONFIG.replace("/mcp", "/mcp?key=secret-source"),
        CONFIG.replace("streamableHttp", "stdio"),
        CONFIG.replace('"type"', '"headers":{"key":"secret-source"},"type"'),
        CONFIG.replace('"kebiao":', '"untrusted":{},"kebiao":'),
    ],
)
def test_bad_settings_do_not_leak_or_enable_mcp(bad):
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, PUSH_KIDS_CURRICULUM_ENABLED=False, PUSH_KIDS_MCP_CONFIG=bad)
    assert "PUSH_KIDS_MCP_CONFIG" in str(error.value)
    assert "secret-source" not in str(error.value)


def test_source_selection_with_disabled_and_web_fallback(monkeypatch):
    monkeypatch.delenv("PUSH_KIDS_MCP_CONFIG", raising=False)
    defaults = dict(
        _env_file=None,
        PUSH_KIDS_AI_PROVIDER="ark",
        ARK_API_KEY="synthetic",
        PUSH_KIDS_CURRICULUM_SEARCH_API_KEY=None,
    )
    assert build_provider(Settings(**defaults)).curriculum_research is None
    assert (
        build_provider(Settings(**defaults, PUSH_KIDS_CURRICULUM_ENABLED=True)).curriculum_research
        is None
    )
    monkeypatch.setenv("PUSH_KIDS_MCP_CONFIG", CONFIG)
    assert (
        build_provider(Settings(**defaults, PUSH_KIDS_CURRICULUM_ENABLED=False)).curriculum_research
        is None
    )
    defaults.update(PUSH_KIDS_CURRICULUM_ENABLED=True, PUSH_KIDS_CURRICULUM_SEARCH_API_KEY="web")
    configured = build_provider(Settings(**defaults))
    assert type(configured.curriculum_research._search).__name__ == "KebiaoSearch"
    monkeypatch.delenv("PUSH_KIDS_MCP_CONFIG")
    assert (
        type(build_provider(Settings(**defaults)).curriculum_research._search).__name__
        == "CurriculumSearch"
    )


@pytest.fixture
def staged_http(app, monkeypatch, caplog):
    requests = []
    caplog.set_level(logging.INFO, logger="push_kids.analysis")

    async def serve(self, request):
        assert request.url.host == "1.1.1.1" and request.url.path == "/mcp"
        assert request.headers["Host"] == request.extensions["sni_hostname"] == "www.kebiao.org"
        assert not {"cookie", "authorization", "x-family-id"}.intersection(request.headers)
        msg = json.loads(await request.aread())
        requests.append(msg)
        if msg["method"] == "notifications/initialized":
            return httpx.Response(202)
        if msg["method"] == "tools/call" and effect:
            return effect[0]()
        return httpx.Response(
            200, json={"id": msg["id"], "jsonrpc": "2.0", "result": tool_reply(msg["method"])}
        )

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", serve)
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *a, **kw: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.1.1.1", 443))],
    )
    settings = Settings(
        _env_file=None,
        PUSH_KIDS_AI_PROVIDER="ark",
        ARK_API_KEY="synthetic",
        PUSH_KIDS_CURRICULUM_ENABLED=True,
        PUSH_KIDS_MCP_CONFIG=CONFIG,
        PUSH_KIDS_CURRICULUM_SEARCH_API_KEY=None,
        PUSH_KIDS_SYSTEM_ONE_ENABLED=False,
    )
    provider = build_provider(settings)
    provider.generate_stage = FractionStages().generate_stage
    app.state.worker.provider = provider
    effect = []
    return requests, effect


@pytest.mark.parametrize("photo", [False, True])
def test_staged_job_with_kebiao_only(
    client, app, child, family_headers, staged_http, caplog, photo
):
    requests, _ = staged_http
    if photo:
        file = io.BytesIO()
        Image.new("RGB", (64, 64), "white").save(file, format="PNG")
        response = client.post(
            "/api/v1/submissions/upload",
            headers=family_headers,
            data={"child_id": child["id"], "occurred_at": utcnow().isoformat()},
            files={"files": ("synthetic-A-987.png", file.getvalue(), "image/png")},
        )
        assert response.status_code == 202
        sid = response.json()["id"]
    else:
        sid = submit(client, family_headers, child["id"], "合成学校A-987，五年级分数的大小比较")
    assert app.state.worker.process_one()
    draft = get_draft(client, family_headers, sid)
    assert [r["method"] for r in requests] == [
        "initialize",
        "notifications/initialized",
        "tools/list",
        "tools/call",
    ]
    assert requests[-1]["params"] == {
        "name": "search_standards",
        "arguments": {
            "query": "分数",
            "subject": "数学",
            "stage": "五年级",
            "limit": 2,
        },
    }
    assert "A-987" not in json.dumps(requests) + caplog.text
    assert EXCERPT not in caplog.text and "analysis_mcp_request" in caplog.text
    assert row_counts(app) == (0, 0, 0)
    assert draft["proposal"]["knowledge_points"][0]["name"] == "分数的大小比较"
    (note,) = draft["curriculum_notes"]
    assert note["status"] == "general_reference"
    (source,) = note["sources"]
    assert source["kind"] == "reference" and source["url"] == URL
    assert "kebiao" in source["title"] and "CC BY-NC 4.0" in source["title"]
    foreign = {"X-Family-ID": "family-test-other"}
    assert client.get(f"/api/v1/submissions/{sid}", headers=foreign).status_code == 404
    assert confirm(client, foreign, draft).status_code == 404
    assert row_counts(app) == (0, 0, 0)
    changes = [
        {
            "id": note["id"],
            "action": "edit",
            "summary": "用图形比较分数大小。",
            "prompt": "",
            "extension": "",
        }
    ]
    assert confirm(client, family_headers, draft, curriculum_changes=changes).status_code == 200
    assert confirm(client, family_headers, draft).status_code == 409
    # Simulate a new application version with the optional provider disabled.
    app.state.worker.provider = StageFake()
    assert history(client, foreign, draft).status_code == 404
    assert history(client, family_headers, draft).json()["curriculum_notes"][0]["sources"] == [
        source
    ]
    assert row_counts(app) == (1, 1, 1)
    next_id = submit(client, family_headers, child["id"])
    assert app.state.worker.process_one()
    assert not get_draft(client, family_headers, next_id).get("curriculum_notes")
    assert len(requests) == 4


def test_handshake_failure_does_not_count_as_tool_call(
    app, client, child, family_headers, staged_http, monkeypatch, caplog
):
    async def unavailable(self, request):
        assert json.loads(await request.aread())["method"] == "initialize"
        return httpx.Response(503)

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", unavailable)
    sid = submit(client, family_headers, child["id"], "五年级分数的大小比较")
    assert app.state.worker.process_one()
    assert get_draft(client, family_headers, sid)["curriculum_notes"][0]["status"] == "unverified"
    control = [line for line in caplog.messages if line.startswith("analysis_mcp_request ")]
    assert len(control) == 1 and "response_kind=control" in control[0]
    summary = [line for line in caplog.messages if line.startswith("analysis_curriculum_end ")]
    assert len(summary) == 1 and "request_count=" not in summary[0]
    assert "result_count=1" in summary[0]


@pytest.mark.parametrize("outcome", ["lease", "cancel", "throttled"])
def test_late_result_or_dependency_failure(
    app, client, child, family_headers, staged_http, outcome
):
    requests, effect = staged_http
    sid = submit(client, family_headers, child["id"], "五年级分数的大小比较")

    def intervene():
        if outcome == "throttled":
            return httpx.Response(429)
        if outcome == "cancel":
            response = client.post(f"/api/v1/submissions/{sid}/cancel", headers=family_headers)
            assert response.status_code == 200
        else:
            with app.state.database.session_factory() as db:
                job = db.scalar(select(AgentJob).where(AgentJob.submission_id == sid))
                job.attempts += 1
                job.lease_until += timedelta(minutes=1)
                db.commit()
        return httpx.Response(
            200,
            json={"id": requests[-1]["id"], "jsonrpc": "2.0", "result": tool_reply("tools/call")},
        )

    effect.append(intervene)
    assert app.state.worker.process_one()
    assert len(requests) == 4
    assert row_counts(app) == (0, 0, 0)
    if outcome == "throttled":
        draft = get_draft(client, family_headers, sid)
        assert draft["curriculum_notes"][0]["status"] == "unverified"
        assert not draft["curriculum_notes"][0]["sources"]
        assert confirm(client, family_headers, draft, manual_entry=True).status_code == 200
    else:
        with app.state.database.session_factory() as db:
            row = db.get(LearningSubmission, sid)
            assert row.proposal_json is None
            assert row.state == ("cancelled" if outcome == "cancel" else "analyzing")


@pytest.mark.skipif(not os.getenv("PUSH_KIDS_TEST_MYSQL_URL"), reason="isolated MySQL5.7")
class TestMySQL:
    @pytest.fixture
    def app(self, tmp_path, monkeypatch):
        yield from mysql_app.__wrapped__(tmp_path, monkeypatch)

    def test_mysql_edited_snapshot(
        self, app, client, family_headers, child, staged_http, caplog, monkeypatch
    ):
        process = app.state.worker.process_one

        def due():
            with app.state.database.session_factory() as db:
                job = db.scalar(select(AgentJob).where(AgentJob.state == "queued"))
                job.available_at = utcnow() - timedelta(seconds=2)
                db.commit()
            return process()

        monkeypatch.setattr(app.state.worker, "process_one", due)
        test_staged_job_with_kebiao_only(
            client, app, child, family_headers, staged_http, caplog, False
        )
