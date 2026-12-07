import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from openai import APIStatusError
from push_kids.agent_processing import review_material_provider
from push_kids.agent_processing.review_material_provider import (
    ArkReviewMaterialProvider,
    ReviewMaterialGenerationError,
    build_review_material_provider,
    skill_instructions,
    skill_version,
)
from push_kids.knowledge.review_material_contracts import ExamPoint, Rule
from push_kids.platform.config import Settings

_SUBJECT = "英语"
_TOPIC = "名词复数"
_LABEL = "辅音字母 + y 改成 -ies"
_RULE = Rule(id="r1", text="辅音字母加 y 结尾，把 y 改成 ies")
_OTHER_RULE = Rule(id="r2", text="名词词尾常规加 s")
_POINT = ExamPoint(
    id="exam-point-1", label=_LABEL, rule=_RULE.text, example="baby → babies", rule_ids=("r1",)
)


def _response(**changes):
    return {
        "subject": _SUBJECT,
        "topic": _TOPIC,
        "targets": [_LABEL],
        "prompt": "请写出 puppy 的复数。",
        "answer": "puppies",
        "explanation": "辅音字母 p 加 y 结尾，改 y 为 ies。",
        **changes,
    }


@pytest.mark.asyncio
async def test_exam_points_bind_referenced_rules_and_have_stable_identity(monkeypatch):
    provider = ArkReviewMaterialProvider(Settings())
    section = {"label": _LABEL, "rule": _RULE.text, "example": _POINT.example, "rule_ids": ["r1"]}
    response = {"subject": _SUBJECT, "topic": _TOPIC, "sections": [section], "uncertainties": []}
    request = AsyncMock(return_value=json.dumps(response))
    monkeypatch.setattr(provider, "_request", request)

    first = await provider.exam_points(_SUBJECT, _TOPIC, (_RULE, _OTHER_RULE))
    second = await provider.exam_points(_SUBJECT, _TOPIC, (_RULE, _OTHER_RULE))

    assert len(first) == 1
    assert first == second
    assert (first[0].label, first[0].rule_ids) == (_LABEL, ("r1",))
    request.return_value = json.dumps({**response, "sections": [{**section, "rule_ids": ["r3"]}]})
    with pytest.raises(ReviewMaterialGenerationError, match="validation"):
        await provider.exam_points(_SUBJECT, _TOPIC, (_RULE, _OTHER_RULE))


@pytest.mark.asyncio
async def test_questions_send_only_the_linked_rules_and_preserve_strict_target(monkeypatch):
    provider = ArkReviewMaterialProvider(Settings())
    request = AsyncMock(return_value=json.dumps({"questions": [_response()], "uncertainties": []}))
    monkeypatch.setattr(provider, "_request", request)

    output = await provider.questions(_SUBJECT, _TOPIC, (_RULE, _OTHER_RULE), _POINT)

    assert [question.answer for question in output] == ["puppies"]
    payload = json.loads(request.call_args.args[0]["input"][0]["content"])
    assert payload["count"] == 2
    assert payload["mode"] == "scheduled_review"
    assert payload["topics"][0]["known_rules"] == [_RULE.text]
    assert payload["topics"][0]["exam_points"][0]["label"] == _LABEL


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "questions",
    [
        [_response(targets=[_LABEL + "。"])],
        [_response(subject="语文")],
        [_response(topic="名词")],
        [_response(prompt=" ")],
        [_response(prompt="正确答案是 puppies，请抄写。")],
        [_response(explanation="电话 13812345678")],
        [_response(), _response(answer="puppys")],
        [_response(), _response(), _response()],
        [_response(extra="外来字段")],
    ],
)
async def test_questions_reject_untrusted_output(monkeypatch, questions):
    provider = ArkReviewMaterialProvider(Settings())
    request = AsyncMock(return_value=json.dumps({"questions": questions, "uncertainties": []}))
    monkeypatch.setattr(provider, "_request", request)
    with pytest.raises(ReviewMaterialGenerationError, match="validation") as failure:
        await provider.questions(_SUBJECT, _TOPIC, (_RULE,), _POINT)
    assert failure.value.retryable is False


@pytest.mark.asyncio
async def test_questions_skip_when_confirmed_scope_is_empty(monkeypatch):
    provider = ArkReviewMaterialProvider(Settings())
    request = AsyncMock()
    monkeypatch.setattr(provider, "_request", request)
    assert await provider.questions(_SUBJECT, _TOPIC, (), _POINT) == ()
    request.assert_not_awaited()


@pytest.mark.asyncio
async def test_questions_accept_missing_or_duplicate_questions_without_inventing_fill(monkeypatch):
    provider = ArkReviewMaterialProvider(Settings())
    request = AsyncMock()
    monkeypatch.setattr(provider, "_request", request)

    request.return_value = json.dumps({"questions": [], "uncertainties": ["材料不足"]})
    assert await provider.questions(_SUBJECT, _TOPIC, (_RULE,), _POINT) == ()
    request.return_value = json.dumps(
        {"questions": [_response(), _response(prompt="请写出 puppy 的复数！")], "uncertainties": []}
    )
    assert len(await provider.questions(_SUBJECT, _TOPIC, (_RULE,), _POINT)) == 1


def test_bundled_stage_skills_expose_semantic_instructions():
    assert "observed_rules" in skill_instructions("push-kids-identify-knowledge")
    assert "knowledge_id" in skill_instructions("push-kids-match-knowledge")
    for name in (
        "push-kids-identify-knowledge",
        "push-kids-match-knowledge",
        "push-kids-generate-review",
        "push-kids-generate-questions",
    ):
        assert len(bytes.fromhex(skill_version(name))) == 32


@pytest.mark.asyncio
async def test_test_environment_fixture_is_deterministic_and_scope_linked():
    settings = Settings(PUSH_KIDS_AI_PROVIDER="test", PUSH_KIDS_ENV="test")
    provider = build_review_material_provider(settings)
    points = await provider.exam_points(_SUBJECT, _TOPIC, (_RULE,))
    assert points == await provider.exam_points(_SUBJECT, _TOPIC, (_RULE,))
    assert points[0].rule_ids == (_RULE.id,)
    assert await provider.questions(_SUBJECT, _TOPIC, (_OTHER_RULE,), points[0]) == ()
    questions = await provider.questions(_SUBJECT, _TOPIC, (_RULE,), points[0])
    assert questions[0].answer == _RULE.text


@pytest.mark.asyncio
async def test_missing_ark_key_is_safe_and_not_retryable():
    provider = ArkReviewMaterialProvider(Settings(ARK_API_KEY=None))

    with pytest.raises(ReviewMaterialGenerationError, match="^config$") as failure:
        await provider.exam_points(_SUBJECT, _TOPIC, (_RULE,))
    assert not failure.value.retryable


@pytest.mark.asyncio
async def test_waiting_for_the_shared_request_slot_consumes_the_deadline(monkeypatch):
    provider = ArkReviewMaterialProvider(Settings(ARK_API_KEY="fixture-only"))
    slots = SimpleNamespace(acquire=lambda *, blocking: False)
    monkeypatch.setattr(review_material_provider, "REQUEST_SLOTS", slots)
    monkeypatch.setattr(review_material_provider, "_DEADLINE_SECONDS", 0.01)

    with pytest.raises(ReviewMaterialGenerationError, match="^queue_deadline$") as failure:
        await provider.exam_points(_SUBJECT, _TOPIC, (_RULE,))
    assert failure.value.retryable


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "reason", "retryable"),
    [(429, "rate_limited", True), (403, "auth", False), (500, "provider_error", True)],
)
async def test_ark_http_errors_expose_only_safe_retry_fields(
    monkeypatch, status, reason, retryable
):
    provider = ArkReviewMaterialProvider(Settings(ARK_API_KEY="fixture-only"))
    response = httpx.Response(
        status, request=httpx.Request("POST", "https://example.test"), headers={"Retry-After": "85"}
    )
    request = AsyncMock(side_effect=APIStatusError("sensitive", response=response, body="private"))
    sdk = AsyncMock()
    sdk.__aenter__.return_value = SimpleNamespace(responses=SimpleNamespace(create=request))
    monkeypatch.setattr(review_material_provider, "AsyncOpenAI", lambda **kwargs: sdk)
    with pytest.raises(ReviewMaterialGenerationError, match=f"^{reason}$") as failure:
        await provider.exam_points(_SUBJECT, _TOPIC, (_RULE,))
    assert failure.value.retryable == retryable
    assert failure.value.retry_after == 60
    assert request.await_args.kwargs["store"] is False
    assert request.await_args.kwargs["text"]["format"]["strict"] is True
    assert "tools" not in request.await_args.kwargs
