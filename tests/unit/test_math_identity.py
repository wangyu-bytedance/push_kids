import pytest
from push_kids.knowledge.identity import canonical_identity_key
from push_kids.knowledge.math_identity import resolve_standard_math


def resolve(name, evidence, focus="", subject="数学", point_code="MA-S1-NA-01.1"):
    return resolve_standard_math(
        point_code=point_code, subject=subject, name=name, focus=focus, evidence=evidence
    )


@pytest.mark.parametrize(
    "evidence",
    [
        "17○12，在圆圈里填大于、小于或等于号。",
        "第21题：17○12，在圆圈里填大于、小于或等于号。",
        "23：12○17",
        "在13和18之间填大于、小于或等于符号。",
        "8（ ）8，填 >、< 或 =。",
    ],
)
def test_comparison_examples_use_one_specific_registered_identity(evidence):
    result = resolve("20以内数的大小比较", evidence, "比较20以内两个整数的大小，填入符号")
    assert result is not None
    assert result.name == "20以内整数符号比较"
    assert result.structured_identity == {
        "method_code": "integer-comparison",
        "number_domain": "integer-0-20",
    }
    second = resolve(result.name, "5○3，填大于、小于或等于号")
    assert second is not None
    assert canonical_identity_key(result) == canonical_identity_key(second)


@pytest.mark.parametrize(
    "evidence", ["36的十位是__，个位是__。", "18里面的十位数字是（ ），个位数字是（ ）。"]
)
def test_place_value_uses_different_identity_under_same_standard_point(evidence):
    result = resolve("100以内数的数位认识", evidence, "识别两位数中十位和个位上的数字")
    comparison = resolve("数的大小比较", "17○12，填比较符号")
    assert result is not None and comparison is not None
    assert result.name == "两位数十位和个位辨认"
    assert result.structured_identity == {
        "method_code": "decimal-place",
        "number_domain": "integer-10-99",
    }
    assert canonical_identity_key(result) != canonical_identity_key(comparison)


def test_ordinal_position_needs_visible_sequence_direction_and_position():
    goal = "数列中按方向确定序数位置"
    evidence = "1、3、5、7、9，从右边数，第3个数是（ ）。"
    resolved = resolve(goal, evidence)
    assert resolved and resolved.code == "directional-ordinal"
    assert resolve(resolved.name, evidence) == resolved
    assert not resolve(goal, "从左边数，第3个数是（ ）。")
    assert not resolve(goal, "1、3、5、7、9，第3个数是（ ）。")
    assert not resolve(goal, evidence + "并求和")
    assert not resolve(goal, "从右往左数一数，有1、3、5、7、9。")
    assert not resolve("数位认识", "36的个位与十位之和是（ ）。")
    assert not resolve("比较大小", "17○12，按从小到大排列。")
    assert not resolve(goal, "第2题：从左边数一数图上的1、3、5、7、9。")
    assert not resolve("数位认识", "36的十位和个位上各是什么数字，17○12。")
    assert not resolve("比较大小", "21○17：填入符号。")


@pytest.mark.parametrize(
    "name,evidence,focus,subject,code",
    [
        ("20以内数的大小比较", "本页学习数的大小比较", "", "数学", "MA-S1-NA-01.1"),
        ("20以内数的大小比较", "17○12，填符号", "", "语文", "MA-S1-NA-01.1"),
        ("20以内数的大小比较", "17○12，填符号", "", "数学", "MA-S1-NA-01.2"),
        ("20以内数的大小比较", "17○12，填符号", "", "数学", "MA-S1-NA-01.1.fake"),
        ("20以内数的大小比较", "17○?，填符号，右边无法辨认", "", "数学", "MA-S1-NA-01.1"),
        ("20以内数的大小比较", "17○12；33○22", "", "数学", "MA-S1-NA-01.1"),
        ("20以内数的大小比较", "17+1○12，填符号", "", "数学", "MA-S1-NA-01.1"),
        ("20以内数的大小比较", "17加上1○12，填符号", "", "数学", "MA-S1-NA-01.1"),
        ("20以内数的大小比较", "17○12；比较加上1后的结果", "", "数学", "MA-S1-NA-01.1"),
        ("20以内数的大小比较", "1.7○1.2，填符号", "", "数学", "MA-S1-NA-01.1"),
        ("20以内数的大小比较", "-17○12，填符号", "", "数学", "MA-S1-NA-01.1"),
        ("分数大小比较", "1/2○1/3", "", "数学", "MA-S1-NA-01.1"),
        ("数的大小比较", "17○12，填符号", "按数的顺序排列", "数学", "MA-S1-NA-01.1"),
        ("数位认识", "17○12，填符号", "识别十位和个位", "数学", "MA-S1-NA-01.1"),
        ("比较大小", "36的十位是__，个位是__", "", "数学", "MA-S1-NA-01.1"),
        ("数位认识", "十位和个位", "", "数学", "MA-S1-NA-01.1"),
        ("数位认识", "136的百位是__，十位是__，个位是__", "", "数学", "MA-S1-NA-01.1"),
        ("数位认识", "36的十位是__，个位是__；36+12", "", "数学", "MA-S1-NA-01.1"),
        ("数位认识", "36的十位是__，个位是__，另一区域无法辨认", "", "数学", "MA-S1-NA-01.1"),
        ("数位认识", "36的十位是__，个位是__", "进位加法", "数学", "MA-S1-NA-01.1"),
    ],
)
def test_unsupported_or_ambiguous_objectives_have_no_identity(name, evidence, focus, subject, code):
    assert resolve(name, evidence, focus, subject, code) is None


def test_photo_confirmation_requires_server_key_and_rechecks_each_image_fragment(app, child):
    from types import SimpleNamespace

    from push_kids.knowledge.catalog_contracts import KnowledgeScope
    from push_kids.knowledge.catalog_repository import resolve_proposal_points, verify_resolution
    from push_kids.persistence.models import Subject

    definition = resolve("20以内数的大小比较", "12 ○ 17")
    assert definition is not None
    key = canonical_identity_key(definition)
    point = SimpleNamespace(
        name=definition.name,
        category="数学",
        direct_evidence=[SimpleNamespace(source="image", image_index=1, detail="12 ○ 17")],
    )
    with app.state.database.session_factory() as db:
        subject = Subject(
            family_id="family-test-a", child_id=child["id"], name="数学", kind="learning"
        )
        db.add(subject)
        db.flush()
        scope = KnowledgeScope(
            family_id="family-test-a",
            child_id=child["id"],
            subject_id=subject.id,
            subject_name="数学",
        )
        assert not resolve_proposal_points(db, scope, [point], "").ready
        result = resolve_proposal_points(db, scope, [point], "", photo_identity_key=key)
        assert len(result.ready) == 1 and result.ready[0].identity_key == key
        verify_resolution(db, scope, result.ready[0])
        assert not resolve_proposal_points(
            db, scope, [point], "", photo_identity_key="cn:" + "0" * 64
        ).ready
        point.name = "数位认识"
        assert not resolve_proposal_points(db, scope, [point], "", photo_identity_key=key).ready
        point.name = definition.name
        point.direct_evidence.append(SimpleNamespace(source="image", image_index=2, detail="8 + 7"))
        assert not resolve_proposal_points(db, scope, [point], "", photo_identity_key=key).ready
        point.direct_evidence = [
            SimpleNamespace(source="parent_text", image_index=None, detail="12 ○ 17")
        ]
        assert not resolve_proposal_points(
            db, scope, [point], "12 ○ 17", photo_identity_key=key
        ).ready
