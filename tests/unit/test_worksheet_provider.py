"""TP-03: the search boundary and generated worksheet are independent."""

import asyncio
import json
from time import monotonic
from types import SimpleNamespace

import pytest
from push_kids.agent_processing.worksheet_contracts import (
    WorksheetGenerationError,
    WorksheetInput,
    WorksheetSource,
)
from push_kids.agent_processing.worksheet_provider import (
    ArkWorksheetProvider,
    validate_worksheet_source,
)
from push_kids.agent_processing.worksheet_topics import match_public_topic
from push_kids.platform.config import Settings


def sample_input(title="同分母分数大小比较", *, alias="i0"):
    return WorksheetInput(
        alias=alias, subject="数学", knowledge_title=title, review_action="比较两个分数"
    )


def response(body, *, searched=False, url="https://example.edu.cn/fractions", status="completed"):
    output = []
    if searched:
        output.append(SimpleNamespace(type="web_search_call", status="completed"))
        output.append(
            SimpleNamespace(
                type="message",
                content=[
                    SimpleNamespace(
                        type="output_text",
                        annotations=[
                            SimpleNamespace(type="url_citation", url=url, title="分数比较练习")
                        ],
                    )
                ],
            )
        )
    return SimpleNamespace(
        status=status,
        output_text=json.dumps(body, ensure_ascii=False),
        output=output,
        usage=SimpleNamespace(tool_usage=SimpleNamespace(web_search=1 if searched else 0)),
    )


class FakeClient:
    replies = []
    requests = []
    settings = []

    def __init__(self, **kwargs):
        self.responses = self
        self.settings.append(kwargs)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def create(self, **kwargs):
        self.requests.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


@pytest.fixture(autouse=True)
def fake_client(monkeypatch):
    FakeClient.replies = []
    FakeClient.requests = []
    FakeClient.settings = []
    monkeypatch.setattr("push_kids.agent_processing.worksheet_provider.AsyncOpenAI", FakeClient)


def search_reply(*, searched=True, url="https://example.edu.cn/fractions"):
    return response(
        {
            "references": [
                {
                    "topic_key": "fraction_compare",
                    "summary": "比较同分母分数时，可用分子大小判断。",
                    "title": "分数比较练习",
                    "url": url,
                }
            ]
        },
        searched=searched,
    )


def question_reply(*, source_ref="r0", prompt="比较 3/8 和 5/8，哪个更大？"):
    return response(
        {
            "questions": [
                {
                    "alias": "i0",
                    "question_type": "calculation",
                    "prompt": prompt,
                    "answer": "5/8 更大",
                    "explanation": "分母相同，比较分子；5 大于 3。",
                    "source_ref": source_ref,
                }
            ]
        }
    )


def provider():
    return ArkWorksheetProvider(Settings(_env_file=None, ARK_API_KEY="synthetic"))


@pytest.mark.parametrize(
    "subject,title,expected",
    [
        ("数学", "同分母分数大小比较", "fraction_compare"),
        ("语文", "按部首查字典", "radical_dictionary"),
        ("英语", "名词规则复数", "plural_nouns"),
        ("自定义英语", "名词规则复数", None),
        ("数学", "海洋观察", None),
    ],
)
def test_public_search_vocabulary_is_closed(subject, title, expected):
    topic = match_public_topic(subject, title)
    assert (topic.key if topic else None) == expected


@pytest.mark.parametrize(
    "grade,expected_grade,should_search",
    [
        ("小学三年级", "小学三年级", True),
        ("三年级", "小学三年级", True),
        ("学前-大班", "学前-大班", False),
        ("初中一年级", "初中一年级", False),
        ("七年级", "初中一年级", False),
        ("未确认", "学段未确认", False),
    ],
)
def test_canonical_grade_reaches_generation_and_only_primary_reaches_search(
    monkeypatch, grade, expected_grade, should_search
):
    class RoutedClient(FakeClient):
        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return search_reply() if "tools" in kwargs else question_reply(source_ref=None)

    monkeypatch.setattr("push_kids.agent_processing.worksheet_provider.AsyncOpenAI", RoutedClient)
    result = asyncio.run(provider().generate((sample_input(),), grade, search_enabled=True))
    requests = FakeClient.requests
    assert len(requests) == (2 if should_search else 1)
    assert sum("tools" in request for request in requests) == int(should_search)
    generation_payload = json.loads(requests[-1]["input"][0]["content"])
    assert generation_payload["grade"] == expected_grade
    if should_search:
        search_payload = json.loads(requests[0]["input"][0]["content"])
        assert search_payload["grade"] == expected_grade
    else:
        assert result.search_calls == 0 and result.search_status == "not_requested"
        assert "小学" not in requests[-1]["instructions"]


def test_actual_search_citation_can_be_attached_to_matching_question():
    FakeClient.replies = [search_reply(), question_reply()]
    result = asyncio.run(provider().generate((sample_input(),), "三年级", search_enabled=True))

    assert result.search_status == "used"
    assert result.search_calls == 1 and result.generation_calls == 1
    assert result.questions[0].source is not None
    assert result.questions[0].source.url == "https://example.edu.cn/fractions"
    assert len(FakeClient.requests) == 2
    assert FakeClient.requests[0]["tools"] == [
        {"type": "web_search", "sources": ["search_engine"], "max_keyword": 2, "limit": 6}
    ]
    assert FakeClient.requests[0]["max_tool_calls"] == 1
    assert "tools" not in FakeClient.requests[1]
    assert all(req["store"] is False for req in FakeClient.requests)
    assert all(config["max_retries"] == 0 for config in FakeClient.settings)


def test_display_title_comes_from_native_citation():
    found = search_reply()
    body = json.loads(found.output_text)
    body["references"][0]["title"] = "模型自称的来源标题"
    found.output_text = json.dumps(body, ensure_ascii=False)
    FakeClient.replies = [found, question_reply()]
    result = asyncio.run(provider().generate((sample_input(),), "三年级", search_enabled=True))
    assert result.questions[0].source is not None
    assert result.questions[0].source.title == "分数比较练习"


def test_search_payload_uses_only_public_terms_and_masks_generation_input():
    FakeClient.replies = [search_reply(), question_reply(source_ref=None)]
    item = sample_input("同分母分数大小比较，孩子小明 13800138000 parent@example.com")
    result = asyncio.run(
        provider().generate((item,), "三年级", search_enabled=True, known_names=("小明",))
    )
    search_payload = json.dumps(FakeClient.requests[0], ensure_ascii=False)
    generation_payload = json.dumps(FakeClient.requests[1], ensure_ascii=False)
    assert "同分母分数大小比较，孩子" not in search_payload
    assert "13800138000" not in search_payload + generation_payload
    assert "parent@example.com" not in search_payload + generation_payload
    assert "小明" not in search_payload + generation_payload
    assert result.search_status == "no_reference"


@pytest.mark.parametrize(
    "knowledge_title,known_names,private_value",
    [
        ("同分母分数大小比较 李 小明", ("李 小明",), "李 小明"),
        ("同分母分数大小比较 李小明", ("李 小明",), "李小明"),
        ("同分母分数大小比较 李·小明", ("李 小明",), "李·小明"),
        ("同分母分数大小比较 邮箱pupil@example.com练习", (), "pupil@example.com"),
        ("同分母分数大小比较 138-0013-8000", (), "138-0013-8000"),
        ("同分母分数大小比较 +86 138 0013 8000", (), "+86 138 0013 8000"),
        ("同分母分数大小比较 138–0013–8000", (), "138–0013–8000"),
        (
            "同分母分数大小比较 链接https://example.com/private",
            (),
            "https://example.com/private",
        ),
        (
            "同分母分数大小比较 账号wxid_abcdef123456789012345678",
            (),
            "wxid_abcdef123456789012345678",
        ),
    ],
)
def test_generation_request_masks_contact_and_child_name_variants(
    knowledge_title, known_names, private_value
):
    FakeClient.replies = [question_reply(source_ref=None)]
    asyncio.run(
        provider().generate(
            (sample_input(knowledge_title),),
            "三年级",
            search_enabled=False,
            known_names=known_names,
        )
    )
    assert len(FakeClient.requests) == 1
    generation_payload = FakeClient.requests[0]["input"][0]["content"]
    assert "同分母分数大小比较" in generation_payload
    assert private_value not in generation_payload


def test_generation_request_masks_fullwidth_contact_forms():
    FakeClient.replies = [question_reply(source_ref=None)]
    asyncio.run(
        provider().generate(
            (sample_input("同分母分数大小比较 pupil＠example．com １３８－００１３－８０００"),),
            "三年级",
            search_enabled=False,
        )
    )
    generation_payload = FakeClient.requests[0]["input"][0]["content"]
    assert "pupil＠example．com" not in generation_payload
    assert "pupil@example.com" not in generation_payload
    assert "１３８－００１３－８０００" not in generation_payload
    assert "138-0013-8000" not in generation_payload


@pytest.mark.parametrize(
    "searched,url",
    [
        (False, "https://example.edu.cn/fractions"),
        (True, "http://example.edu.cn/fractions"),
        (True, "https://127.0.0.1/secret"),
    ],
)
def test_unverified_or_unsafe_source_is_not_exposed(searched, url):
    FakeClient.replies = [search_reply(searched=searched, url=url), question_reply()]
    result = asyncio.run(provider().generate((sample_input(),), "三年级", search_enabled=True))
    assert result.questions[0].source is None
    assert result.search_status != "used"


def test_unknown_topic_and_search_off_generate_without_tool():
    FakeClient.replies = [question_reply(source_ref=None)]
    result = asyncio.run(
        provider().generate((sample_input("自定义海洋观察记录"),), "未知", search_enabled=True)
    )
    assert result.search_status == "not_requested"
    assert result.search_calls == 0
    assert len(FakeClient.requests) == 1 and "tools" not in FakeClient.requests[0]


def test_search_error_falls_back_to_ai_generation():
    FakeClient.replies = [TimeoutError(), question_reply(source_ref=None)]
    result = asyncio.run(provider().generate((sample_input(),), "三年级", search_enabled=True))
    assert result.search_status == "unavailable"
    assert result.questions[0].source is None
    assert len(FakeClient.requests) == 2


def test_corrupt_generation_fails_with_safe_retryable_category():
    FakeClient.replies = [question_reply(source_ref=None, prompt="答案是 5/8 更大。")]
    with pytest.raises(WorksheetGenerationError) as error:
        asyncio.run(provider().generate((sample_input(),), "三年级", search_enabled=False))
    assert error.value.reason == "validation"
    assert not error.value.retryable


def test_obviously_wrong_arithmetic_answer_is_rejected():
    FakeClient.replies = [
        response(
            {
                "questions": [
                    {
                        "alias": "i0",
                        "question_type": "calculation",
                        "prompt": "计算：2 + 3 = ?",
                        "answer": "4",
                        "explanation": "2加3等于4。",
                        "source_ref": None,
                    }
                ]
            }
        )
    ]
    with pytest.raises(WorksheetGenerationError) as error:
        asyncio.run(provider().generate((sample_input(),), "三年级", search_enabled=False))
    assert error.value.reason == "validation"


def test_reference_for_other_topic_is_not_attached():
    FakeClient.replies = [
        search_reply(),
        response(
            {
                "questions": [
                    {
                        "alias": "i0",
                        "question_type": "calculation",
                        "prompt": "比较 3/8 和 5/8，哪个更大？",
                        "answer": "5/8 更大",
                        "explanation": "分母相同，比较分子。",
                        "source_ref": None,
                    },
                    {
                        "alias": "i1",
                        "question_type": "short_answer",
                        "prompt": "用部首查字法查“晴”，先查什么部首？",
                        "answer": "日字旁",
                        "explanation": "晴的部首是日。",
                        "source_ref": "r0",
                    },
                ]
            }
        ),
    ]
    result = asyncio.run(
        provider().generate(
            (
                sample_input(),
                WorksheetInput(alias="i1", subject="语文", knowledge_title="按部首查字典"),
            ),
            "三年级",
            search_enabled=True,
        )
    )
    assert result.search_calls == 1
    assert all(question.source is None for question in result.questions)
    assert result.search_status == "no_reference"


def test_expired_deadline_starts_no_request():
    with pytest.raises(WorksheetGenerationError) as error:
        asyncio.run(
            provider().generate(
                (sample_input(),), "三年级", search_enabled=True, deadline=monotonic() - 1
            )
        )
    assert error.value.reason == "local_deadline"
    assert FakeClient.requests == []


def test_fully_masked_knowledge_is_skipped_before_network_call():
    item = sample_input("小明 13800138000")
    with pytest.raises(WorksheetGenerationError) as error:
        asyncio.run(
            provider().generate((item,), "三年级", search_enabled=True, known_names=("小明",))
        )
    assert error.value.reason == "input"
    assert FakeClient.requests == []


def test_shared_request_slot_queue_respects_deadline(monkeypatch):
    class BusySlots:
        releases = 0

        def acquire(self, blocking=False):
            assert blocking is False
            return False

        def release(self):
            self.releases += 1

    slots = BusySlots()
    monkeypatch.setattr("push_kids.agent_processing.worksheet_provider._REQUEST_SLOTS", slots)
    with pytest.raises(WorksheetGenerationError) as error:
        asyncio.run(
            provider().generate(
                (sample_input(),),
                "三年级",
                search_enabled=False,
                deadline=monotonic() + 0.02,
            )
        )
    assert error.value.reason == "local_deadline" and error.value.retryable
    assert slots.releases == 0 and FakeClient.requests == []


@pytest.mark.parametrize(
    "url,domain,valid",
    [
        ("https://example.edu.cn/fractions", "example.edu.cn", True),
        ("http://example.edu.cn/fractions", "example.edu.cn", False),
        ("https://127.0.0.1/private", "127.0.0.1", False),
        ("https://user:password@example.edu.cn/a", "example.edu.cn", False),
        ("https://example.edu.cn:443/a", "example.edu.cn", False),
        ("https://example.edu.cn/a?access_token=abc", "example.edu.cn", False),
        ("https://example.edu.cn/a?%61ccess_token=abc", "example.edu.cn", False),
        ("https://example.edu.cn/a%0Anew", "example.edu.cn", False),
        ("https://example.edu.cn/a", "wrong.edu.cn", False),
    ],
)
def test_persistence_can_revalidate_source(url, domain, valid):
    source = WorksheetSource(title="练习参考", url=url, domain=domain)
    assert validate_worksheet_source(source) is valid
