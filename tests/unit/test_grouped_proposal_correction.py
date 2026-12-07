"""Two explicitly reviewed learning targets must retain their own source evidence."""

import pytest
from push_kids.agent_processing.correction_groups import TargetGroup, independent_groups
from push_kids.agent_processing.failures import StageFailure
from push_kids.agent_processing.stage_contracts import (
    AuditedEvidence,
    CorrectionResult,
    ExtractedPoint,
    QualityIssue,
    QualityReviewResult,
)

from tests.unit.test_staged_proposal_recovery import TwoTargets, run


class IndependentTargets(TwoTargets):
    def __init__(self, fault=None, *, global_issue=False, final_reject=False):
        super().__init__()
        self.fault = fault
        self.global_issue = global_issue
        self.final_reject = final_reject
        self.patches = []

    async def generate_stage(self, stage, instructions, payload, *args):
        if stage == "review":
            self.review_calls += 1
            issues = []
            if self.review_calls == 1:
                issues = [
                    QualityIssue(code="vague_name", items=[alias], basis="请分别核对对应算式")
                    for alias in ("i0", "i1")
                ]
                if self.global_issue:
                    issues.append(
                        QualityIssue(code="unsupported_by_evidence", items=["q"], basis="摘要不符")
                    )
            elif self.final_reject or payload["final_items"]["i0"]["evidence_keys"] == ["e1"]:
                issues = [
                    QualityIssue(
                        code="unsupported_by_evidence", items=["i0"], basis="加法引用了减法材料"
                    )
                ]
            return QualityReviewResult(passed=not issues, issues=issues)
        if stage == "merge" and "correction_scope" in payload:
            self.patches.append(payload)
            items = [dict(i) for i in payload["previous_items"].values()]
            evidence = []
            if self.fault == "old_key" and len(self.patches) == 1:
                items[0]["evidence_keys"] = ["e1"]
                items[1]["evidence_keys"] = ["e0"]
            if self.fault == "new_shared_key":
                evidence = [{"material": "t", "key": "e2", "detail": "新依据"}]
                for item in items:
                    item["evidence_keys"].append("e2")
            if self.fault == "mixed_members":
                items[0]["members"] = ["c1", "c2"]
                items = items[:1]
            if self.fault == "renumbered_other_fact":
                evidence = [{**payload["previous_evidence"][1], "key": "e3"}]
                items[0]["evidence_keys"] = ["e3"]
            return CorrectionResult.model_validate(
                {
                    "items": items,
                    "evidence": evidence,
                    "omissions": [],
                    "source_checks": [],
                    "summary": "整理加减法",
                    "uncertainties": [],
                }
            )
        return await super().generate_stage(stage, instructions, payload, *args)


def test_crossed_evidence_retries_the_same_batch_before_final_review():
    provider = IndependentTargets("old_key")
    result = run(provider)
    assert [item.name for item in result.knowledge_points] == ["十以内加法", "十以内减法"]
    assert provider.review_calls == 2
    assert len(provider.patches) == 2
    groups = provider.patches[0]["correction_scope"]["target_groups"]
    assert [(g["members"], g["evidence_keys"]) for g in groups] == [
        (["c1"], ["e0"]),
        (["c2"], ["e1"]),
    ]
    assert provider.patches[1]["correction"]["diagnostics"] == ["stage.items.evidence_keys:scope"]


@pytest.mark.parametrize("fault", ["new_shared_key", "mixed_members", "renumbered_other_fact"])
def test_independent_targets_cannot_pool_new_evidence_or_members(fault):
    provider = IndependentTargets(fault)
    with pytest.raises(StageFailure) as caught:
        run(provider)
    assert caught.value.stage == "merge" and caught.value.unit == "merge-correction"
    assert len(provider.patches) == 2 and provider.review_calls == 1


def test_global_issue_keeps_joint_correction_and_final_coverage_review():
    provider = IndependentTargets(global_issue=True, final_reject=True)
    with pytest.raises(StageFailure) as caught:
        run(provider)
    assert "target_groups" not in provider.patches[0]["correction_scope"]
    assert caught.value.reason == "quality" and caught.value.unit == "review1"


@pytest.mark.parametrize("paraphrased", [False, True])
def test_joint_correction_can_restore_evidence_already_misassigned_in_the_initial_merge(
    paraphrased,
):
    class Misassigned(IndependentTargets):
        async def generate_stage(self, stage, instructions, payload, *args):
            if stage == "review" and self.review_calls == 0:
                self.review_calls += 1
                return QualityReviewResult(
                    passed=False,
                    issues=[
                        QualityIssue(
                            code="unsupported_by_evidence",
                            items=[alias],
                            basis="原候选与初稿依据不符",
                        )
                        for alias in ("i0", "i1")
                    ],
                )
            if stage == "merge" and "correction_scope" in payload:
                self.patches.append(payload)
                items = [dict(value) for value in payload["previous_items"].values()]
                items[0]["evidence_keys"], items[1]["evidence_keys"] = ["e0"], ["e1"]
                return CorrectionResult.model_validate(
                    {
                        "summary": "整理加减法",
                        "uncertainties": [],
                        "evidence": [],
                        "omissions": [],
                        "source_checks": [],
                        "items": items,
                    }
                )
            value = await super().generate_stage(stage, instructions, payload, *args)
            if stage == "merge":
                value.items[0].evidence_keys, value.items[1].evidence_keys = ["e1"], ["e0"]
                if paraphrased:
                    value.evidence[0].detail = "求和"
                    value.evidence[1].detail = "求差"
            return value

    provider = Misassigned()
    result = run(provider)
    assert [(point.name, point.direct_evidence[0].detail) for point in result.knowledge_points] == [
        ("十以内加法", "求和" if paraphrased else "十以内加法的规则"),
        ("十以内减法", "求差" if paraphrased else "十以内减法的规则"),
    ]
    assert "target_groups" not in provider.patches[0]["correction_scope"]
    assert len(provider.patches) == 1 and provider.review_calls == 2


def test_shared_evidence_and_overlapping_review_issues_form_one_joint_component():
    evidence = {
        key: AuditedEvidence(key=key, material="m1", detail=detail)
        for key, detail in (("e0", "材料甲"), ("e1", "材料乙"), ("e2", "材料乙"), ("e3", "材料丙"))
    }
    targets = {
        f"i{n}": TargetGroup(
            frozenset([f"i{n}"]), frozenset([f"c{n + 1}"]), frozenset(["m1"]), frozenset([f"e{n}"])
        )
        for n in range(4)
    }
    issues = [
        QualityIssue(code="vague_name", items=["i2"], basis="具体对象"),
        QualityIssue(code="unsupported_by_evidence", items=["i3"], basis="更正来源"),
        QualityIssue(code="should_merge", items=["i0", "i1"], basis="相同目标"),
    ]
    candidates = {
        f"c{index + 1}": ExtractedPoint(
            subject="数学",
            name="合成目标",
            materials=["m1"],
            evidence=entry.detail,
            confidence="high",
        )
        for index, entry in enumerate(evidence.values())
    }
    groups = independent_groups(issues, targets, evidence, candidates)
    assert {g.aliases for g in groups} == {frozenset(["i0", "i1", "i2"]), frozenset(["i3"])}
    issues.append(QualityIssue(code="unsupported_by_evidence", items=["m1"], basis="核对整页"))
    assert independent_groups(issues, targets, evidence, candidates) == ()
