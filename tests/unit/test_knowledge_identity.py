from push_kids.knowledge.catalog_contracts import EvidenceFragment, IdentityTarget, KnowledgeScope
from push_kids.knowledge.identity import resolve_targets


def scope(subject="数学"):
    return KnowledgeScope(
        family_id="a", child_id="child", subject_id="subject", subject_name=subject
    )


def target(kind, identity, detail, index=0):
    return IdentityTarget(
        kind=kind,
        structured_identity=identity,
        evidence=(EvidenceFragment(key="f1", source="parent_text", detail=detail),),
        source_index=index,
    )


def test_number_examples_share_method_identity_without_absorbing_place_value():
    six = resolve_targets(
        scope(), (target("math", {"method_code": "number-parts"}, "学习了6的分与合"),)
    )
    seven = resolve_targets(
        scope(), (target("math", {"method_code": "number-parts"}, "学习了7的分与合"),)
    )
    assert len(six.ready) == len(seven.ready) == 1
    assert six.ready[0].identity_key == seven.ready[0].identity_key
    place = resolve_targets(
        scope(), (target("math", {"method_code": "number-parts"}, "数位分解：36是3个十和6个一"),)
    )
    assert not place.ready


def test_characters_have_separate_object_identities():
    batch = resolve_targets(
        scope("语文"),
        tuple(
            target("hanzi", {"character": char}, f"认读汉字{char}", i)
            for i, char in enumerate("清晴情清")
        ),
    )
    assert len(batch.ready) == 4
    assert len({t.identity_key for t in batch.ready}) == 3
    assert all(t.points[0].code == "recognize" for t in batch.ready)


def test_lemma_sense_and_capitalized_proper_name_do_not_collapse():
    base = resolve_targets(
        scope("英语"),
        (target("word", {"lemma": "apple", "sense": "fruit"}, "学习单词apple，苹果"),),
    )
    assert len(base.ready) == 1
    plural = resolve_targets(
        scope("英语"), (target("word", {"lemma": "apples", "sense": "fruit"}, "学习单词apples"),)
    )
    proper = resolve_targets(
        scope("英语"), (target("word", {"lemma": "Apple", "sense": "company"}, "学习专名Apple"),)
    )
    assert not plural.ready and not proper.ready


def test_sentence_frames_use_registered_structure_and_evidence():
    swim = resolve_targets(
        scope("英语"),
        (target("sentence", {"frame_code": "can-ability-statement"}, "学习句式I can swim"),),
    )
    run = resolve_targets(
        scope("英语"),
        (target("sentence", {"frame_code": "can-ability-statement"}, "学习句式I can run"),),
    )
    permission = resolve_targets(
        scope("英语"),
        (target("sentence", {"frame_code": "can-permission-question"}, "学习句式Can I go"),),
    )
    assert swim.ready[0].identity_key == run.ready[0].identity_key
    assert permission.ready[0].identity_key != run.ready[0].identity_key


def test_general_reference_cannot_support_unrelated_fraction_operation():
    batch = resolve_targets(
        scope(),
        (
            target(
                "math",
                {"method_code": "fraction-multiply"},
                "能够用直观图形表示分数，比较两个分数的大小。",
            ),
        ),
    )
    assert not batch.ready
    assert batch.unresolved[0].reason == "unregistered_identity"
