"""Independent, synthetic content and scope cases for EDU-02."""

import pytest
from push_kids.knowledge.content_contracts import TargetProposal
from push_kids.knowledge.content_templates import semantic_key, validate_content


def hanzi(char="清", action="认读"):
    return dict(
        kind="hanzi",
        template_version=1,
        character=char,
        pinyin=[],
        radical=None,
        words=[],
        observed_actions=[action],
        confusable_source_ids=[],
    )


def word(**changes):
    return (
        dict(
            kind="word",
            template_version=1,
            language="en",
            lemma="apple",
            sense="fruit",
            proper_name=False,
            part_of_speech=None,
            pronunciation=None,
            collocations=[],
            example=None,
            translation=None,
            unit=None,
            theme=None,
            order=None,
        )
        | changes
    )


def poem(**changes):
    return (
        dict(
            kind="poem",
            template_version=1,
            title="春日小诗",
            author="甲",
            text_version="甲本",
            lines=[dict(line_no=1, text="春来一片青", source_ids=["s"])],
            excerpt=True,
            work_part=None,
        )
        | changes
    )


def sentence(action="swim", **changes):
    return (
        dict(
            kind="sentence",
            template_version=1,
            language="en",
            function="表达能力",
            canonical_pattern="I can + V.",
            conditions=["原形"],
            sentence=f"I can {action}.",
            segments=[
                dict(text=t, role=r)
                for t, r in [
                    ("I", "fixed"),
                    (" ", "space"),
                    ("can", "fixed"),
                    (" ", "space"),
                    (action, "slot"),
                    (".", "punctuation"),
                ]
            ],
            examples=[],
            translation=None,
        )
        | changes
    )


def math(family, conditions, **changes):
    return (
        dict(
            kind="math",
            template_version=1,
            problem_family=family,
            objects=["甲", "乙"],
            relations=["匀速"],
            conditions=conditions,
            representation=None,
            method_steps=[],
            diagram_source_ids=[],
            visible_edges=[],
            unknown_edges=[],
        )
        | changes
    )


def target(kind, **changes):
    return TargetProposal.model_validate(
        dict(
            batch_id="b",
            revision=1,
            target_id="t",
            question_ids=["q"],
            subject_id="sub",
            kind=kind,
            object="对象",
            action="求解",
            conditions=[],
            goal="目标",
            boundary="指定范围",
            focus=[],
            source_ids=["s"],
            content_id="c",
        )
        | changes
    )


def key(subject, values, **kwargs):
    return semantic_key(subject, validate_content(values), **kwargs)


def test_hanzi_identity_excludes_observations():
    expected = "df97309afa4cf46a1f90a484258ae324d2e04dbaa2b6bf41fcb3198c8bba33f3"
    assert {key("语文", hanzi(action=a)) for a in ("认读", "书写", "听写")} == {expected}
    assert len({key("语文", hanzi(c)) for c in "清晴情"}) == 3
    assert validate_content(hanzi()).observed_actions == ["认读"]


def test_word_sense_case_and_nfc():
    fruit = key("英语", word())
    assert fruit and fruit == key("英语", word(order=8, theme="food"))
    assert fruit != key("英语", word(lemma="Apple", proper_name=True, sense="company"))
    assert key("英语", word(lemma="bank", sense="shore")) != key(
        "英语", word(lemma="bank", sense="finance")
    )
    assert key("英语", word(lemma="café")) == key("英语", word(lemma="cafe\u0301"))
    assert key("英语", word(sense=None)) is None
    assert key("英语", word(proper_name=None)) is None


def test_sentences_keep_function_not_example():
    ability = key("英语", sentence())
    assert ability and ability == key("英语", sentence("run"))
    assert ability != key(
        "英语",
        sentence(function="请求许可", canonical_pattern="Can I + V?", sentence=None, segments=[]),
    )
    zh = sentence(
        language="zh", function="扩句", canonical_pattern="时间+主谓", sentence=None, segments=[]
    )
    assert key("语文", zh) != key("语文", zh | {"function": "连词成句"})


@pytest.mark.parametrize("text", ["I canswim.", "I can run.", "I cannot swim.", "I can swim"])
def test_segments_must_reconstruct_exactly(text):
    with pytest.raises(ValueError):
        validate_content(sentence(sentence=text))


def test_poem_distinguishes_versions_and_observations():
    original = key("语文", poem())
    assert original and original == key("语文", poem(lines=[], excerpt=None))
    for change in ({"author": "乙"}, {"text_version": "乙本"}, {"work_part": "其二"}):
        assert original != key("语文", poem(**change))
    assert key("语文", poem(author=None)) is None
    assert key("语文", poem(text_version=None)) is None
    with pytest.raises(ValueError):
        validate_content(poem(lines=[dict(line_no=2, text="缺首行", source_ids=["s"])]))


def test_math_roles_constraints_and_diagram():
    def compare(values, action="求解"):
        family = values["problem_family"]
        proposal = target(
            "math",
            object=family,
            action=action,
            conditions=values["conditions"],
            goal=action + family + "、".join(values["conditions"]),
        )
        return key("数学", values, target=proposal)

    meet = math("相遇", ["相向", "同时出发"])
    chase = math("追及", ["同向", "后快前慢"])
    heads = math("鸡兔同笼", ["两类贡献固定"], objects=["鸡", "兔"], relations=["总只数", "总足数"])
    line = math(
        "线段计数",
        ["端点可见"],
        relations=["共线"],
        diagram_source_ids=["s"],
        visible_edges=["AB", "BC"],
        representation="图示",
    )
    tri = math(
        "三角形计数",
        ["三点不共线"],
        relations=["闭合三边"],
        diagram_source_ids=["s"],
        visible_edges=["AB", "BC", "CA"],
        representation="图示",
    )
    keys = {compare(v) for v in [meet, chase, heads, line, tri]}
    assert None not in keys and len(keys) == 5
    assert compare(meet) == compare(
        meet | {"conditions": ["同时出发", "相向", "相向"], "method_steps": ["20÷5"]}
    )
    assert compare(meet) != compare(meet | {"conditions": ["相向", "延迟出发"]})
    assert compare(meet) != compare(meet, "求路程")
    assert compare(heads | {"relations": []}) is None
    assert compare(tri | {"diagram_source_ids": []}) is None
    assert compare(line | {"unknown_edges": ["CD"]}) is None


def test_general_needs_actual_object_and_action():
    content = dict(
        kind="general",
        template_version=1,
        title="句段",
        goal="目标",
        boundary="指定范围",
        rule=None,
        examples=[],
    )
    assert key("语文", content, target=target("general", action="按时间排序")) is None
    keys = []
    for action in ("按时间排序", "按因果关系排序"):
        goal = "将句段" + action
        task = target("general", object="句段", action=action, goal=goal)
        keys.append(key("语文", content | {"goal": goal}, target=task))
    assert all(keys) and keys[0] != keys[1]
    assert key("语文", content) is None


@pytest.mark.parametrize(
    "unsafe",
    [
        "<script>x</script>",
        "https://example.test",
        "javascript:x",
        "data:text/html,x",
        "<img src=x>",
    ],
)
def test_reject_executable_material(unsafe):
    with pytest.raises(ValueError):
        validate_content(word(collocations=[unsafe]))


def test_long_poem_roundtrip_keeps_page_and_line_ownership():
    from push_kids.knowledge.content_templates import content_parts

    lines = [dict(line_no=n, text="春" * 300, source_ids=["s"]) for n in range(1, 81)]
    value = validate_content(poem(lines=lines))
    parts = content_parts(value, content_id="c", revision=3, source_ids={"s"})
    assert len(parts) > 1
    assert [line.model_dump() for p in parts for line in p.content.lines] == lines
    for i, p in enumerate(parts, 1):
        assert (p.part, p.part_count, p.content_revision) == (i, len(parts), 3)
        assert len(p.model_dump_json().encode()) <= 49152
    with pytest.raises(ValueError):
        content_parts(value, content_id="c", revision=3, source_ids={"other"})


def test_unknown_template_read_cannot_trust_the_payload():
    from push_kids.knowledge.content_templates import read_content_view

    for changes in ({"template_version": 2}, {"kind": "other"}):
        body = hanzi() | changes | {"words": ["<script>"]}
        with pytest.raises(ValueError):
            validate_content(body)
        v = read_content_view(
            dict(
                content_id="c",
                content_revision=2,
                content=body,
                read_only=False,
                part=1,
                part_count=1,
                unknown_fields=[],
                unasked_fields=[],
                observed_points=[],
                issue=None,
            ),
            safe_summary="已核摘录",
        )
        assert v.read_only and v.content.summary == "已核摘录" and not v.observed_points
        assert "script" not in v.model_dump_json()


def test_scope_and_missing_fields():
    from push_kids.knowledge.content_templates import content_parts

    params = dict(content_id="c", revision=1, source_ids={"s"})
    value = validate_content(word(sense=None))
    (v,) = content_parts(value, **params, unknown_fields=["sense"], unasked_fields=["order"])
    assert v.issue == "missing_material" and v.content.sense is None
    for bad in ("lemma", "fake", "order"):
        with pytest.raises(ValueError):
            content_parts(value, **params, unknown_fields=[bad], unasked_fields=["order"])
    with pytest.raises(ValueError):
        content_parts(validate_content(hanzi() | {"confusable_source_ids": ["other"]}), **params)


def test_read_only_legacy_projection_never_truncates():
    from push_kids.knowledge.content_contracts import Point
    from push_kids.knowledge.content_templates import content_parts
    from push_kids.knowledge.review_material_contracts import legacy_review_points
    from push_kids.platform.errors import ClientUpgradeRequiredError

    def project(n, **change):
        points = [
            Point.model_validate(
                dict(
                    code=f"p{i}", name="认读", rule="认读本字", support_group="g", source_ids=["s"]
                )
                | change
            )
            for i in range(n)
        ]
        (v,) = content_parts(
            validate_content(hanzi()), content_id="c", revision=1, source_ids={"s"}, points=points
        )
        return legacy_review_points(v)

    rules, points = project(12)
    assert len(rules) == len(points) == 12
    assert points[-1].rule_ids == (rules[-1].id,) == ("p11",)
    with pytest.raises(ClientUpgradeRequiredError):
        project(13)
    for change in ({"name": "字" * 101}, {"code": "c" * 37}):
        with pytest.raises(ClientUpgradeRequiredError):
            project(1, **change)


def test_revalidate_nested_arrays_before_using_frozen_values():
    value = validate_content(hanzi())
    value.observed_actions.extend(["认读"] * 20)
    with pytest.raises(ValueError):
        validate_content(value)


def test_stored_summary_requires_a_separately_checked_source():
    from push_kids.knowledge.content_templates import read_content_view

    raw = dict(
        content_id="c",
        content_revision=1,
        content=dict(kind="summary_only", summary="未核摘要"),
        observed_points=[],
        read_only=True,
        issue="unsupported_scope",
        part=1,
        part_count=1,
        unknown_fields=[],
        unasked_fields=[],
    )
    assert read_content_view(raw).content.summary is None
    assert read_content_view(raw, safe_summary="已核").content.summary == "已核"


def test_remote_point_cannot_be_stored_then_rejected_on_read():
    from push_kids.knowledge.content_contracts import Point
    from push_kids.knowledge.content_templates import content_parts

    point = Point(
        code="read", name="认读", rule="认字", support_group="g", source_ids=["s"]
    ).model_copy(update={"rule": "ftp://invalid"})
    with pytest.raises(ValueError):
        content_parts(
            validate_content(hanzi()), content_id="c", revision=1, source_ids={"s"}, points=[point]
        )


@pytest.mark.parametrize(
    "changes",
    [
        dict(action="改成复数", goal="把apple改成复数"),
        dict(boundary="名词复数"),
        dict(conditions=["plural form"]),
        dict(object="pineapple"),
        dict(action="造句", goal="用apple造句"),
        dict(action="朗读例句", goal="朗读例句I eat an apple（苹果）"),
    ],
)
def test_word_key_cannot_label_another_task(changes):
    task = target("word", **(dict(object="apple", action="理解词义") | changes))
    assert key("英语", word(sense="苹果"), target=task) is None


def test_word_support_requires_direct_same_task_and_verified_sense():
    from push_kids.knowledge.content_templates import word_target_supported

    value = validate_content(word(sense="苹果"))
    task = target("word", object="apple", action="学习词义", goal="学习词义apple苹果")
    assert word_target_supported(value, task, ["学习词义apple苹果"])
    assert key("英语", word(sense="苹果"), target=task) == key("英语", word(sense="苹果"))
    for quotes in (
        [],
        ["读出apple"],
        ["学习词义pineapple苹果"],
        ["学习词义apple梨"],
        ["学习词义apple", "苹果"],
        ["把apple改成复数"],
        ["学习词义apple苹果", "把apple改成复数"],
        ["用apple（苹果）造句"],
        ["I eat an apple. 我吃一个苹果。"],
    ):
        assert not word_target_supported(value, task, quotes)
    alternate = task.model_copy(update={"action": "拼写", "goal": "拼写apple（苹果）"})
    assert word_target_supported(value, alternate, [alternate.goal])
    assert not word_target_supported(value, alternate, [task.goal])
    chinese = validate_content(word(lemma="春风", sense="春天的风", language="zh"))
    chinese_task = target("word", object="春风", action="解释", goal="解释春风：春天的风")
    assert word_target_supported(chinese, chinese_task, [chinese_task.goal])


def test_point_comparison_preserves_each_registered_support_edge():
    from push_kids.knowledge.content_contracts import Point
    from push_kids.knowledge.content_templates import same_observed_points

    a = Point(code="p0", support_group="g0", name="认", rule="认字", source_ids=["s1", "s2"])
    b = Point(code="p1", support_group="g1", name="写", rule="写字", source_ids=["s3"])
    assert same_observed_points([], [])
    assert same_observed_points([a, b], [b, a.model_copy(update={"source_ids": ["s2", "s1"]})])
    assert a.source_ids == ["s1", "s2"]
    for changes in (
        dict(name="写"),
        dict(rule="写字"),
        dict(support_group="g1"),
        dict(code="p2"),
        dict(source_ids=["s1"]),
        dict(source_ids=["s1", "s1", "s2"]),
        dict(source_ids=[]),
    ):
        assert not same_observed_points([a, b], [a.model_copy(update=changes), b])
    assert not same_observed_points([a, a], [a, a])
    assert not same_observed_points([a, b], [a])
    assert not same_observed_points(
        [a, b],
        [
            a.model_copy(update={"source_ids": b.source_ids}),
            b.model_copy(update={"source_ids": a.source_ids}),
        ],
    )
    second_group = a.model_copy(update={"support_group": "g2", "source_ids": ["s3"]})
    assert same_observed_points([a, second_group], [second_group, a])


@pytest.mark.parametrize(
    "expr", ["a<b，c>d", "a<b>c", "a < b，c > d", "甲<乙，丙>丁", "甲<乙\n丙>丁"]
)
def test_content_reassembly_preserves_literal_inequalities(expr):
    from push_kids.knowledge.content_contracts import Math
    from push_kids.knowledge.content_templates import content_parts, read_content_view

    payload = math("大小关系", [expr])
    typed = Math.model_validate(payload)
    (part,) = content_parts(typed, content_id="c", revision=2, source_ids=["s"])
    assert read_content_view(part.model_dump()).content.conditions == [expr]


@pytest.mark.parametrize(
    "unsafe",
    [
        "前\x85后",
        "前\x9f后",
        "x<b>bold",
        "text<b>c",
        "a<b 且 c>d <img src=x>",
        "<script>alert(1)</script>",
        "<img src=x>",
        "ftp://invalid",
        "//example.test",
    ],
)
def test_content_read_write_and_dto_reject_the_same_unsafe_text(unsafe):
    from push_kids.knowledge.content_contracts import Math
    from push_kids.knowledge.content_templates import content_parts, read_content_view

    clean = validate_content(math("大小关系", ["a<b"]))
    (v,) = content_parts(clean, content_id="c", revision=1, source_ids=["s"])
    for payload in (math("大小关系", [unsafe]), math("大小关系", [], representation=unsafe)):
        with pytest.raises(ValueError):
            validate_content(payload)
        with pytest.raises(ValueError):
            read_content_view(v.model_dump() | {"content": payload})
        with pytest.raises(ValueError):
            Math.model_validate(payload)


def test_complete_template_requires_every_original_part_and_consistent_metadata():
    from push_kids.knowledge.content_templates import content_parts, reassemble_content

    lines = [dict(line_no=i, text="春" * 300, source_ids=["s"]) for i in range(1, 81)]
    value = validate_content(poem(lines=lines))
    args = dict(content_id="c", revision=1, source_ids=["s"])
    parts = content_parts(value, **args)
    first, last = parts
    assert reassemble_content(parts) == value
    single = validate_content(hanzi())
    assert reassemble_content(content_parts(single, **args)) == single
    for invalid in ([], [last], [first], [last, first], [first, first], [first] * 81):
        with pytest.raises(ValueError):
            reassemble_content(invalid)
    for changes in (
        dict(content_id="other"),
        dict(content_revision=2),
        dict(part_count=3),
        dict(read_only=True),
        dict(issue="unreadable"),
        dict(unknown_fields=["excerpt"]),
        dict(content=last.content.model_copy(update={"author": "乙"})),
        dict(content=last.content.model_copy(update={"lines": []})),
        dict(content=last.content.model_copy(update={"lines": last.content.lines[1:]})),
    ):
        with pytest.raises(ValueError):
            reassemble_content([first, last.model_copy(update=changes)])
    with pytest.raises(ValueError):
        reassemble_content([first.model_copy(update={"read_only": True}), last])
    with pytest.raises(ValueError):
        reassemble_content(
            [
                content_parts(single, **args)[0].model_copy(update={"part_count": 2}),
                content_parts(single, **args)[0].model_copy(update={"part": 2, "part_count": 2}),
            ]
        )


@pytest.mark.parametrize(
    "action, goal",
    [
        ("朗读", "朗读例句I eat an apple. 我吃一个苹果"),
        ("判断", "判断apple（苹果）前a/an"),
        ("改", "把apple（苹果）改名词单数"),
        ("Read", "Read I eat an apple. 我吃一个苹果"),
        ("选择", "选择apple（苹果）的冠词"),
        ("学习", "学习句子 I eat an apple. 我吃一个苹果"),
        ("认识", "认识apple的词义梨，pear的词义苹果"),
    ],
)
def test_incidental_word_is_not_a_sense_task(action, goal):
    from push_kids.knowledge.content_templates import word_target_supported

    value = validate_content(word(sense="苹果"))
    proposal = target("word", object="apple", action=action, goal=goal)
    assert not word_target_supported(value, proposal, [goal])
    assert semantic_key("英语", value, target=proposal) is None


def test_registered_character_and_work_require_actual_object():
    read = target("hanzi", object="清", action="认读", goal="认读清")
    assert key("语文", hanzi(), target=read) == key("语文", hanzi())
    assert key("语文", hanzi("晴"), target=read) is None
    recite = target("poem", object="春晓", action="背诵", goal="背诵《春晓》")
    assert key("语文", poem(), target=recite) is None
    assert key("语文", poem(title="春晓"), target=recite) == key("语文", poem(title="春晓"))


def test_registered_sentence_must_match_the_requested_function():
    request = target(
        "sentence", object="Can I", action="请求许可", goal="用Can I请求许可", conditions=["原形"]
    )
    assert key("英语", sentence(), target=request) is None
    permission = sentence(
        function="请求许可", canonical_pattern="Can I + V?", sentence=None, segments=[]
    )
    assert key("英语", permission, target=request) == key("英语", permission)
    contradictory = permission | {"canonical_pattern": "I can + V."}
    assert key("英语", contradictory, target=request) is None
    chinese = target(
        "sentence",
        object="词语",
        action="排列",
        goal="按语序排列词语组成通顺的句子",
        conditions=["按语序"],
    )
    expand = sentence(
        language="zh",
        function="扩句",
        canonical_pattern="主语+修饰语",
        sentence=None,
        segments=[],
        conditions=["按语序"],
    )
    assert key("语文", expand, target=chinese) is None


def test_registered_math_must_match_problem_and_constraints():
    task = target(
        "math", object="甲乙", action="求解", conditions=["相向"], goal="求解甲乙相向相遇"
    )
    assert key("数学", math("相遇", ["相向"]), target=task)
    assert key("数学", math("追及", ["同向"]), target=task) is None
    assert key("数学", math("追及", ["相向"]), target=task) is None
    assert key("数学", math("相遇", ["相向", "延迟出发"]), target=task) is None


def test_direct_task_requires_one_verified_quote_in_each_question():
    from push_kids.knowledge.content_templates import target_matches_content, target_supported

    for value, obj, action, conditions, goal in [
        (hanzi(), "清", "认读", [], "认读清"),
        (word(sense="苹果"), "apple", "认识", [], "认识apple的词义苹果"),
        (poem(lines=[], excerpt=None), "春日小诗", "背诵", [], "背诵《春日小诗》"),
        (sentence(), "I can", "表达能力", ["原形"], "用I can加动词原形表达能力"),
        (
            math("相遇", ["相向"], relations=["相向相遇"]),
            "甲乙",
            "求解",
            ["相向"],
            "求解甲乙相向相遇",
        ),
    ]:
        typed = validate_content(value)
        proposal = target(typed.kind, object=obj, action=action, conditions=conditions, goal=goal)
        assert target_matches_content(typed, proposal)
        assert target_supported(typed, proposal, [goal])
        assert not target_supported(typed, proposal, [])
        assert not target_supported(typed, proposal, [obj, action, *conditions])
        assert not target_supported(typed, proposal, ["非本题" + goal])
        assert not target_supported(typed, proposal, [goal] * 21)


@pytest.mark.parametrize(
    "expr", ["a < b 且 c > d", "5 < x ≤ 9，y > 3", "AB<CD and EF>GH", "1<x and x=2", "a<b and c=2"]
)
def test_read_preserves_comparisons_separated_by_words(expr):
    from push_kids.knowledge.content_templates import content_parts, read_content_view

    value = validate_content(math("比较", [expr]))
    (part,) = content_parts(value, content_id="c", revision=1, source_ids=["s"])
    assert read_content_view(part.model_dump()).content.conditions == [expr]


def test_poem_body_conflict_is_separate_from_identity_and_excerpt_range():
    from push_kids.knowledge.content_templates import compatible_poem_texts

    def version(*words, excerpt=False, source="s", **changes):
        lines = [dict(line_no=i, text=text, source_ids=[source]) for i, text in enumerate(words, 1)]
        return validate_content(poem(lines=lines, excerpt=excerpt, **changes))

    full = version("青", "白", "黄")
    variant = version("红", "白", "黄")
    assert semantic_key("语文", full) == semantic_key("语文", variant)
    assert not compatible_poem_texts([full, variant])
    assert not compatible_poem_texts([variant, full])
    assert not compatible_poem_texts([full, version("青", "白")])
    assert not compatible_poem_texts([full, version("青", "黄", excerpt=True)])
    assert not compatible_poem_texts([full, version("青", "白", "黄", text_version="乙本")])
    assert compatible_poem_texts([full, version("青", "白", "黄", source="other")])
    assert compatible_poem_texts([full, version("白", "黄", excerpt=True)])
    assert compatible_poem_texts([version(excerpt=None), full])
    assert compatible_poem_texts([version("黄", excerpt=True), version("白", excerpt=True)])
    assert not compatible_poem_texts([])
    assert not compatible_poem_texts([full] * 401)


@pytest.mark.parametrize(
    "action, goal, supported",
    [
        ("认读", "认读apple（苹果）", True),
        ("释义", "apple的释义是苹果", True),
        ("听写", "听写单词apple（苹果）", True),
        ("解释", "解释apple的词义：苹果", True),
        ("拼写", "拼写apple（苹果）", True),
        ("听写", "不要求听写apple（苹果）", False),
        ("释义", "apple的释义不是苹果", False),
        ("朗读", "朗读apple（苹果）后判断冠词", False),
        ("读出", "读出apple", False),
        ("判断", "判断apple（苹果）的前一个词", False),
        ("认读", "认读pineapple（苹果）", False),
        ("解释", "解释apple的词义：苹果，接着修改句子", False),
    ],
)
def test_word_task_intent_matrix(action, goal, supported):
    from push_kids.knowledge.content_templates import target_supported

    value = validate_content(word(sense="苹果"))
    proposal = target("word", object="apple", action=action, goal=goal)
    assert target_supported(value, proposal, [goal]) is supported
    assert (semantic_key("英语", value, target=proposal) is not None) is supported


def test_incompatible_conditions_or_negation_do_not_bind_the_object():
    from push_kids.knowledge.content_templates import target_supported

    for values, proposal in [
        (hanzi(), target("hanzi", object="清", action="认读", goal="不要求认读清")),
        (poem(), target("poem", object="春日小诗", action="背诵", goal="不要背诵春日小诗")),
        (
            sentence(),
            target(
                "sentence",
                object="I can",
                action="表达能力",
                goal="不用I can表达能力",
                conditions=["原形"],
            ),
        ),
        (
            math("相遇", ["相向"]),
            target(
                "math", object="甲乙", action="求解", goal="求解甲乙相向追及", conditions=["相向"]
            ),
        ),
    ]:
        assert not target_supported(validate_content(values), proposal, [proposal.goal])


def test_named_scope_in_poem_sentence_and_math_cannot_drift():
    from push_kids.knowledge.content_templates import target_supported

    poem_value = validate_content(poem(title="春晓", lines=[], excerpt=None))
    for action, goal in (("补写", "补写《春晓》的第三句"), ("默写", "默写《春晓》前两句")):
        task = target("poem", object="春晓", action=action, goal=goal)
        assert target_supported(poem_value, task, [goal])
        assert semantic_key("语文", poem_value, target=task) == semantic_key("语文", poem_value)
    request = target("sentence", object="Can I", action="请求许可", goal="用Can I请求许可")
    may = sentence(
        function="请求许可",
        canonical_pattern="May I + V?",
        sentence=None,
        segments=[],
        conditions=[],
    )
    assert key("英语", may, target=request) is None
    task = target("math", object="线段", action="数", conditions=["共线"], goal="共线时数线段")
    count = math(
        "数线段",
        ["共线"],
        objects=["线段"],
        representation="图示",
        visible_edges=["AB"],
        diagram_source_ids=["s"],
    )
    assert key("数学", count, target=task)
    assert key("数学", count | {"objects": ["三角形"]}, target=task) is None


@pytest.mark.parametrize(
    "lemma,sense,action,goal,ok",
    [
        ("I eat an apple", "我吃一个苹果", "朗读", "朗读I eat an apple（我吃一个苹果）", False),
        ("I eat an apple", "我吃一个苹果", "认读", "认读I eat an apple（我吃一个苹果）", False),
        ("apple", "不是苹果", "释义", "apple的释义不是苹果", False),
        ("apple", "不是苹果", "解释", "解释apple的词义不是苹果", False),
        ("apple", "苹果", "释义", "apple的释义是苹果", True),
        ("apple", "是苹果", "释义", "apple的释义是苹果", False),
        ("apple", "苹果", "学习", "学习词义apple苹果", True),
        ("apple", "苹果", "拼写", "拼写apple（苹果）", True),
        ("ice cream", "冰淇淋", "认读", "认读词组ice cream（冰淇淋）", True),
        ("unhappy", "不快乐", "认读", "认读unhappy（不快乐）", True),
    ],
)
def test_source_defines_lexical_boundary_and_predicate(lemma, sense, action, goal, ok):
    from push_kids.knowledge.content_templates import target_supported

    content = validate_content(word(lemma=lemma, sense=sense))
    task = target("word", object=lemma, action=action, goal=goal)
    assert (semantic_key("英语", content, target=task) is not None) == ok
    assert target_supported(content, task, {"s": ("q", goal)}) == ok


@pytest.mark.parametrize(
    "obj,action,goal,ok",
    [
        ("第一章", "学习", "学习第一章", False),
        ("第二单元", "掌握", "掌握第二单元", False),
        ("春晓", "背诵", "背诵古诗春晓", False),
        ("春晓", "背诵", "背诵《春晓》", False),
        ("清", "认读", "认读清", False),
        ("谚语", "理解", "理解谚语一分耕耘一分收获", True),
        ("课文句段", "排序", "将课文句段按时间排序", True),
        ("课文", "排序", "将课文句段按时间排序", False),
    ],
)
def test_other_atomic_task_is_not_a_fallback(obj, action, goal, ok):
    from push_kids.knowledge.content_templates import target_supported

    value = validate_content(
        dict(
            kind="general",
            template_version=1,
            title=obj,
            goal=goal,
            boundary="指定范围",
            rule=None,
            examples=[],
        )
    )
    task = target("general", object=obj, action=action, goal=goal)
    assert (semantic_key("语文", value, target=task) is not None) == ok
    assert target_supported(value, task, {"s": ("q", goal)}) == ok


@pytest.mark.parametrize(
    "direction,family,relation,ok",
    [
        ("相向", "相遇", "同向追及", False),
        ("相向", "相遇", "相向相遇", True),
        ("同向", "追及", "相向相遇", False),
        ("同向", "追及", "同向追及", True),
        ("相向", "相遇", "匀速", False),
    ],
)
def test_math_relation_needs_its_own_support(direction, family, relation, ok):
    from push_kids.knowledge.content_templates import target_supported

    goal = f"求解甲乙{direction}{family}"
    task = target("math", object="甲乙", action="求解", conditions=[direction], goal=goal)
    content = validate_content(math(family, [direction], relations=[relation]))
    assert target_supported(content, task, [goal]) == ok
    assert target_supported(content, task, {"s": ("q", goal)}) == ok
    if relation != "匀速":
        assert (semantic_key("数学", content, target=task) is not None) == ok


def test_each_question_requires_its_own_original_task():
    from push_kids.knowledge.content_templates import target_supported

    goal = "认读apple（苹果）"
    task = target(
        "word",
        object="apple",
        action="认读",
        goal=goal,
        source_ids=["s", "t"],
        question_ids=["q", "r"],
    )
    value = validate_content(word(sense="苹果"))
    assert target_supported(value, task, {"s": ("q", goal), "t": ("r", goal)})
    for bad in [
        {"s": ("q", goal)},
        {"s": ("q", goal), "t": ("q", goal)},
        {"s": ("q", goal), "t": ("r", "朗读例句")},
        {"s": ("q", goal), "z": ("r", goal)},
        {"s": ("q", goal), "t": ("r", None)},
        {"s": ("q", goal), "t": ("r",)},
    ]:
        assert not target_supported(value, task, bad)


def test_poem_title_is_not_a_body_reference():
    from push_kids.knowledge.content_templates import target_supported

    goal = "背诵《合成诗》"
    task = target("poem", object="合成诗", action="背诵", goal=goal)
    title = validate_content(poem(title="合成诗", lines=[], excerpt=None))
    false_line = validate_content(
        poem(title="合成诗", lines=[dict(line_no=1, text="此行从未在引文出现", source_ids=["s"])])
    )
    assert semantic_key("语文", title) == semantic_key("语文", false_line)
    assert not target_supported(false_line, task, [goal])
    assert not target_supported(false_line, task, {"s": ("q", goal)})
    assert target_supported(title, task, {"s": ("q", goal)})


@pytest.mark.parametrize("excerpt", [False, True])
def test_poem_requires_real_line_spans_not_bag_of_quotes(excerpt):
    from push_kids.knowledge.content_templates import target_supported

    goal = "背诵《合成诗》"
    task = target("poem", object="合成诗", action="背诵", goal=goal, source_ids=["s", "a", "b"])
    first, last = "晨风吹过山岗", "晚霞映红河面"
    sources = {"s": ("q", goal), "a": ("q", first + "\n" + last), "b": ("q", goal)}

    def supported(*pairs):
        value = validate_content(
            poem(
                title="合成诗",
                excerpt=excerpt,
                lines=[
                    dict(line_no=i, text=text, source_ids=[sid])
                    for i, (sid, text) in enumerate(pairs, 1)
                ],
            )
        )
        return target_supported(value, task, sources)

    assert supported(("a", first), ("a", last))
    assert not supported(("a", first), ("a", "未出现的尾行"))
    assert not supported(("a", last), ("a", first))
    assert not supported(("a", first), ("a", first))
    assert not supported(("a", first), ("b", last))
    sources["a"] = ("q", first + "\n中间还有一行\n" + last)
    assert not supported(("a", first), ("a", last))
    sources["a"] = ("q", first)
    sources["b"] = ("q", last)
    assert not supported(("b", first), ("a", last))
    # Two source IDs alone do not prove cross-source order or adjacency.
    assert not supported(("a", first), ("b", last))
    sources["a"] = ("q", first + "\n" + last)
    sources["b"] = ("q", goal)
    assert supported(("a", last)) == excerpt


def test_diagram_facts_must_be_visible_at_diagram_source():
    from push_kids.knowledge.content_templates import target_supported

    condition = "以标记点为端点"
    goal = condition + "数线段"
    value = validate_content(
        math(
            "数线段",
            [condition],
            objects=["线段"],
            relations=["共线"],
            diagram_source_ids=["d"],
            visible_edges=["AB"],
            representation="图示",
        )
    )
    task = target(
        "math", object="线段", action="数", goal=goal, conditions=[condition], source_ids=["s", "d"]
    )
    visible = "图示 A──B（线段AB），A、B共线。"
    assert target_supported(value, task, {"s": ("q", goal), "d": ("q", visible)})
    assert not target_supported(value, task, {"s": ("q", visible), "d": ("q", goal)})
    assert not target_supported(
        value, task, {"s": ("q", goal), "d": ("q", "图示 A──C（线段AC），A、C共线。")}
    )
    assert not target_supported(value, task, [goal])


@pytest.mark.parametrize(
    "kind,action,obj,goal",
    [
        ("poem", "例句提到", "春晓", "例句提到《春晓》"),
        ("hanzi", "题目出现", "清", "题目出现清"),
    ],
)
def test_merely_mentioning_a_named_object_is_not_a_teaching_action(kind, action, obj, goal):
    from push_kids.knowledge.content_templates import target_supported

    value = validate_content(
        poem(title=obj, lines=[], excerpt=None) if kind == "poem" else hanzi(obj, action)
    )
    task = target(kind, object=obj, action=action, goal=goal)
    assert not target_supported(value, task, {"s": ("q", goal)})


@pytest.mark.parametrize(
    "note",
    [
        "不要数线段，只判断哪些点共线",
        "数三角形",
        "只把端点标出来",
    ],
)
def test_full_selected_context_cannot_override_the_task(note):
    from push_kids.knowledge.content_templates import target_supported

    condition = "以标记点为端点"
    goal = "图示 A──B（线段AB），A、B共线。以标记点为端点数线段"
    task = target(
        "math",
        object="线段",
        action="数",
        goal=goal,
        conditions=[condition],
        source_ids=["s", "note"],
    )
    value = validate_content(
        math(
            "数线段",
            [condition],
            objects=["线段"],
            relations=["共线"],
            representation="图示",
            diagram_source_ids=["s"],
            visible_edges=["AB"],
        )
    )
    assert target_supported(value, task, {"s": ("q", goal), "note": ("q", goal)})
    assert not target_supported(value, task, {"s": ("q", goal), "note": ("q", note)})
    assert not target_supported(value, task, {"note": ("q", note), "s": ("q", goal)})


def test_caption_alone_cannot_prove_the_geometry_of_an_unverified_figure():
    from push_kids.knowledge.content_templates import target_supported

    condition = "以标记点为端点"
    goal = condition + "数线段"
    task = target(
        "math", object="线段", action="数", goal=goal, conditions=[condition], source_ids=["s", "d"]
    )
    data = math(
        "数线段",
        [condition],
        objects=["线段"],
        relations=["共线"],
        representation="图示",
        diagram_source_ids=["d"],
        visible_edges=["AB"],
    )
    sources = {"s": ("q", goal), "d": ("q", "图一")}
    assert not target_supported(validate_content(data), task, sources)
    sources["d"] = ("q", "图示 A──B（线段AB），A、B共线。")
    assert target_supported(validate_content(data), task, sources)
    for change in (
        {"unknown_edges": ["BC"]},
        {"diagram_source_ids": ["missing"]},
        {"visible_edges": []},
    ):
        assert not target_supported(validate_content(data | change), task, sources)


def test_extra_instruction_is_not_a_second_body_or_a_named_object():
    from push_kids.knowledge.content_templates import target_supported

    for content, action, obj, goal, other in [
        (poem(title="春晓", lines=[], excerpt=None), "背诵", "春晓", "背诵《春晓》", "只抄写题目"),
        (hanzi(), "认读", "清", "认读清", "只圈出相同的字"),
    ]:
        task = target(
            content["kind"], action=action, object=obj, goal=goal, source_ids=["s", "note"]
        )
        assert not target_supported(
            validate_content(content), task, {"s": ("q", goal), "note": ("q", other)}
        )


@pytest.mark.parametrize("action", ["认读", "书写"])
def test_two_supported_actions_are_not_a_conflict(action):
    from push_kids.knowledge.content_templates import target_supported

    task = target("hanzi", object="清", action=action, goal=action + "清", source_ids=["s", "t"])
    value = validate_content(hanzi("清", action))
    good = {"s": ("q", "认读清"), "t": ("q", "书写清")}
    assert target_supported(value, task, good)
    assert target_supported(value, task, dict(reversed(good.items())))
    assert not target_supported(value, task, good | {"t": ("q", "书写晴")})
    assert not target_supported(value, task, good | {"s": ("q", "不要认读清，只练习笔顺")})
    assert not target_supported(value, task, {"s": ("q", task.goal)})
    one = task.model_copy(update={"source_ids": ["s"], "goal": "认读并书写清"})
    assert target_supported(value, one, {"s": ("q", one.goal)})


@pytest.mark.parametrize(
    "change",
    [
        {"boundary": "https://example.invalid"},
        {"boundary": "数学\x85条件"},
        {"boundary": "x" * 301},
        {"revision": True},
        {"source_ids": ["s", "s"]},
        {"question_ids": ["q", "q"]},
    ],
)
def test_copied_target_must_still_satisfy_the_whole_dto(change):
    from push_kids.knowledge.content_templates import target_matches_content, target_supported

    value = validate_content(hanzi())
    task = target("hanzi", object="清", action="认读", goal="认读清", boundary="a < b 且 c > d")
    sources = {"s": ("q", task.goal)}
    assert semantic_key("语文", value, target=task)
    assert target_supported(value, task, sources)
    altered = task.model_copy(update=change)
    with pytest.raises(ValueError):
        TargetProposal.model_validate(altered.model_dump())
    assert semantic_key("语文", value, target=altered) is None
    assert not target_supported(value, altered, sources)
    assert not target_matches_content(value, altered)


@pytest.mark.parametrize("kind", ["math", "poem"])
def test_no_question_borrows_another_questions_supporting_material(kind):
    from push_kids.knowledge.content_templates import target_supported

    if kind == "math":
        body = "图示 A──B（线段AB），A、B共线。"
        goal = "以标记点为端点数线段"
        values = math(
            "数线段",
            ["以标记点为端点"],
            objects=["线段"],
            relations=["共线"],
            representation="图示",
            diagram_source_ids=["s"],
            visible_edges=["AB"],
        )
        task = target("math", object="线段", action="数", goal=goal, conditions=["以标记点为端点"])
    else:
        body = "晨风吹过山岗"
        goal = "背诵《合成诗》"
        values = poem(title="合成诗", lines=[dict(line_no=1, text=body, source_ids=["s"])])
        task = target("poem", object="合成诗", action="背诵", goal=goal)
    sources = {"s": ("q1", body), "a": ("q1", goal), "b": ("q2", goal)}
    task = task.model_copy(update={"question_ids": ["q1", "q2"], "source_ids": list(sources)})
    assert not target_supported(validate_content(values), task, sources)
    sources["t"] = ("q2", body)
    task = task.model_copy(update={"source_ids": list(sources)})
    if kind == "math":
        values["diagram_source_ids"] = ["s", "t"]
    else:
        values["lines"][0]["source_ids"] = ["s", "t"]
    assert target_supported(validate_content(values), task, sources)
    sources["t"] = ("q2", "无关内容")
    assert not target_supported(validate_content(values), task, sources)
