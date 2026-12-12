"""Synthetic provider contract. No real image, model, credential or child data."""

from datetime import datetime
from types import SimpleNamespace

import pytest
from push_kids.agent_processing.mistake_extraction import ArkMistakeExtractor, ExtractedSheet
from push_kids.mistakes.domain import material_key, stem_key
from push_kids.mistakes.schemas import Selection
from push_kids.platform.errors import DependencyError
from pydantic import ValidationError


def test_distinct_day_and_nonce_but_stable_exact_evidence():
    a = datetime.fromisoformat("2026-01-01T23:55:00+08:00")
    b = datetime.fromisoformat("2026-01-02T00:10:00+08:00")
    key = material_key("math", a, ["same"], None)
    assert key == material_key("math", a, ["same"], None)
    assert key != material_key("math", b, ["same"], None)
    assert key != material_key("math", a, ["same"], "again")
    assert stem_key("Ａ + B") == stem_key("a+b")


@pytest.mark.parametrize(
    "bad",
    [
        {"mode": "all"},
        {"mode": "marked", "confirmed_all": True},
        {"mode": "numbers", "numbers": ["1", "1"]},
        {"mode": "regions", "regions": [{"item": "1", "box": [0, 0, 0, 1], "media_id": "1"}]},
        {"mode": "manual", "confirmed_all": True, "url": "https://example.invalid"},
    ],
)
def test_selection_does_not_trust_unscoped_inputs(bad):
    with pytest.raises(ValidationError):
        Selection(input_revision=1, **bad)


def test_provider_no_grading_no_persistence_and_safe_failures(tmp_path):
    calls = []
    response = SimpleNamespace(status="completed", output_text='{"items":[],"more":false}')

    def create(**kwargs):
        calls.append(kwargs)
        return response

    provider = object.__new__(ArkMistakeExtractor)
    provider.ark = SimpleNamespace(
        client=SimpleNamespace(responses=SimpleNamespace(create=create)),
        model="fixture",
        _data_url=lambda path: "data:image/jpeg;base64,",
    )
    assert not provider([tmp_path / "demo.jpg"], {"mode": "marked"}).items
    command = calls[0]
    assert command["store"] is False
    assert "严禁自行计算" in command["input"][0]["content"][0]["text"]
    assert command["input"][0]["content"][-1]["type"] == "input_image"
    assert command["text"]["format"]["strict"]
    for invalid in ['{"items":[],"more":false,"grade":"mastered"}', "x" * 65537]:
        response.output_text = invalid
        with pytest.raises(DependencyError) as failure:
            provider([], {"mode": "all"})
        assert invalid not in str(failure.value)
    with pytest.raises(ValidationError):
        ExtractedSheet.model_validate({"items": [], "more": False, "concept_id": "model-choice"})


@pytest.mark.parametrize(
    ("subject", "kind", "identity", "literal"),
    [
        ("数学", "math", {"method_code": "number-parts"}, "8的分解"),
        ("数学", "math", {"method_code": "number-parts"}, "6的分与合、7的分与合"),
        ("数学", "math", {"method_code": "number-parts"}, "8的分解及组成"),
        ("数学", "math", {"method_code": "meeting"}, "相遇问题"),
        ("语文", "hanzi", {"character": "清"}, "认读并书写清"),
        ("英语", "word", {"lemma": "apple", "sense": "fruit"}, "拼写 apple，词义"),
        ("英语", "sentence", {"frame_code": "can-permission-question"}, "Can I swim?"),
    ],
)
def test_confirmed_scope_is_self_contained(subject, kind, identity, literal):
    from push_kids.knowledge.catalog_contracts import (
        EvidenceFragment,
        IdentityTarget,
        KnowledgeScope,
    )
    from push_kids.knowledge.identity import confirmed_scope, resolve_targets

    scope = KnowledgeScope(family_id="f", child_id="c", subject_id="s", subject_name=subject)
    source = IdentityTarget(
        kind=kind,
        structured_identity=identity,
        source_index=3,
        evidence=tuple(
            EvidenceFragment(
                key=str(page), source="image", image_index=page, detail=literal + "，题干专属文字"
            )
            for page in [1, 2]
        ),
    )
    target = resolve_targets(scope, (source,)).ready[0]
    actual = confirmed_scope(target, 0)
    assert len(actual.evidence) == 1 and actual.source_index == 0
    fragment = actual.evidence[0]
    assert (fragment.source, fragment.image_index) == ("parent_text", None)
    assert "题干专属文字" not in fragment.detail and "image" not in fragment.key
    replay = source.model_copy(update={"source_index": 0, "evidence": actual.evidence})
    assert resolve_targets(scope, (replay,)).ready == (actual,)
    assert target.evidence[1].image_index == 2
