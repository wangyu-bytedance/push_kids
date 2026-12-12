"""Text search only. Returned links are for citation and are never fetched."""

from __future__ import annotations

import asyncio
import json
import re
from time import monotonic
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit

import httpx

from push_kids.agent_processing.curriculum_catalog import PublicQuery
from push_kids.agent_processing.curriculum_sources import (
    MAX_QUERIES,
    MAX_SOURCE_CHARACTERS,
    SearchResult,
    SearchSource,
)
from push_kids.agent_processing.request_limits import REQUEST_SLOTS
from push_kids.agent_processing.telemetry import AnalysisTrace

SEARCH_URL = "https://open.feedcoopapi.com/search_api/web_search"
MAX_SOURCES = 6
MAX_RESPONSE_BYTES = 256 * 1024
_PAGE_PATH = re.compile(r"(?:/[-\w.~%]+)*/?", re.ASCII)
_SMARTEDU_IDS = frozenset({"contentId", "courseId"})
_TRACKING_PARAMETERS = frozenset(
    {"from", "source", "spm", "share", "ref", "referrer", "fbclid", "gclid"}
)


def _page_url(value: object, hosts: tuple[str, ...]) -> tuple[str, str] | None:
    if (
        not isinstance(value, str)
        or len(value) > 1024
        or any(not char.isascii() or char.isspace() or ord(char) < 33 for char in value)
    ):
        return None
    try:
        url = urlsplit(value)
        parameters = parse_qsl(url.query, max_num_fields=24)
        path = unquote(url.path)
    except ValueError:
        return None
    host = url.hostname
    if (
        url.scheme != "https"
        or host is None
        or url.netloc != host
        or host not in hosts
        or not _PAGE_PATH.fullmatch(path)
        or any(part in {"..", "."} for part in path.split("/"))
        or "%" in path
        or any(
            part.lower().startswith(("redirect", "proxy", "forward", "outlink"))
            for part in path.split("/")
        )
    ):
        return None
    selected_parameters: dict[str, str] = {}
    for key, content in parameters:
        if key.lower().startswith("utm_") or key in _TRACKING_PARAMETERS:
            continue
        if (
            host != "basic.smartedu.cn"
            or key not in _SMARTEDU_IDS
            or key in selected_parameters
            or not re.fullmatch(r"[-_\w]{1,80}", content, re.ASCII)
        ):
            return None
        selected_parameters[key] = content
    # Reject ambiguous path encoding and quotation. Citations use the normalized form.
    canonical = urlunsplit(
        ("https", host, path or "/", urlencode(sorted(selected_parameters.items())), "")
    )
    return (host, canonical) if len(canonical) <= 512 else None


def _text(value: object, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    portion = value[: limit * 2]
    return "".join(char if char.isprintable() else " " for char in portion).strip()[:limit]


def _sources(payload: object, hosts: tuple[str, ...], size: int) -> SearchResult:
    if not isinstance(payload, dict):
        return SearchResult("invalid_response", response_bytes=size)
    metadata = payload.get("ResponseMetadata")
    result = payload.get("Result")
    if not isinstance(metadata, dict) or not isinstance(result, dict) or metadata.get("Error"):
        return SearchResult("invalid_response", response_bytes=size)
    rows = result.get("WebResults")
    if rows is None and result.get("ResultCount") == 0:
        return SearchResult("ok", response_bytes=size)
    if not isinstance(rows, list):
        return SearchResult("invalid_response", response_bytes=size)
    by_url: dict[str, SearchSource] = {}
    for row in rows[:MAX_SOURCES]:
        if not isinstance(row, dict):
            continue
        link = _page_url(row.get("Url"), hosts)
        title = _text(row.get("Title"), 64)
        # Summary and Snippet are useful discovery text, but are not verbatim page content.
        body = _text(row.get("Content"), MAX_SOURCE_CHARACTERS)
        candidate = body or _text(row.get("Summary") or row.get("Snippet"), MAX_SOURCE_CHARACTERS)
        if link and candidate and title:
            host, url = link
            if url not in by_url:
                by_url[url] = SearchSource(host, title, url, candidate, bool(body))
    return SearchResult("ok", tuple(by_url.values()), size)


class CurriculumSearch:
    def __init__(self, api_key: str, *, transport: httpx.AsyncBaseTransport | None = None):
        self._api_key = api_key
        self._transport = transport

    async def search_batch(
        self, queries: list[PublicQuery], deadline: float, trace: AnalysisTrace
    ) -> list[SearchResult]:
        async with httpx.AsyncClient(transport=self._transport, trust_env=False) as client:
            results = await asyncio.gather(
                *(self.search(client, query, deadline, trace) for query in queries[:MAX_QUERIES])
            )
        return [*results, *(SearchResult("capacity") for _ in queries[MAX_QUERIES:])]

    async def search(
        self,
        client: httpx.AsyncClient,
        query: PublicQuery,
        deadline: float,
        trace: AnalysisTrace | None = None,
    ) -> SearchResult:
        started = monotonic()
        if deadline <= started:
            return SearchResult("deadline")
        query_text, sites = query.terms_and_sites()
        acquired = False
        body = bytearray()
        try:
            async with asyncio.timeout(deadline - started):
                while not REQUEST_SLOTS.acquire(blocking=False):
                    await asyncio.sleep(0.01)
                acquired = True
                if trace is not None:
                    trace.info("analysis_curriculum_web_request", request_count=1)
                async with client.stream(
                    "POST",
                    SEARCH_URL,
                    headers={
                        "Authorization": "Bearer " + self._api_key,
                        "Accept-Encoding": "identity",
                    },
                    json={
                        "Query": query_text,
                        "SearchType": "web",
                        "Count": MAX_SOURCES,
                        "Filter": {"Sites": "|".join(sites), "NeedContent": True, "NeedUrl": True},
                        "QueryControl": {"QueryRewrite": False, "ContentFormats": "text"},
                    },
                    follow_redirects=False,
                ) as response:
                    if response.status_code != 200:
                        return SearchResult("upstream")
                    if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                        return SearchResult("invalid_response")
                    async for chunk in response.aiter_bytes(chunk_size=8192):
                        if len(body) + len(chunk) > MAX_RESPONSE_BYTES:
                            return SearchResult("capacity", response_bytes=len(body) + len(chunk))
                        body.extend(chunk)
                return _sources(json.loads(body.decode("utf-8")), sites, len(body))
        except (TimeoutError, httpx.TimeoutException):
            return SearchResult("deadline", response_bytes=len(body))
        except httpx.HTTPError:
            return SearchResult("upstream", response_bytes=len(body))
        except (UnicodeError, ValueError, RecursionError):
            return SearchResult("invalid_response", response_bytes=len(body))
        finally:
            if acquired:
                REQUEST_SLOTS.release()
