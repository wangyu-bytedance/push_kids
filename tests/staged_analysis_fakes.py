"""Deterministic stage adapter for protocol and durable recovery tests."""

import asyncio
from collections import Counter

from push_kids.agent_processing.failures import StageFailure
from push_kids.agent_processing.stage_contracts import (
    AuditedEvidence,
    ConsolidatedResult,
    CorrectionResult,
    ExtractedPoint,
    MatchDecision,
    MatchingResult,
    MaterialResult,
    MergedPoint,
    QualityIssue,
    QualityReviewResult,
    ReuseDecision,
    ReuseReviewResult,
    SourceCheck,
)


def audited_consolidation(payload, *, items, summary, omissions=None, uncertainties=None):
    """Attach bounded source references to synthetic protocol fixtures."""
    directory = {}
    entries = []
    for item in items:
        facts = [
            payload["candidates"][member]
            for member in item.members
            if member in payload["candidates"]
        ]
        pairs = [
            (material, point["evidence"]) for point in facts for material in point["materials"]
        ] or [(material, "根据两组数量求总数") for material in payload["materials"]]
        keys = []
        for material, detail in pairs:
            identity = (material, detail)
            if identity not in directory:
                key = f"e{len(entries)}"
                directory[identity] = key
                entries.append(AuditedEvidence(key=key, material=material, detail=detail))
            if directory[identity] not in keys:
                keys.append(directory[identity])
        item.evidence_keys = keys
    checks = []
    by_key = {entry.key: entry for entry in entries}
    for material in payload["materials"]:
        aliases = [
            f"i{index}"
            for index, item in enumerate(items)
            if any(by_key[key].material == material for key in item.evidence_keys)
        ]
        checks.append(
            SourceCheck(
                material=material,
                disposition="covered" if aliases else "indeterminate",
                item_aliases=aliases,
                basis="合成来源核验",
            )
        )
    value = ConsolidatedResult(
        summary=summary,
        items=items,
        omissions=omissions or [],
        uncertainties=uncertainties or [],
        evidence=entries,
        source_checks=checks,
    )
    return correction_result(payload, value)


def correction_result(payload, value):
    """Represent fake semantic edits using the production correction transport."""
    scope = payload.get("correction_scope")
    if scope is None:
        return value
    allowed = set(scope["allowed_members"])
    old_items = list(payload["previous_items"].values())
    old_omissions = list(payload["previous_omissions"].values())
    old_evidence = {entry["key"]: entry for entry in payload["previous_evidence"]}
    old_checks = {entry["material"]: entry for entry in payload["previous_source_checks"]}
    return CorrectionResult.model_validate(
        {
            "summary": value.summary,
            "uncertainties": value.uncertainties,
            "items": [
                item.model_dump()
                for item in value.items
                if set(item.members) & allowed or item.model_dump() not in old_items
            ],
            "omissions": [
                item.model_dump()
                for item in value.omissions
                if set(item.members) & allowed or item.model_dump() not in old_omissions
            ],
            "evidence": [
                entry.model_dump()
                for entry in value.evidence
                if entry.model_dump() != old_evidence.get(entry.key)
            ],
            "source_checks": [
                {"material": check.material, "disposition": check.disposition, "basis": check.basis}
                for check in value.source_checks
                if (check.disposition, check.basis)
                != (old_checks[check.material]["disposition"], old_checks[check.material]["basis"])
            ],
        }
    )


class StageFake:
    concurrency = 2
    parameter_revision = "test-1"

    def __init__(
        self,
        *,
        fail_unit=None,
        fail_stage=None,
        broken=None,
        needs_context=False,
        review_failures=0,
    ):
        self.calls = Counter()
        self.fail_unit, self.fail_stage = fail_unit, fail_stage
        self.broken, self.needs_context = broken, needs_context
        self.review_failures = review_failures
        self.review_calls = 0
        self.active = self.max_active = 0

    async def generate_stage(self, stage, instructions, payload, schema, images, deadline, trace):
        unit = payload["materials"][0] if stage in {"extract", "group"} else stage
        self.calls[stage, unit] += 1
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            await asyncio.sleep(0.005)
            if stage == self.fail_stage or unit == self.fail_unit:
                raise StageFailure("provider_timeout")
            if stage in {"extract", "group"}:
                return MaterialResult(
                    status="content",
                    needs_context=self.needs_context and stage == "extract",
                    excerpt="续页" if self.needs_context else "",
                    items=[
                        ExtractedPoint(
                            subject="数学",
                            name="十以内加法",
                            evidence="根据两组数量求总数",
                            materials=["m9"] if self.broken == "source" else payload["materials"],
                            confidence="high",
                        )
                    ],
                )
            if stage == "merge":
                members = list(payload["candidates"])
                if self.broken == "coverage":
                    members = members[:-1]
                return audited_consolidation(
                    payload,
                    summary="未涉及语文内容" if self.broken == "summary" else "练习十以内加法",
                    uncertainties=[],
                    omissions=[],
                    items=[
                        MergedPoint(
                            members=members,
                            subject="数学",
                            name="十以内加法",
                            category="计算",
                            display_kind="arithmetic",
                            review_method="变式练习",
                            estimated_minutes=3,
                            evidence_keys=["e0"],
                            confidence="high",
                        )
                    ],
                )
            if stage == "review":
                self.review_calls += 1
                failed = self.review_calls <= self.review_failures
                return QualityReviewResult(
                    passed=not failed,
                    issues=(
                        [QualityIssue(code="vague_name", items=["i0"], basis="缺少明确运算范围")]
                        if failed
                        else []
                    ),
                )
            if stage == "reuse":
                return ReuseReviewResult(
                    decisions=[
                        ReuseDecision(
                            candidate=row["candidate"],
                            match=row["match"],
                            verdict="accept",
                            basis="",
                        )
                        for row in payload["matches"]
                    ]
                )
            return MatchingResult(
                decisions=[
                    MatchDecision(
                        candidate=row["candidate"],
                        match="h999"
                        if self.broken == "reference"
                        else next(
                            (
                                alias
                                for alias in row["options"]
                                if payload["options"][alias]["name"] == row["name"]
                            ),
                            None,
                        ),
                        uncertain=self.broken == "uncertain",
                    )
                    for row in payload["candidates"]
                ]
            )
        finally:
            self.active -= 1


class MaximumStages(StageFake):
    """Nine images, text, two context groups and one semantic correction."""

    def __init__(self, *, recover=False):
        super().__init__()
        self.recover = recover
        self.positions = Counter()

    async def generate_stage(self, stage, instructions, payload, schema, images, deadline, trace):
        position = (
            stage,
            tuple(payload.get("materials", [])),
            bool(payload.get("review_issues")),
        )
        self.positions[position] += 1
        self.calls[stage, position] += 1
        if (
            self.recover
            and stage in {"extract", "group", "merge", "match"}
            and self.positions[position] == 1
        ):
            raise StageFailure("validation")
        if stage in {"extract", "group"}:
            aliases = payload["materials"]
            item_groups = (
                [aliases]
                if stage == "extract"
                else [
                    [alias for alias in aliases if alias != "t"],
                    ["t"],
                ]
            )
            return MaterialResult(
                status="content",
                needs_context=stage == "extract" and aliases[0] in {"m2", "m8"},
                excerpt="相邻页补充" if stage == "extract" and aliases[0] in {"m2", "m8"} else "",
                items=[
                    ExtractedPoint(
                        subject="数学",
                        name="十以内加法",
                        evidence=stage + ":" + ",".join(group),
                        materials=group,
                        confidence="high",
                    )
                    for group in item_groups
                    if group
                ],
            )
        if stage == "merge":
            return audited_consolidation(
                payload,
                summary="整理十以内加法",
                omissions=[],
                uncertainties=[],
                items=[
                    MergedPoint(
                        members=list(payload["candidates"]),
                        subject="数学",
                        name="十以内加法",
                        category="计算",
                        display_kind="arithmetic",
                        review_method="变式练习",
                        estimated_minutes=2,
                        evidence_keys=["e0"],
                        confidence="high",
                    )
                ],
            )
        if stage == "review":
            self.review_calls += 1
            return QualityReviewResult(
                passed=self.review_calls > 1,
                issues=[]
                if self.review_calls > 1
                else [QualityIssue(code="vague_name", items=["i0"], basis="规则表达需要纠正")],
            )
        if stage == "match":
            return MatchingResult(
                decisions=[MatchDecision(candidate="i0", match="h0", uncertain=False)]
            )
        if stage == "reuse":
            return ReuseReviewResult(
                decisions=[
                    ReuseDecision(
                        candidate="i0",
                        match="h0",
                        verdict="accept",
                        basis="",
                    )
                ]
            )
        raise AssertionError("unexpected stage")
