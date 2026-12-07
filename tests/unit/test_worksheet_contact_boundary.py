"""Regression for contact information at the actual Ark generation boundary."""

import asyncio
import json
from types import SimpleNamespace

import pytest
from push_kids.agent_processing.worksheet_contracts import WorksheetInput
from push_kids.agent_processing.worksheet_provider import ArkWorksheetProvider
from push_kids.platform.config import Settings


@pytest.mark.parametrize(
    "contact",
    [
        "联系人：Ｆａｋｅ　Ｎａｍｅ，邮箱ｐｕｐｉｌ＠ｅｘａｍｐｌｅ．ｏｒｇ，电话010-8888-8888",
        "Ｆａｋｅ\u200bＮａｍｅ，邮件 pupil\u200b@example.org，电话(010) 8888 8888",
        "Ｆａｋｅ Ｎａｍｅ，邮箱PUPIL@example.org，电话 +86 (10) 8888-8888",
        "Ｆａｋｅ Ｎａｍｅ，手机１３８－００１３－８０００，座机：8888 8888",
    ],
)
def test_generation_transmits_learning_facts_without_contact_variants(monkeypatch, contact):
    adapter = ArkWorksheetProvider(Settings(_env_file=None, ARK_API_KEY="synthetic"))
    prompts = []

    async def capture(kwargs, _deadline):
        assert "tools" not in kwargs
        prompts.append(json.loads(kwargs["input"][0]["content"]))
        return SimpleNamespace(
            status="completed",
            output_text=json.dumps(
                {
                    "questions": [
                        {
                            "alias": "q1",
                            "question_type": "short_answer",
                            "prompt": "比较 3/8 和 5/8，哪个更大？",
                            "answer": "5/8 更大",
                            "explanation": "分母相同，5 大于 3。",
                            "source_ref": None,
                        }
                    ]
                }
            ),
        )

    monkeypatch.setattr(adapter, "_request", capture)
    asyncio.run(
        adapter.generate(
            (
                WorksheetInput(
                    alias="q1",
                    subject="数学",
                    knowledge_title=f"同分母分数大小比较；{contact}",
                    review_action="比较 3/8 和 5/8；记录日期 2026-11-14；计算 1234-5678 和 2²",
                ),
            ),
            "三年级",
            search_enabled=False,
            known_names=("Fake Name",),
        )
    )
    assert len(prompts) == 1
    item = prompts[0]["items"][0]
    assert item["knowledge_title"].startswith("同分母分数大小比较")
    assert not any(ch.isascii() and ch.isalnum() for ch in item["knowledge_title"])
    assert not any("\uff01" <= ch <= "\uff5e" for ch in item["knowledge_title"])
    assert item["review_action"].replace(";", "；") == (
        "比较 3/8 和 5/8；记录日期 2026-11-14；计算 1234-5678 和 2²"
    )
