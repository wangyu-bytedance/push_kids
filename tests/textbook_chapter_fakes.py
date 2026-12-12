"""Public synthetic chapter protocol, with no private material in responses."""

import json

import httpx
from push_kids.agent_processing.stage_contracts import TeachingScope

from tests.staged_analysis_fakes import StageFake


class ScopedStageFake(StageFake):
    async def generate_stage(self, stage, instructions, payload, schema, images, deadline, trace):
        if stage == "curriculum_summarize":
            self.calls[stage, stage] += 1
            return schema.model_validate(
                {
                    "supported": [
                        {
                            "target": entry["target"],
                            "excerpt": entry["textbook_text"].splitlines()[0],
                        }
                        for entry in payload["targets"]
                        if entry["textbook_text"]
                    ]
                }
            )
        result = await super().generate_stage(
            stage, instructions, payload, schema, images, deadline, trace
        )
        if stage == "merge":
            for item in result.items:
                item.teaching_scope = TeachingScope(
                    goal="根据两组数量说明合并求总数的方法",
                    boundary="十以内两组合并，数位分解与比较多少分别处理",
                    focus_evidence_key=item.evidence_keys[0],
                )
        return result


def lesson(book="人教版数学5年级下册", title="分数的基本性质", suffix="one"):
    return {
        "textbook": book,
        "lesson": title,
        "url": f"https://www.kebiao.org/textbooks/ed_public/standards#lesson-{suffix}",
        "points": [
            {"text": "说明分数的大小不变", "quote": "分子分母同乘非零数", "where": "公开教材"}
        ],
        "objectives": [{"text": "演示等值分数", "basis": ["MA-S3-NA-01.3"]}],
    }


def chapter_payload(rows=None):
    return {
        "isError": False,
        "structuredContent": {
            "understood": {"subject": "数学", "edition": "人教版", "grade": 5, "volume": "下册"},
            "lessons": [lesson()] if rows is None else rows,
            "results": [],
            "elsewhere": [],
            "other_editions": [],
        },
    }


class ChapterServer:
    def __init__(self, payload=None, status=200):
        self.payload = payload or chapter_payload()
        self.status = status
        self.messages = []

    async def __call__(self, request):
        if request.method == "DELETE":
            return httpx.Response(405)
        message = json.loads(request.content)
        self.messages.append(message)
        method = message["method"]
        if method == "notifications/initialized":
            return httpx.Response(202)
        if method == "initialize":
            result = {
                "protocolVersion": "2025-11-25",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "kebiao", "version": "1.2.0"},
            }
        elif method == "tools/list":
            result = {
                "tools": [
                    {
                        "name": "search_standards",
                        "inputSchema": {
                            "type": "object",
                            "required": ["query"],
                            "properties": {
                                "query": {"type": "string"},
                                "subject": {"type": "string"},
                                "stage": {"type": "string"},
                                "limit": {"type": "integer"},
                            },
                        },
                    },
                    {
                        "name": "find_textbook_chapter",
                        "inputSchema": {
                            "type": "object",
                            "required": ["query"],
                            "properties": {
                                key: {"type": "string"}
                                for key in ("query", "subject", "edition", "grade", "volume")
                            },
                        },
                    },
                ]
            }
        else:
            assert method == "tools/call"
            assert message["params"]["name"] == "find_textbook_chapter"
            if self.status != 200:
                return httpx.Response(self.status)
            result = self.payload
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": message["id"], "result": result})
