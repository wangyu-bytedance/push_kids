import json

import pytest

from tools.evaluate_complex_photo_quality import DEFAULT_CASES, score_targets, validate_fixture


def test_fixture_has_separate_non_learning_and_independent_holdout_cases():
    document = json.loads(DEFAULT_CASES.read_text())
    validate_fixture(document)
    for split in ("development", "holdout"):
        selected = [case for case in document["cases"] if case["split"] == split]
        assert sum(bool(case["goals"]) for case in selected) == 3
        assert sum(not case["goals"] for case in selected) == 1


def _math_case():
    return json.loads(DEFAULT_CASES.read_text())["cases"][0]


def test_same_subject_is_insufficient_when_a_required_target_is_missing():
    score = score_targets(
        _math_case(),
        [{"subject": "数学", "name": "数的分与合", "evidence": "7分成2和5"}],
    )
    assert score["covered_target_count"] == 1
    assert score["required_target_count"] == 2
    assert not score["passed"]


def test_distinct_supported_goals_pass_and_forbidden_addition_fails():
    points = [
        {"subject": "数学", "name": "数的分与合", "evidence": "7分成2和5"},
        {"subject": "数学", "name": "两位数进位加法", "evidence": "27+16个位满十进一"},
    ]
    assert score_targets(_math_case(), points)["passed"]
    points[1]["evidence"] += "，还学了乘法口诀"
    score = score_targets(_math_case(), points)
    assert score["forbidden_pattern_count"] == 1
    assert not score["passed"]


def test_over_merging_supported_goals_does_not_pass():
    score = score_targets(
        _math_case(),
        [{"subject": "数学", "name": "分合与进位加法", "evidence": "7分成2和5；27+16满十进一"}],
    )
    assert score["covered_target_count"] == 2
    assert score["over_merged_pair_count"] == 1
    assert not score["passed"]


def test_concrete_evidence_cannot_be_replaced_by_a_matching_title():
    score = score_targets(
        _math_case(),
        [{"subject": "数学", "name": "数的分与合", "evidence": "今天学了数学"}],
    )
    assert score["covered_target_count"] == 0
    assert not score["passed"]


def test_unknown_topic_is_visible_as_unclassified():
    score = score_targets(
        _math_case(),
        [{"subject": "数学", "name": "三角形", "evidence": "三个角"}],
    )
    assert score["unclassified_topic_count"] == 1
    assert not score["passed"]


def test_negative_page_cannot_pass_the_positive_target_scorer():
    case = json.loads(DEFAULT_CASES.read_text())["cases"][3]
    assert not score_targets(case, [])["passed"]


def test_invalid_target_reference_is_rejected():
    document = json.loads(DEFAULT_CASES.read_text())
    document["cases"][0]["separate"] = [["decomposition", "unknown"]]
    with pytest.raises(ValueError, match="independence"):
        validate_fixture(document)
