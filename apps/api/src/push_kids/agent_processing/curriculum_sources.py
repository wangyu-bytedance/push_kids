"""Per-analysis search contract. Results stay aligned with the ordered public queries."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from push_kids.agent_processing.curriculum_catalog import PublicQuery
from push_kids.agent_processing.telemetry import AnalysisTrace

MAX_QUERIES = 6
MAX_SOURCE_CHARACTERS = 800


@dataclass(frozen=True)
class SearchSource:
    host: str
    title: str
    url: str
    text: str
    quoted_body: bool
    # Only the adapter can bind a standards check. Never derive trust from remote metadata.
    standard: Callable[[str, str, str], bool] | None = None
    point_code: str | None = None


@dataclass(frozen=True)
class SearchResult:
    status: str
    sources: tuple[SearchSource, ...] = ()
    response_bytes: int = 0


class CurriculumSources(Protocol):
    async def search_batch(
        self, queries: list[PublicQuery], deadline: float, trace: AnalysisTrace
    ) -> list[SearchResult]: ...
