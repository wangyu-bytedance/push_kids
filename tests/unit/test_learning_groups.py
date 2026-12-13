from time import monotonic

import pytest
from push_kids.agent_processing.curriculum_sources import SearchResult, SearchSource
from push_kids.agent_processing.failures import StageFailure
from push_kids.agent_processing.learning_groups import (
    GroupPlan,
    KnowledgePlan,
    assemble,
    bind_plan,
    build_groups,
    find_references,
    retain_reviewed,
    validate_goals,
)
from push_kids.agent_processing.learning_page import QuestionPoint
from push_kids.agent_processing.stage_contracts import QualityReviewResult
from push_kids.agent_processing.telemetry import AnalysisTrace


def point(n, name="20以内进位加法", form="计算", subject="数学"):
    return QuestionPoint(
        subject=subject,
        name=name,
        evidence=f"第{n}题：8+{n}",
        materials=["m1"],
        confidence="high",
        locator=str(n),
        stem=f"8+{n}",
        focus=name,
        form=form,
    )


def test_a_corrected_evidence_entry_invalidates_only_its_own_shortcut():
    from push_kids.agent_processing.photo_identity import PhotoIdentity, reviewed_identities

    points = {"c1": point(7), "c2": point(8)}
    goals = plan(["c1"])
    goals.items.extend(plan(["c2"]).items)
    original = assemble(goals, points, {"c1": ["c1"], "c2": ["c2"]}, {}, {"m1"})
    identity = PhotoIdentity("registered", "数学", original.items[0].name)
    final = original.model_copy(deep=True)
    final.evidence[0].detail = "复核发现题目条件变化"
    assert reviewed_identities(dict.fromkeys(points, identity), points, original, final) == {
        1: identity
    }


def test_partition_and_reassembly_preserve_repeated_questions_and_forms():
    points = {"c1": point(7), "c2": point(9), "c3": point(8, form="填空")}
    groups = build_groups(points, GroupPlan(groups=[["c1", "c2"], ["c3"]]))
    assert list(groups) == ["c1", "c3"]
    result = assemble(plan(["c1", "c3"]), points, groups, {}, {"m1"})
    assert result.items[0].members == ["c1", "c2", "c3"]
    assert len(result.evidence) == 3
    assert result.source_checks[0].item_aliases == ["i0"]


def test_review_rejects_cross_rule_merge_and_can_isolate_local_evidence():
    points = {"c1": point(7), "c2": point(1, name="10以内不进位加法")}
    groups = {k: [k] for k in points}
    combined = assemble(plan(list(points)), points, groups, {}, {"m1"})
    with pytest.raises(StageFailure):
        validate_goals(combined, points)
    separate = plan(["c1"])
    separate.items.append(plan(["c2"]).items[0].model_copy(update={"name": "10以内不进位加法"}))
    result = assemble(separate, points, groups, {}, {"m1"})
    validate_goals(result, points)
    review = QualityReviewResult(
        passed=False, issues=[dict(code="unsupported_by_evidence", items=["i0"], basis="图示模糊")]
    )
    kept = retain_reviewed(result, review)
    assert [item.members for item in kept.items] == [["c2"]]
    assert kept.omissions[0].members == ["c1"]
    assert kept.source_checks[0].item_aliases == ["i0"]
    assert [e.key for e in kept.evidence] == ["e1"]
    review.issues[0].items = ["q"]
    with pytest.raises(StageFailure):
        retain_reviewed(result, review)


def test_large_repetition_preserves_all_members_and_source_pages():
    points = {f"c{n}": point(n) for n in range(1, 61)}
    for n, p in enumerate(points.values()):
        p.materials = [f"m{1 + n // 20}"]
    result = assemble(plan(["c1"]), points, {"c1": list(points)}, {}, {"m1", "m2", "m3"})
    assert len(result.items[0].members) == 60
    assert {e.material for e in result.evidence} == {"m1", "m2", "m3"}
    assert all(len(e.detail) <= 160 for e in result.evidence)


def plan(reps, refs=None):
    return KnowledgePlan.model_validate(
        dict(
            summary="练习进位加法",
            items=[
                dict(
                    groups=reps,
                    name="20以内进位加法",
                    category="计算",
                    display_kind="arithmetic",
                    review_method="变式练习",
                    estimated_minutes=2,
                )
            ],
            omitted=[],
            references=refs or [],
        )
    )


def reading(subject, name, stem, focus, page):
    p = point(page, name=name, subject=subject)
    p.stem, p.evidence, p.focus, p.form = stem, f"1：{stem}", focus, focus
    p.materials = [f"m{page}"]
    return p


def paired(a, b, *, together=False):
    points = {"c1": a, "c2": b}
    groups = {k: [k] for k in points}
    goals = plan(list(points) if together else ["c1"])
    if not together:
        goals.items.extend(plan(["c2"]).items)
    for i, goal in enumerate(goals.items):
        goal.name = f"模型拆出的考点{i}"
    bound = bind_plan(goals, groups, {}, points)
    result = assemble(bound, points, groups, {}, {"m1", "m2"})
    validate_goals(result, points)
    return result


@pytest.mark.parametrize(
    "subject,target,first,second",
    [
        ("语文", "古诗词《静夜思》", "背诵古诗《静夜思》", "默写《静夜思》并写出作者"),
        ("语文", "汉字拼写", "看拼音写字 shān", "看拼音写词 shuǐ guǒ"),
        ("语文", "汉字笔顺", "写出水的笔顺", "木的第三笔是什么"),
        ("英语", "交通主题词汇", "Words: bus, bike", "交通工具配图：train"),
        ("英语", "I can ...", "用 I can ... 造句：swim", "用 I can ... 说话：jump"),
        ("数学", "20以内加减法不等式填数", "□+4<12 最大填几", "□−2>5 最小填几"),
    ],
)
def test_distinct_exercises_share_one_target_but_keep_each_page_and_focus(
    subject, target, first, second
):
    a = reading(subject, target, first, "考点甲", 1)
    b = reading(subject, target, second, "考点乙", 2)
    result = paired(a, b)
    assert [x.name for x in result.items] == [target]
    assert result.items[0].teaching_scope.goal == "考点甲；考点乙"
    assert [e.detail for e in result.evidence] == [a.evidence, b.evidence]
    result.items[0].name = "随意改名"
    with pytest.raises(StageFailure):
        validate_goals(result, {"c1": a, "c2": b})


@pytest.mark.parametrize(
    "subject,first,second",
    [
        ("语文", "古诗词《春晓》", "古诗词《静夜思》"),
        ("语文", "汉字拼写", "汉字笔顺"),
        ("英语", "交通主题词汇", "动物主题词汇"),
        ("英语", "I can ...", "I like ..."),
        ("英语", "动物主题词汇", "I can ..."),
        ("数学", "20以内加减法不等式填数", "100以内加减法不等式填数"),
    ],
)
def test_different_photo_targets_must_not_share_a_goal(subject, first, second):
    with pytest.raises(StageFailure):
        paired(
            reading(subject, first, first, "练习", 1),
            reading(subject, second, second, "练习", 2),
            together=True,
        )


def test_unbracketed_poem_heading_and_standalone_exercise_keep_one_title():
    a = reading("语文", "古诗词《咏鹅》", "默写古诗。咏鹅，写出作者。", "默写", 1)
    b = reading("语文", "古诗词《咏鹅》", "解释《咏鹅》中的“咏”。", "字义", 2)
    assert [x.name for x in paired(a, b).items] == ["古诗词《咏鹅》"]
    b.confidence = "low"
    assert len(paired(a, b).items) == 2


def test_low_confidence_does_not_allow_different_poems_to_share_one_item():
    a = reading("语文", "古诗词《春晓》", "背诵古诗《春晓》", "朗读", 1)
    b = reading("语文", "古诗词《江雪》", "默写古诗《江雪》", "默写", 2)
    b.confidence = "low"
    with pytest.raises(StageFailure):
        paired(a, b, together=True)


def test_corrected_poem_must_not_hide_conflicting_work_in_revised_evidence():
    a = reading("语文", "古诗词《江雪》", "默写古诗《江雪》", "默写", 1)
    b = reading("语文", "古诗词《江雪》", "背诵古诗《江雪》", "背诵", 2)
    proposal = paired(a, b)
    proposal.evidence[1].detail = "背诵古诗《春晓》"
    with pytest.raises(StageFailure):
        validate_goals(proposal, {"c1": a, "c2": b}, corrected=frozenset(["c1", "c2"]))


def test_same_title_with_different_printed_attributions_is_not_joined():
    a = reading("语文", "古诗词《山中》", "《山中》 [唐]王维", "朗读", 1)
    b = reading("语文", "古诗词《山中》", "《山中》 唐·王勃", "背诵", 2)
    assert {item.name for item in paired(a, b).items} == {
        "古诗词《山中》（王维）",
        "古诗词《山中》（王勃）",
    }


def test_ambiguous_or_non_poem_titles_do_not_trigger_work_unification():
    for name, stem in [
        ("阅读《春》", "阅读《春》"),
        ("古诗词《春晓》", "背诵一首古诗"),
        ("古诗词《春晓》", "比较《春晓》和《春日》"),
    ]:
        assert (
            len(
                paired(
                    reading("语文", name, stem, "背诵", 1), reading("语文", name, stem, "阅读", 2)
                ).items
            )
            == 2
        )
    a = reading("语文", "古诗词《山中》", "《山中》 作者：王维", "默写", 1)
    b = reading("语文", "古诗词《山中》", "《山中》 作者：王勃", "背诵", 2)
    with pytest.raises(StageFailure):
        paired(a, b, together=True)
    assert len(paired(a, b).items) == 2


@pytest.mark.parametrize(
    "bad",
    [
        [["c1", "c2"]],
        [["c1"], ["c1"]],
        [["c1"]],
        [["c1"], ["c3"]],
    ],
)
def test_group_rejects_cross_subject_incomplete_duplicate_and_unknown_references(bad):
    with pytest.raises(StageFailure):
        build_groups({"c1": point(7), "c2": point(8, subject="英语")}, GroupPlan(groups=bad))


def test_identical_short_names_do_not_hide_different_teaching_goals():
    a = point(1, name="数的比较", form="填空")
    b = point(2, name="数的比较", form="填空")
    a.focus = "同位数比较大小"
    b.focus = "不同位数比较大小"
    with pytest.raises(StageFailure):
        build_groups({"c1": a, "c2": b}, GroupPlan(groups=[["c1", "c2"]]))


def test_wrong_form_or_focus_cannot_be_joined_or_certified_by_unknown_reference():
    for other in [point(8, form="应用题"), point(9, name="20以内不进位加法")]:
        points = {"c1": point(7), "c2": other}
        with pytest.raises(StageFailure):
            build_groups(points, GroupPlan(groups=[["c1", "c2"]]))
    with pytest.raises(StageFailure):
        assemble(
            plan(["c1"], [dict(group="c1", choice=1)]), {"c1": point(7)}, {"c1": ["c1"]}, {}, {"m1"}
        )


@pytest.mark.asyncio
async def test_mcp_uses_only_public_queries_and_rejects_unsupported_sources():
    class Search:
        async def search_batch(self, queries, deadline, trace):
            assert len(queries) == 2 and "秘密" not in repr(queries)
            source = SearchSource(
                "www.kebiao.org",
                "来源",
                "https://www.kebiao.org/standards/a",
                "理解加法的意义",
                True,
                standard=lambda c, s, t: False,
            )
            return [SearchResult("ok", (source,)), SearchResult("deadline")]

    points = {"c1": point(7), "c2": point(6, form="填空")}
    points["c1"].stem = "秘密姓名"
    refs = await find_references(
        points,
        {k: [k] for k in points},
        "小学一年级",
        Search(),
        monotonic() + 30,
        AnalysisTrace.disabled(),
    )
    assert not refs
