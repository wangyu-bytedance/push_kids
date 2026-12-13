"""EDU-01 synthetic material. No live provider or private input."""

from datetime import UTC, datetime
from hashlib import sha256

import pytest
from PIL import Image
from push_kids.agent_processing.question_extraction import (
    QuestionLocator,
    question_key,
    question_shards,
    snapshot_page,
    target_shards,
)
from push_kids.agent_processing.question_validation import (
    legacy_region,
    rejected_keys,
    uploaded_region,
)
from push_kids.material_analysis.contracts import (
    ActorScope,
    InputBinding,
    LocateBinding,
    PageImage,
    SourceSnapshot,
    StageBinding,
)


def test_target_atom_fifth_starts_its_own_shard():
    assert list(target_shards([[1, 2, 3, 4, 5], [6]])) == [[1, 2, 3, 4], [5, 6]]


def test_target_cap_is_before_deduplication():
    iterator = target_shards([[1, 1, 1, 1]] * 100 + [[1]])
    assert [len(next(iterator)) for _ in range(20)] == [20] * 20
    with pytest.raises(ValueError, match="needs_split"):
        next(iterator)


def test_target_boundaries_preserve_order():
    assert list(target_shards([[i] for i in range(21)])) == [list(range(20)), [20]]


def binding():
    now = datetime.now(UTC)
    return InputBinding(
        batch_id="batch",
        revision=1,
        actor=ActorScope(family_id="family", child_id="child", actor_id="local"),
        proposal_revision=0,
        occurred_at=now,
        created_at=now,
        kind="learning",
        authorization="manual_confirm",
        digest="a" * 64,
    )


def snapshot(index):
    return SourceSnapshot(
        batch_id="batch",
        revision=1,
        page=PageImage(
            media_id=f"media-{index}",
            page_ordinal=index,
            width=1200,
            height=800,
            transform_version=1,
            page_revision=1,
        ),
        content_digest="a" * 64,
        decoded_digest="b" * 64,
        rotation=0,
        crop=None,
        transform_origin="uploaded",
        mirror_before_rotation=False,
    )


def locator(n=2):
    return QuestionLocator(
        binding(),
        LocateBinding(
            batch_id="batch",
            revision=1,
            skill="identify-knowledge",
            stage="locate",
            schema_version="edu.2",
            prompt_sha="1" * 64,
            schema_sha="2" * 64,
            shard=1,
            page_keys=["text-1"] + [f"image-{i + 1}" for i in range(n)],
            selection_digest="3" * 64,
        ),
        [snapshot(i + 1) for i in range(n)],
        "🪴读字",
        selection_digest="3" * 64,
        subjects={"数学": "math"},
    )


def locate(adapter, i, parent=None):
    return adapter.locate(
        order=i,
        locator="1",
        statement="图中有几个点",
        subject="数学",
        status="readable",
        parent=parent,
        fragments=[
            dict(
                page_key=f"image-{1 if i == 1 else 2}",
                role="stem",
                quote="图中有几个点",
                region=[0, 0, 500, 125],
            ),
            dict(page_key="image-1", role="answer", quote="甲", region=[0, 150, 500, 200]),
        ],
    )


@pytest.mark.parametrize(
    "n,expected", [(20, [20]), (21, [20, 1]), (100, [20] * 5), (101, [20] * 5)]
)
def test_question_capacity_and_repeated_locator(n, expected):
    adapter = locator(9)
    shards, more = question_shards(locate(adapter, i + 1) for i in range(n))
    assert [len(s) for s in shards] == expected
    assert len({node[0].question_id for s in shards for node in s}) == sum(expected)
    assert bool(more) == (n > 100)
    if more:
        assert (
            more.last_reading_order == 100
            and more.after_source_id == shards[-1][-1][1][-1].source_id
        )


def test_parent_reference_spans_shards_without_borrowing_handwriting():
    adapter = locator()
    p = locate(adapter, 1)
    nodes = [p] + [locate(adapter, i, p) for i in range(2, 23)]
    shards, more = question_shards(nodes)
    assert more and more.last_reading_order == 21
    assert [len(s) for s in shards] == [20, 1]
    assert shards[1][0][0].shared_source_ids == [p[1][0].source_id]
    nodes[1][0].shared_source_ids.append(p[1][-1].source_id)
    with pytest.raises(ValueError, match="invalid_evidence"):
        question_shards(nodes)


def test_stage_rejects_stolen_missing_forged_or_repeated_keys():
    a = locator()
    keys = [question_key(locate(a, i)) for i in range(1, 5)]
    stage = StageBinding(
        skill="identify-knowledge",
        stage="targets",
        schema_version="edu.2",
        prompt_sha="0" * 64,
        schema_sha="1" * 64,
        shard=1,
        keys=keys,
    )
    broken = keys[0].model_copy(update={"source_ids": keys[1].source_ids})
    assert rejected_keys(stage, [broken, keys[1], keys[1], keys[3]]) == {
        k.item_key for k in keys[:3]
    }
    with pytest.raises(ValueError, match="invalid_result"):
        rejected_keys(stage, [question_key(locate(a, 5))])


def test_text_codepoints_must_match_and_unknown_subject_is_pending():
    def run(quote):
        return locator().locate(
            order=1,
            locator=None,
            statement=quote,
            subject="英语",
            status="readable",
            parent=None,
            fragments=[dict(page_key="text-1", role="stem", quote=quote, start=1, end=3)],
        )

    q, refs, _ = run("读字")
    assert q.subject_resolution == "unconfigured" and q.subject_id is None
    assert refs[0].quote == "读字"
    with pytest.raises(ValueError, match="invalid_evidence"):
        run("书写")


def test_decode_reencoding_and_digest_mismatch(tmp_path):
    images = []
    for level in [0, 9]:
        path = tmp_path / f"img{level}.png"
        Image.new("RGB", (120, 90), "grey").save(path, compress_level=level)
        images.append(
            snapshot_page(
                path,
                binding(),
                f"p{level}",
                1,
                expected_digest=sha256(path.read_bytes()).hexdigest(),
            )
        )
    assert images[0].decoded_digest == images[1].decoded_digest
    assert images[0].content_digest != images[1].content_digest
    with pytest.raises(ValueError, match="source_changed"):
        snapshot_page(path, binding(), "p", 1, expected_digest="f" * 64)


def test_inverse_mirror_crop_rotation_and_legacy_bounds():
    assert legacy_region((0.2501, 0.1251, 0.5, 0.5)) == [250, 125, 751, 626]
    s = snapshot(1).model_copy(
        update=dict(transform_origin="derived", crop=[100, 100, 900, 900], rotation=90)
    )
    assert uploaded_region(s, [250, 125, 750, 625]) == [200, 300, 600, 700]
    mirrored = s.model_copy(update={"mirror_before_rotation": True})
    assert uploaded_region(mirrored, [250, 125, 750, 625]) == [400, 300, 800, 700]
    for bad in [[0, 0, 0, 2], [0, 0, 1, 1001], [0.5, 0.0, 1.0, 1.0]]:
        with pytest.raises(ValueError):
            uploaded_region(s, bad)
    with pytest.raises(ValueError):
        legacy_region((0, 0, 100, 200))


def test_parent_split_join_and_new_identity_without_answer_leak():
    from push_kids.material_analysis.contracts import QuestionEdit
    from push_kids.material_analysis.edits import SelectionConflict, revise

    original = locate(locator(), 1)
    q, refs, _ = original

    def command(rev, action, **change):
        return QuestionEdit.model_validate(
            dict(expected_revision=rev, change=dict(action=action, **change))
        )

    parts = [
        dict(display_locator=str(i), statement=f"小问{i}", source_ids=[r.source_id])
        for i, r in enumerate(refs, 1)
    ]
    split = revise([original], q.question_id, command(1, "split", parts=parts))
    assert len({q.question_id, split[0][0].question_id, split[1][0].question_id}) == 3
    assert not split[0][2] and split[1][2][0].value.text == "甲"
    assert split[1][2][0].source_ids == [split[1][1][0].source_id]
    merged = revise(
        split,
        split[1][0].question_id,
        command(2, "join", other_question_ids=[split[0][0].question_id]),
    )
    assert len(merged) == 1 and merged[0][0].statement == "小问1\n小问2"
    assert merged[0][0].question_id not in {n[0].question_id for n in split}
    with pytest.raises(SelectionConflict):
        revise([original], q.question_id, command(1, "split", parts=[parts[0], parts[0]]))


def test_no_visual_answer_blank_and_uncertain_are_distinct():
    a = locator()

    def field(confirmed, quote):
        return a.locate(
            order=1,
            locator="1",
            statement="甲",
            subject="数学",
            status="readable",
            parent=None,
            fragments=[
                dict(page_key="image-1", role="stem", quote="甲", region=[0, 0, 20, 30]),
                dict(page_key="image-1", role="answer", quote=quote, region=[21, 0, 45, 30]),
            ],
            confirmed_blank_roles=confirmed,
        )[2][0].value

    blank = field(frozenset({"answer"}), None)
    uncertain = field(frozenset(), None)
    assert blank.status == "not_present" and blank.text == ""
    assert uncertain.status == "uncertain" and uncertain.text is None
    with pytest.raises(ValueError, match="invalid_evidence"):
        field(frozenset({"answer"}), "乙")


def test_shared_source_cap_includes_parent_but_not_parent_work():
    adapter = locator()
    parent = locate(adapter, 1)

    def child(count):
        return adapter.locate(
            order=2,
            locator="1",
            statement="小问",
            subject="数学",
            status="readable",
            parent=parent,
            fragments=[
                dict(
                    page_key="image-2",
                    role="stem",
                    quote="小问",
                    region=[0, i * 20, 20, i * 20 + 10],
                )
                for i in range(count)
            ],
        )

    key = question_key(child(19))
    assert len(key.source_ids) == 20 and key.source_ids[-1] == parent[1][0].source_id
    assert parent[1][1].source_id not in key.source_ids
    with pytest.raises(ValueError, match="needs_split"):
        child(20)
