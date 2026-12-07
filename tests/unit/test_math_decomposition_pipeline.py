"""A same-day identity must not discard a new, explicitly evidenced number."""

import asyncio
from time import monotonic

from push_kids.agent_processing.contracts import AnalysisInput, SameDayKnowledgeContext
from push_kids.agent_processing.pipeline import StagedPipeline
from push_kids.agent_processing.runner import AnalysisAgentRunner
from push_kids.agent_processing.stage_contracts import MatchDecision, MatchingResult
from push_kids.agent_processing.telemetry import AnalysisTrace

from tests.staged_analysis_fakes import StageFake


class DecompositionStages(StageFake):
    async def generate_stage(self, stage, instructions, payload, *args):
        value = await super().generate_stage(stage, instructions, payload, *args)
        if stage in {"extract", "merge"}:
            value.items[0].name = "7的分解与组成"
            if stage == "extract":
                value.items[0].evidence = "7分成3和4，3和4合成7"
            else:
                value.items[0].category = "数的分与合"
        if stage == "match":
            self.search_keywords = payload["candidates"]
            return MatchingResult(
                decisions=[
                    MatchDecision(
                        candidate=row["candidate"],
                        match=next(iter(row["options"]), None),
                        uncertain=False,
                    )
                    for row in payload["candidates"]
                ]
            )
        return value


def test_same_day_new_number_remains_confirmable_with_source():
    provider = DecompositionStages()
    data = AnalysisInput(
        text="家长说明7分成3和4，3和4合成7",
        existing_subjects=["数学"],
        same_day_learning=[
            SameDayKnowledgeContext(
                knowledge_id="existing",
                subject_name="数学",
                name="数的分与合",
                category="数的分与合",
            )
        ],
    )
    queries = []
    result = asyncio.run(
        StagedPipeline(provider, AnalysisTrace.disabled()).run(
            data, lambda request: queries.append(request) or [], monotonic() + 10
        )
    )
    assert len(result.knowledge_points) == 1
    assert result.knowledge_points[0].name == "数的分与合"
    assert result.knowledge_points[0].direct_evidence[0].detail == "7分成3和4，3和4合成7"
    assert not result.todo_matches
    assert "分解" in queries[0].keywords


def test_every_analysis_stage_uses_the_same_mathematical_scope_contract():
    from push_kids.agent_processing.stage_contracts import (
        EXTRACT_INSTRUCTIONS,
        MATCH_INSTRUCTIONS,
        MERGE_INSTRUCTIONS,
        REUSE_INSTRUCTIONS,
        REVIEW_INSTRUCTIONS,
    )
    from push_kids.knowledge.math_concepts import DECOMPOSITION_RULES

    for instructions in (
        EXTRACT_INSTRUCTIONS,
        MERGE_INSTRUCTIONS,
        REVIEW_INSTRUCTIONS,
        MATCH_INSTRUCTIONS,
        REUSE_INSTRUCTIONS,
    ):
        assert instructions.count(DECOMPOSITION_RULES) == 1


def test_real_runner_requires_search_for_final_decomposition_name(app, family_headers, child):
    proposal = AnalysisAgentRunner(app.state.database, DecompositionStages()).run(
        AnalysisInput(text="7分成3和4", existing_subjects=["数学"]),
        family_id=family_headers["X-Family-ID"],
        child_id=child["id"],
        time_budget_seconds=10,
    )
    assert proposal.knowledge_points[0].name == "数的分与合"
