from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
from inspect import signature
from time import monotonic

from push_kids.agent_processing.checkpoints import StageCheckpoints
from push_kids.agent_processing.contracts import (
    AnalysisInput,
    AnalysisOutputValidationError,
    AnalysisProposal,
    ExistingKnowledgeContext,
)
from push_kids.agent_processing.history_search import (
    HistorySearchRequest,
    load_photo_bindings,
    search_history_items,
)
from push_kids.agent_processing.photo_identity import PhotoIdentity
from push_kids.agent_processing.pipeline import StagedPipeline
from push_kids.agent_processing.telemetry import AnalysisTrace
from push_kids.knowledge.normalization import normalize_knowledge_name
from push_kids.platform.database import Database

MAX_AGENT_TURNS = 8
MAX_TOOL_CALLS = 20
MAX_UNIQUE_RESULTS = 100

HistorySearch = Callable[[HistorySearchRequest], list[dict[str, object]]]


@dataclass
class AgentToolLedger:
    tool_calls: int = 0
    unique_result_ids: set[str] = field(default_factory=set)
    searched_candidates: set[tuple[str, str]] = field(default_factory=set)


class AnalysisAgentRunner:
    """Own the bounded tool trust boundary around a model provider."""

    def __init__(self, database: Database, provider) -> None:
        self.database = database
        self.provider = provider

    def run(
        self,
        data: AnalysisInput,
        *,
        family_id: str,
        child_id: str,
        trace: AnalysisTrace | None = None,
        time_budget_seconds: float | None = None,
        checkpoints: StageCheckpoints | None = None,
    ) -> AnalysisProposal:
        trace = trace or AnalysisTrace.disabled()
        tool_aware = getattr(self.provider, "analyze_with_history", None)
        staged = callable(getattr(self.provider, "generate_stage", None))
        if tool_aware is None and not staged:
            # Compatibility for test doubles and a controlled rollback to the old provider.
            return data.validate_proposal(self.provider.analyze(data))

        ledger = AgentToolLedger()
        verified: dict[str, PhotoIdentity] = {}

        def lookup(
            identities: frozenset[PhotoIdentity],
        ) -> dict[str, ExistingKnowledgeContext]:
            with self.database.session_factory() as db:
                bindings = load_photo_bindings(db, family_id, child_id, identities)
            verified.update({identity.key: identity for identity in identities})
            return bindings

        def execute(request: HistorySearchRequest) -> list[dict[str, object]]:
            if ledger.tool_calls >= MAX_TOOL_CALLS:
                raise AnalysisOutputValidationError(["history_search.tool_budget"])
            ledger.tool_calls += 1
            candidate_name = normalize_knowledge_name(request.candidate_key)
            if not candidate_name:
                raise AnalysisOutputValidationError(["history_search.candidate_key"])
            with self.database.session_factory() as db:
                rows = search_history_items(
                    db,
                    family_id=family_id,
                    child_id=child_id,
                    request=request,
                )
            new_ids = {row.knowledge_id for row in rows} - ledger.unique_result_ids
            if len(ledger.unique_result_ids) + len(new_ids) > MAX_UNIQUE_RESULTS:
                raise AnalysisOutputValidationError(["history_search.result_budget"])
            ledger.unique_result_ids.update(new_ids)
            ledger.searched_candidates.add((request.subject_name, candidate_name))
            if request.original_name is not None:
                ledger.searched_candidates.add(
                    (request.subject_name, normalize_knowledge_name(request.original_name))
                )
            known = {row.knowledge_id for row in data.existing_knowledge}
            data.existing_knowledge.extend(row for row in rows if row.knowledge_id not in known)
            return [row.model_dump() for row in rows]

        def validate_final(proposal: AnalysisProposal) -> AnalysisProposal:
            proposal = data.validate_proposal(proposal)
            for index, point in enumerate(proposal.knowledge_points):
                subject = point.subject_name or proposal.subject_name
                key = proposal._photo_identities.get(index)
                if key is not None:
                    if verified.get(key) == PhotoIdentity(key, subject, point.name):
                        continue
                elif (subject, normalize_knowledge_name(point.name)) in ledger.searched_candidates:
                    continue
                raise AnalysisOutputValidationError(["history_search.incomplete"])
            return proposal

        if staged:
            deadline = monotonic() + max(
                0.0, time_budget_seconds if time_budget_seconds is not None else 270
            )

            async def run_stages():
                async with asyncio.timeout(max(0.001, deadline - monotonic())):
                    return await StagedPipeline(self.provider, trace, checkpoints).run(
                        data, execute, deadline, lookup=lookup
                    )

            try:
                return validate_final(asyncio.run(run_stages()))
            except TimeoutError:
                from push_kids.agent_processing.failures import StageFailure

                raise StageFailure("local_deadline") from None

        assert tool_aware is not None
        kwargs: dict[str, object] = {"max_turns": MAX_AGENT_TURNS}
        parameters = signature(tool_aware).parameters
        if "validate_final" in parameters:
            kwargs["validate_final"] = validate_final
        if "trace" in parameters:
            kwargs["trace"] = trace
        if "deadline" in parameters and time_budget_seconds is not None:
            kwargs["deadline"] = monotonic() + max(0.0, time_budget_seconds)
        proposal = tool_aware(data, execute, **kwargs)
        # Compatibility and security fallback for providers that do not accept the callback,
        # and a final defense if a provider forgets to invoke it.
        return validate_final(proposal)
