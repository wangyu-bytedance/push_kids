"""Question-first extraction retains evidence and rejects invented scope."""

import pytest
from push_kids.agent_processing.failures import StageFailure
from push_kids.agent_processing.learning_page import (
    QuestionPage,
    QuestionPoint,
    page_incomplete,
    photo_book_hints,
    to_material,
    validate_page,
)
from pydantic import ValidationError


@pytest.mark.parametrize(
    "change",
    [
        {"historical": True},
        {"override": {"volume": "下册"}},
        {"items": [{"subject_name": "数学", "status": "grade_pending"}]},
        {"items": [None] * 21},
    ],
)
def test_stale_or_conflicting_context_cannot_become_a_textbook_claim(change):
    subject = {
        "subject_name": "数学",
        "grade": "小学一年级",
        "status": "ready",
        "publisher": "人教版",
        "volume": "上册",
    }
    current = {"historical": False, "items": [subject]}
    assert photo_book_hints(current, "小学一年级", {"数学"}) == {"数学": "人教版·上册"}
    assert not photo_book_hints(current, "小学二年级", {"数学"})
    assert not photo_book_hints(current, "小学一年级", {"英语"})
    assert not photo_book_hints({**current, **change}, "小学一年级", {"数学"})


def reading(**changes):
    return {
        "subject": "数学",
        "locator": "第2题（1）",
        "stem": "用竖式计算28＋17。图中十位、个位分别对齐。",
        "target": "两位数加两位数的进位加法",
        "focus": "个位满十向十位进一，数位对齐",
        "form": "竖式计算",
        "confidence": "high",
        **changes,
    }


def page(**changes):
    return QuestionPage.model_validate(
        {
            "status": "content",
            "needs_context": False,
            "incomplete": False,
            "excerpt": "数学竖式练习和英语词汇连线",
            "items": [reading()],
            **changes,
        }
    )


def test_mixed_subjects_and_multiple_targets_retain_question_evidence():
    value = page(
        items=[
            reading(),
            reading(target="竖式数位对齐", focus="同一数位对齐"),
            reading(
                subject="英语",
                locator="第3题",
                stem="Read and match: cat, dog。图示为猫和狗。",
                target="cat、dog的认读",
                focus="词义与动物图示对应",
                form="图词连线",
            ),
        ]
    )
    validate_page(value, {"m2"}, {"数学", "英语"})
    result = to_material(value, "m2")
    assert len(result.items) == 3
    assert all(isinstance(item, QuestionPoint) for item in result.items)
    item = result.items[0]
    assert item.name == "两位数加两位数的进位加法"
    assert item.evidence == "第2题（1）：用竖式计算28＋17。图中十位、个位分别对齐。"
    assert item.materials == ["m2"]
    assert item.model_dump()["stem"] == value.items[0].stem
    assert item.model_dump()["focus"] == "个位满十向十位进一，数位对齐"
    assert item.model_dump()["form"] == "竖式计算"
    assert item.model_dump()["locator"] == "第2题（1）"
    assert result.items[2].subject == "英语"


@pytest.mark.parametrize("aliases", [set(), {"t"}, {"m0"}, {"m10"}, {"m1", "m2"}])
def test_page_requires_one_host_photo_alias(aliases):
    with pytest.raises(StageFailure, match="validation"):
        validate_page(page(), aliases, {"数学"})


def test_unknown_subject_is_rejected_without_leaking_model_text():
    with pytest.raises(StageFailure, match="validation") as caught:
        validate_page(page(items=[reading(subject="模型编造的身份")]), {"m1"}, {"数学"})
    assert "模型编造的身份" not in str(caught.value)


@pytest.mark.parametrize(
    "changes",
    [
        {"status": "non_learning"},
        {"status": "non_learning", "items": [], "needs_context": True},
        {"items": [], "needs_context": False},
    ],
)
def test_inconsistent_status_and_empty_content_are_rejected(changes):
    with pytest.raises(StageFailure, match="coverage"):
        validate_page(page(**changes), {"m1"}, {"数学"})


def test_unreadable_page_uses_existing_retryable_failure():
    value = page(status="unreadable", items=[], incomplete=True)
    assert page_incomplete(value)
    with pytest.raises(StageFailure, match="unreadable"):
        validate_page(value, {"m1"}, {"数学"})


def test_repeated_identical_question_target_is_rejected_but_distinct_targets_are_allowed():
    value = page(items=[reading(), reading()])
    with pytest.raises(StageFailure, match="validation"):
        validate_page(value, {"m1"}, {"数学"})


def test_cross_page_context_stays_distinct_from_incomplete_evidence():
    value = page(needs_context=True, items=[])
    validate_page(value, {"m1"}, {"数学"})
    assert to_material(value, "m1").needs_context
    assert not page_incomplete(value)
    assert page_incomplete(page(incomplete=True))
    assert page_incomplete(page(items=[reading(confidence="low")]))
    assert page_incomplete(page(items=[reading(focus="图中总数关系存在辨别缺口")]))


@pytest.mark.parametrize(
    "stem",
    ["填空：11=（ ）−7＝11；", "7=13－□=7", "4＝( )+2=4（左边有涂改）"],
)
def test_ambiguous_repeated_result_retains_evidence_but_requires_review(stem):
    value = page(items=[reading(stem=stem)])
    assert page_incomplete(value)
    item = to_material(value, "m1").items[0]
    assert stem in item.evidence
    assert item.confidence == "low"


@pytest.mark.parametrize("stem", ["14=□−3", "17−□=9+2", "12=5+7=12", "4=□+2=40"])
def test_single_equality_and_explicit_chain_do_not_trigger_transcription_warning(stem):
    assert not page_incomplete(page(items=[reading(stem=stem)]))


def test_non_learning_page_has_no_candidates_and_no_cross_page_dependency():
    value = page(status="non_learning", items=[], excerpt="只有页码和装饰")
    validate_page(value, {"m1"}, {"数学"})
    result = to_material(value, "m1")
    assert result.status == "non_learning"
    assert result.items == []
    assert not page_incomplete(value)


def test_readable_non_question_block_retains_its_actual_learning_objects():
    value = page(
        items=[
            reading(
                subject="语文",
                locator="左上词表",
                stem="认一认：日、月、水、火。",
                target="日、月、水、火的认读",
                focus="字形与字音对应",
                form="词表认读",
            )
        ]
    )
    validate_page(value, {"m1"}, {"语文"})
    assert to_material(value, "m1").items[0].name == "日、月、水、火的认读"


def test_long_stem_is_kept_while_short_evidence_remains_bounded():
    stem = "图示：" + "甲比乙多3，丙比甲少2。" * 60
    value = page(items=[reading(stem=stem)])
    result = to_material(value, "m1")
    assert result.items[0].model_dump()["stem"] == stem
    assert len(result.items[0].evidence) == 200
    assert result.items[0].evidence.startswith("第2题（1）：图示：")


def test_schema_is_strict_bounded_and_has_no_answer_or_identity_fields():
    schema = QuestionPage.model_json_schema()
    for model in [schema, *schema["$defs"].values()]:
        assert model["additionalProperties"] is False
        assert set(model["required"]) == set(model["properties"])
    assert schema["properties"]["items"]["maxItems"] == 20
    assert not {"answer", "score", "mastery", "child_id", "materials"} & set(
        schema["$defs"]["QuestionReading"]["properties"]
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"items": [reading()] * 21},
        {"items": [reading(answer="45")]},
        {"items": [reading(subject="  ")]},
        {"items": [reading(stem="  ")]},
        {"items": [reading(focus="  ")]},
        {"items": [reading(target="  ")]},
        {"items": [reading(form="  ")]},
        {"items": [reading(locator="  ")]},
        {"needs_context": "false"},
        {"family_id": "invented"},
    ],
)
def test_malformed_model_output_is_rejected(changes):
    with pytest.raises(ValidationError):
        page(**changes)
