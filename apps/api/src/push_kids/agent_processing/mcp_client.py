"""Bounded, per-batch kebiao MCP transport; no model-controlled destinations or tools."""

from __future__ import annotations

import asyncio
import ipaddress
import json
import math
import re
import socket
from contextlib import aclosing
from time import monotonic
from types import TracebackType
from typing import Any, NoReturn

import httpx

from push_kids.agent_processing.failures import StageFailure
from push_kids.agent_processing.request_limits import REQUEST_SLOTS
from push_kids.agent_processing.stage_io import stage_io
from push_kids.agent_processing.telemetry import AnalysisTrace
from push_kids.platform.config import KEBIAO_MCP_URL

_VERSION = "2025-11-25"
_HOST = httpx.URL(KEBIAO_MCP_URL).host
_MAX_BYTES = 256 * 1024
_SESSION = re.compile(r"[\x21-\x7e]{1,256}\Z", re.ASCII)


class McpError(Exception):
    """Only static categories cross the external transport boundary."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


async def _redact_transport_trace(event: str, info: dict[str, Any]) -> None:
    # httpcore runs the per-request trace hook before rendering DEBUG records.
    # Only remove diagnostic results. The "started" fields are live I/O arguments.
    if event.endswith((".complete", ".failed")):
        info.pop("return_value", None)
        info.pop("exception", None)


class _PinnedTransport(httpx.AsyncBaseTransport):
    def __init__(self, deadline: float) -> None:
        self._deadline = deadline
        self._http = httpx.AsyncHTTPTransport(retries=0, trust_env=False)

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if str(request.url) != KEBIAO_MCP_URL or request.headers.get("host") != _HOST:
            raise McpError("invalid_address")
        # The numeric URL, rather than a preflight lookup, binds the actual TCP target.
        # asyncio.run waits for its default executor during shutdown, even after cancellation.
        try:
            records = await stage_io(
                lambda: socket.getaddrinfo(_HOST, 443, type=socket.SOCK_STREAM), self._deadline
            )
        except StageFailure:
            raise McpError("deadline") from None
        if not records:
            raise McpError("invalid_address")
        addresses = []
        for family, kind, _, _, address in records:
            try:
                ip = ipaddress.ip_address(address[0])
            except ValueError:
                raise McpError("invalid_address") from None
            if (
                family not in (socket.AF_INET, socket.AF_INET6)
                or kind != socket.SOCK_STREAM
                or not ip.is_global
                or ip.is_multicast
                or ip.is_reserved
                or (
                    isinstance(ip, ipaddress.IPv6Address)
                    and (
                        ip.ipv4_mapped is not None
                        or ip.sixtofour is not None
                        or ip.teredo is not None
                    )
                )
                or "%" in str(ip)
            ):
                raise McpError("invalid_address")
            addresses.append(str(ip))
        pinned = httpx.Request(
            request.method,
            request.url.copy_with(host=addresses[0]),
            headers=request.headers,
            stream=request.stream,
            extensions={
                **request.extensions,
                "sni_hostname": _HOST,
                "trace": _redact_transport_trace,
            },
        )
        return await self._http.handle_async_request(pinned)

    async def aclose(self) -> None:
        await self._http.aclose()


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _json(raw: str) -> Any:
    value = json.loads(raw, object_pairs_hook=_object, parse_constant=_reject_constant)
    _unicode(value)
    return value


def _unicode(value: Any) -> None:
    if isinstance(value, str):
        value.encode("utf-8")
    elif isinstance(value, dict):
        for key, item in value.items():
            _unicode(key)
            _unicode(item)
    elif isinstance(value, list):
        for item in value:
            _unicode(item)


def _reject_constant(value: str) -> Any:
    raise ValueError("invalid number")


def _envelope(value: Any, number: int) -> dict[str, Any]:
    if (
        not isinstance(value, dict)
        or value.get("jsonrpc") != "2.0"
        or type(value.get("id")) is not int
        or value["id"] != number
        or "method" in value
        or ("result" in value) == ("error" in value)
    ):
        raise McpError("invalid_response")
    if "error" in value:
        raise McpError("rpc_error")
    if not isinstance(value["result"], dict):
        raise McpError("invalid_response")
    return value["result"]


def _sse(body: str, number: int) -> dict[str, Any]:
    # Complete frames only: a truncated response must never become accepted evidence.
    frames = re.split(r"\r\n\r\n|\n\n|\r\r", body)
    if frames[-1].strip() or len(frames) - 1 > 32:
        raise McpError("invalid_response")
    results = []
    for frame in frames[:-1]:
        data = []
        for line in frame.splitlines():
            if line.startswith(":"):
                continue
            field, _, value = line.partition(":")
            value = value.removeprefix(" ")
            if field == "event" and value != "message":
                raise McpError("invalid_response")
            if field == "data":
                data.append(value)
            elif field not in {"event", "id", "retry"}:
                raise McpError("invalid_response")
        if data:
            results.append(_envelope(_json("\n".join(data)), number))
    if len(results) != 1:
        raise McpError("invalid_response")
    return results[0]


def _tool_schema(result: dict[str, Any], name: str = "search_standards") -> dict[str, Any]:
    tools = result.get("tools")
    if (
        "nextCursor" in result
        or not isinstance(tools, list)
        or not 1 <= len(tools) <= 32
        or any(
            not isinstance(tool, dict) or not isinstance(tool.get("name"), str) for tool in tools
        )
    ):
        raise McpError("invalid_response")
    names = [tool["name"] for tool in tools]
    if len(set(names)) != len(names) or names.count(name) != 1:
        raise McpError("invalid_response")
    schema = tools[names.index(name)].get("inputSchema")
    if not isinstance(schema, dict) or schema.get("type") != "object":
        raise McpError("invalid_response")
    if schema.keys() - {
        "type",
        "properties",
        "required",
        "additionalProperties",
        "description",
        "title",
        "$schema",
    }:
        raise McpError("invalid_response")
    properties, required = schema.get("properties"), schema.get("required")
    expected = (
        {"query", "subject", "grade", "edition", "volume"}
        if name == "find_textbook_chapter"
        else {"query", "subject", "stage", "limit"}
    )
    if (
        not isinstance(properties, dict)
        or properties.keys() != expected
        or not isinstance(required, list)
        or any(not isinstance(key, str) for key in required)
        or "query" not in required
        or len(set(required)) != len(required)
        or set(required) - expected
        or type(schema.get("additionalProperties", False)) is not bool
    ):
        raise McpError("invalid_response")
    annotations = {"description", "title", "default"}
    for name, spec in properties.items():
        if not isinstance(spec, dict) or spec.get("type") != (
            "integer" if name == "limit" else "string"
        ):
            raise McpError("invalid_response")
        allowed = {"type", "enum", "const"} | annotations
        allowed |= {"minimum", "maximum"} if name == "limit" else {"minLength", "maxLength"}
        if spec.keys() - allowed:
            raise McpError("invalid_response")
        expected_type = int if name == "limit" else str
        if "enum" in spec and (
            not isinstance(spec["enum"], list)
            or not spec["enum"]
            or any(type(value) is not expected_type for value in spec["enum"])
        ):
            raise McpError("invalid_response")
        if "const" in spec and type(spec["const"]) is not expected_type:
            raise McpError("invalid_response")
        for lower, upper in (("minimum", "maximum"), ("minLength", "maxLength")):
            for key in (lower, upper):
                if key in spec and (
                    type(spec[key]) not in (int, float)
                    or (type(spec[key]) is float and not math.isfinite(spec[key]))
                    or ("Length" in key and (type(spec[key]) is not int or spec[key] < 0))
                ):
                    raise McpError("invalid_response")
            if lower in spec and upper in spec and spec[lower] > spec[upper]:
                raise McpError("invalid_response")
        if name == "limit" and not _matches(2, spec):
            raise McpError("invalid_response")
    return properties


def _matches(value: str | int, schema: dict[str, Any]) -> bool:
    if "enum" in schema and (not isinstance(schema["enum"], list) or value not in schema["enum"]):
        return False
    if "const" in schema and value != schema["const"]:
        return False
    for key, actual, minimum in (
        ("minimum", value if isinstance(value, int) else 0, True),
        ("maximum", value if isinstance(value, int) else 0, False),
        ("minLength", len(value) if isinstance(value, str) else 0, True),
        ("maxLength", len(value) if isinstance(value, str) else 0, False),
    ):
        if key in schema:
            bound = schema[key]
            if type(bound) not in (int, float) or (actual < bound if minimum else actual > bound):
                return False
    return True


class McpClient:
    def __init__(
        self,
        deadline: float,
        trace: AnalysisTrace,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        enable_chapters: bool = False,
    ):
        self._deadline = deadline
        self._trace = trace
        # Avoid the high-level client's cookie jar, redirect parsing and INFO logging of
        # untrusted HTTP reason phrases. Each operation sends exactly one explicit request.
        self._transport = transport if transport is not None else _PinnedTransport(deadline)
        self._session: str | None = None
        self._initialized = False
        self._ready = False
        self._failed = False
        self._number = 0
        self._calls = 0
        self._schema: dict[str, Any] = {}
        self._chapter_schema: dict[str, Any] = {}
        self._enable_chapters = enable_chapters

    async def chapter(self, arguments: dict[str, str | int]) -> dict[str, Any]:
        if not self._enable_chapters:
            raise McpError("invalid_arguments")
        if not self._ready or self._failed:
            raise McpError("invalid_response")
        if self._calls >= 6:
            raise McpError("capacity")
        if (
            arguments.keys() != {"query", "subject", "grade", "edition", "volume"}
            or any(
                type(value) is not str or not 1 <= len(str(value)) <= 80
                for value in arguments.values()
            )
            or any(
                not _matches(value, self._chapter_schema[key]) for key, value in arguments.items()
            )
        ):
            raise McpError("invalid_arguments")
        self._calls += 1
        return await self._rpc(
            "tools/call", {"name": "find_textbook_chapter", "arguments": arguments}
        )

    async def __aenter__(self) -> McpClient:
        if self._number:
            raise McpError("invalid_response")
        try:
            initialized = await self._rpc(
                "initialize",
                {
                    "protocolVersion": _VERSION,
                    "capabilities": {},
                    "clientInfo": {"name": "push-kids-curriculum", "version": "1.0"},
                },
            )
            capabilities = initialized.get("capabilities")
            server = initialized.get("serverInfo")
            if (
                initialized.get("protocolVersion") != _VERSION
                or not isinstance(capabilities, dict)
                or not isinstance(capabilities.get("tools"), dict)
                or not isinstance(server, dict)
                or server.get("name") != "kebiao"
                or not isinstance(server.get("version"), str)
            ):
                raise McpError("invalid_response")
            self._initialized = True
            await self._exchange("POST", {"jsonrpc": "2.0", "method": "notifications/initialized"})
            discovery = await self._rpc("tools/list", {})
            self._schema = _tool_schema(discovery)
            if self._enable_chapters:
                self._chapter_schema = _tool_schema(discovery, "find_textbook_chapter")
            self._ready = True
            return self
        except BaseException as error:
            await self.__aexit__(type(error), error, error.__traceback__)
            raise

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._ready = False
        try:
            if (
                self._session
                and exc_type is not asyncio.CancelledError
                and monotonic() < self._deadline
            ):
                try:
                    await self._exchange("DELETE", None)
                except McpError as error:
                    self._trace.info("analysis_mcp_cleanup", reason=error.reason)
        finally:
            await self._transport.aclose()
            self._session = None

    async def search(self, arguments: dict[str, str | int]) -> dict[str, Any]:
        if not self._ready or self._failed:
            raise McpError("invalid_response")
        if self._calls >= 6:
            raise McpError("capacity")
        if (
            arguments.keys() != {"query", "subject", "stage", "limit"}
            or type(arguments["limit"]) is not int
            or arguments["limit"] != 2
            or any(
                not isinstance(arguments[key], str) or not 1 <= len(str(arguments[key])) <= 80
                for key in ("query", "subject", "stage")
            )
            or any(not _matches(value, self._schema[key]) for key, value in arguments.items())
        ):
            raise McpError("invalid_arguments")
        self._calls += 1
        return await self._rpc("tools/call", {"name": "search_standards", "arguments": arguments})

    async def _rpc(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        self._number += 1
        return await self._exchange(
            "POST", {"jsonrpc": "2.0", "id": self._number, "method": method, "params": params}
        )

    async def _exchange(self, method: str, payload: dict[str, Any] | None) -> dict[str, Any]:
        acquired = False
        started = monotonic()
        body = bytearray()
        category = "call" if payload and payload.get("method") == "tools/call" else "control"
        try:
            if started >= self._deadline:
                raise McpError("deadline")
            async with asyncio.timeout(max(0, self._deadline - started)):
                while not REQUEST_SLOTS.acquire(blocking=False):
                    await asyncio.sleep(0.01)
                acquired = True
                headers = {
                    "Host": _HOST,
                    "Accept": "application/json, text/event-stream",
                    "Accept-Encoding": "identity",
                }
                if self._initialized:
                    headers["MCP-Protocol-Version"] = _VERSION
                if self._session:
                    headers["Mcp-Session-Id"] = self._session
                if monotonic() >= self._deadline:
                    raise McpError("deadline")
                request = httpx.Request(
                    method,
                    KEBIAO_MCP_URL,
                    json=payload,
                    headers=headers,
                )
                self._trace.info("analysis_mcp_request", response_kind=category, request_count=1)
                response = await self._transport.handle_async_request(request)
                async with aclosing(response):
                    if method == "DELETE":
                        if response.status_code not in {200, 202, 204, 405}:
                            self._status(response.status_code)
                    elif payload is not None and "id" not in payload:
                        if response.status_code != 202:
                            self._status(response.status_code)
                    elif response.status_code != 200:
                        self._status(response.status_code)
                    if response.headers.get("content-encoding", "identity").lower() != "identity":
                        raise McpError("invalid_response")
                    sessions = response.headers.get_list("mcp-session-id")
                    if sessions:
                        if (
                            len(sessions) != 1
                            or not _SESSION.fullmatch(sessions[0])
                            or (self._session is not None and sessions[0] != self._session)
                            or (self._initialized and self._session is None)
                        ):
                            raise McpError("invalid_response")
                        self._session = sessions[0]
                    version = response.headers.get("mcp-protocol-version")
                    if version is not None and version != _VERSION:
                        raise McpError("invalid_response")
                    async for chunk in response.aiter_bytes():
                        if len(body) + len(chunk) > _MAX_BYTES:
                            raise McpError("capacity")
                        body.extend(chunk)
                    if method == "DELETE":
                        return {}
                    if payload is None or "id" not in payload:
                        if body:
                            raise McpError("invalid_response")
                        return {}
                    media = response.headers.get("content-type", "").split(";", 1)[0].lower()
                    text = body.decode("utf-8")
                    if media == "application/json":
                        return _envelope(_json(text), payload["id"])
                    if media == "text/event-stream":
                        return _sse(text, payload["id"])
                    raise McpError("invalid_response")
        except (TimeoutError, httpx.TimeoutException):
            self._record_failure("deadline")
            raise McpError("deadline") from None
        except (httpx.HTTPError, OSError):
            self._record_failure("upstream")
            raise McpError("upstream") from None
        except (ValueError, UnicodeError, RecursionError):
            self._record_failure("invalid_response")
            raise McpError("invalid_response") from None
        except McpError as error:
            self._record_failure(error.reason)
            raise
        except asyncio.CancelledError:
            self._record_failure("cancelled")
            raise
        finally:
            if acquired:
                REQUEST_SLOTS.release()
            self._trace.info(
                "analysis_mcp_response",
                response_kind=category,
                payload_bytes=len(body),
                duration_ms=int((monotonic() - started) * 1000),
            )

    def _record_failure(self, reason: str) -> None:
        self._failed = True
        self._trace.warning("analysis_mcp_rejected", reason=reason)

    @staticmethod
    def _status(status: int) -> NoReturn:
        reason = {401: "forbidden", 403: "forbidden", 404: "not_found", 429: "rate_limited"}.get(
            status, "invalid_response" if 200 <= status < 300 else "upstream"
        )
        raise McpError(reason)
