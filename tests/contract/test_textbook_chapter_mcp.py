"""The chapter tool is opt-in and shares the existing six-call session budget."""

from copy import deepcopy
from time import monotonic

import httpx
import pytest
from push_kids.agent_processing.mcp_client import McpClient, McpError
from push_kids.agent_processing.telemetry import AnalysisTrace
from test_mcp_client import ARGS, SCHEMA, Server, result

CHAPTER_ARGS = {
    "query": "分数的基本性质",
    "subject": "数学",
    "edition": "人教版",
    "grade": "五年级",
    "volume": "下册",
}
CHAPTER_SCHEMA = {
    "type": "object",
    "required": ["query"],
    "additionalProperties": False,
    "properties": {key: {"type": "string"} for key in CHAPTER_ARGS},
}


def server():
    def override(message):
        if message["method"] == "tools/list":
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": message["id"],
                    "result": {
                        "tools": [
                            {"name": "search_standards", "inputSchema": deepcopy(SCHEMA)},
                            {
                                "name": "find_textbook_chapter",
                                "inputSchema": deepcopy(CHAPTER_SCHEMA),
                            },
                        ]
                    },
                },
            )
        if message["method"] == "tools/call":
            return httpx.Response(
                200, json={"jsonrpc": "2.0", "id": message["id"], "result": result("tools/call")}
            )
        return None

    return Server(override=override)


@pytest.mark.asyncio
async def test_textbook_chapter_opt_in_shares_tool_budget():
    instance = server()
    async with McpClient(
        monotonic() + 3,
        AnalysisTrace("chapter", 1),
        transport=httpx.MockTransport(instance),
        enable_chapters=True,
    ) as client:
        for _ in range(3):
            await client.chapter(CHAPTER_ARGS)
            await client.search(ARGS)
        with pytest.raises(McpError, match="capacity"):
            await client.chapter(CHAPTER_ARGS)
    names = [m["params"]["name"] for m in instance.messages if m["method"] == "tools/call"]
    assert names == ["find_textbook_chapter", "search_standards"] * 3


@pytest.mark.asyncio
async def test_textbook_chapter_remains_closed_without_opt_in():
    instance = server()
    async with McpClient(
        monotonic() + 3, AnalysisTrace("chapter", 1), transport=httpx.MockTransport(instance)
    ) as client:
        with pytest.raises(McpError, match="invalid_arguments"):
            await client.chapter(CHAPTER_ARGS)
    assert not any(m["method"] == "tools/call" for m in instance.messages)
