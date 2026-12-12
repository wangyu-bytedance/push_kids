"""Adversarial offline boundary checks for the closed kebiao protocol subset."""

import asyncio
import json
import socket
import ssl
from copy import deepcopy
from threading import BoundedSemaphore, Event
from time import monotonic

import httpcore
import httpx
import pytest
from push_kids.agent_processing import mcp_client
from push_kids.agent_processing.mcp_client import McpClient, McpError
from push_kids.agent_processing.telemetry import AnalysisTrace

ARGS = {"query": "分数", "subject": "数学", "stage": "五年级", "limit": 2}
VERSION = "2025-11-25"
SCHEMA = {
    "type": "object",
    "required": ["query"],
    "additionalProperties": False,
    "properties": {
        "query": {"type": "string"},
        "subject": {"type": "string"},
        "stage": {"type": "string"},
        "limit": {"type": "integer", "minimum": 1, "maximum": 10},
    },
}


def result(method):
    if method == "initialize":
        return {
            "protocolVersion": VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "kebiao", "version": "1.2.0"},
        }
    if method == "tools/list":
        return {"tools": [{"name": "search_standards", "inputSchema": deepcopy(SCHEMA)}]}
    assert method == "tools/call"
    return {"isError": False, "structuredContent": {"query": "分数", "results": []}, "content": []}


class Chunks(httpx.AsyncByteStream):
    def __init__(self, parts, wait=False):
        self.parts = parts
        self.wait = wait
        self.closed = False
        self.started = asyncio.Event()

    async def __aiter__(self):
        for part in self.parts:
            yield part
        self.started.set()
        if self.wait:
            await asyncio.Event().wait()

    async def aclose(self):
        self.closed = True


class Server:
    def __init__(self, override=None, session=None):
        self.requests = []
        self.messages = []
        self.override = override
        self.session = session

    async def __call__(self, request):
        self.requests.append(request)
        if request.method == "DELETE":
            return httpx.Response(405)
        message = json.loads(await request.aread())
        self.messages.append(message)
        if self.override:
            response = self.override(message)
            if response is not None:
                return response
        headers = {"Set-Cookie": "external=do-not-send; Path=/"}
        if message["method"] == "initialize" and self.session is not None:
            headers["Mcp-Session-Id"] = self.session
        if message["method"] == "notifications/initialized":
            return httpx.Response(202)
        return httpx.Response(
            200,
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": message["id"],
                "result": result(message["method"]),
            },
        )


def client(server, seconds=2):
    return McpClient(
        monotonic() + seconds,
        AnalysisTrace("mcp-contract", 1),
        transport=httpx.MockTransport(server),
    )


@pytest.mark.asyncio
async def test_json_handshake_discovery_and_closed_search(monkeypatch):
    def no_dns(*args, **kwargs):
        pytest.fail("injected transport must not resolve DNS")

    monkeypatch.setattr(socket, "getaddrinfo", no_dns)
    server = Server()
    async with client(server) as mcp:
        assert await mcp.search(ARGS) == result("tools/call")
    assert [message["method"] for message in server.messages] == [
        "initialize",
        "notifications/initialized",
        "tools/list",
        "tools/call",
    ]
    assert [msg["id"] for msg in server.messages if "id" in msg] == [1, 2, 3]
    assert server.messages[0]["params"]["capabilities"] == {}
    assert server.messages[-1]["params"] == {"name": "search_standards", "arguments": ARGS}
    assert "id" not in server.messages[1]
    for i, request in enumerate(server.requests):
        assert str(request.url) == "https://www.kebiao.org/mcp"
        assert request.headers["accept"] == "application/json, text/event-stream"
        assert request.headers["accept-encoding"] == "identity"
        assert not ({"cookie", "authorization", "x-family-id"} & request.headers.keys())
        assert ("mcp-protocol-version" in request.headers) == (i > 0)


@pytest.mark.asyncio
@pytest.mark.parametrize("chunk_size", [1, 7, 47])
async def test_fragmented_utf8_multiline_sse(chunk_size):
    streams = []

    def respond(msg):
        if msg["method"] != "tools/call":
            return None
        payload = json.dumps(
            {"jsonrpc": "2.0", "id": msg["id"], "result": result("tools/call")},
            ensure_ascii=False,
            indent=2,
        )
        data = (
            ": heartbeat\r\n\r\nevent: message\r\n"
            + "\r\n".join("data: " + line for line in payload.splitlines())
            + "\r\n\r\n"
        ).encode()
        stream = Chunks([data[i : i + chunk_size] for i in range(0, len(data), chunk_size)])
        streams.append(stream)
        return httpx.Response(200, headers={"Content-Type": "text/event-stream"}, stream=stream)

    async with client(Server(respond)) as mcp:
        assert await mcp.search(ARGS) == result("tools/call")
    assert streams[0].closed


@pytest.mark.asyncio
async def test_session_is_per_batch_and_cleanup_accepts_405():
    first, second = Server(session="opaque-session"), Server()
    async with client(first) as mcp:
        await mcp.search(ARGS)
    async with client(second) as mcp:
        await mcp.search(ARGS)
    assert first.requests[-1].method == "DELETE"
    assert "mcp-session-id" not in first.requests[0].headers
    assert all(req.headers["mcp-session-id"] == "opaque-session" for req in first.requests[1:])
    assert all("mcp-session-id" not in req.headers for req in second.requests)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "mutation",
    [
        "version",
        "capability",
        "name",
        "cursor",
        "duplicate",
        "extra_required",
        "limit",
        "wrong_type",
        "oversize",
        "union",
    ],
)
async def test_discovery_and_handshake_drift_fail_closed(mutation):
    def respond(msg):
        if msg["method"] == "notifications/initialized":
            return None
        body = result(msg["method"])
        if msg["method"] == "initialize":
            if mutation == "version":
                body["protocolVersion"] = "2024-11-05"
            elif mutation == "capability":
                body["capabilities"] = {}
            elif mutation == "name":
                body["serverInfo"]["name"] = "untrusted"
        if msg["method"] == "tools/list":
            schema = body["tools"][0]["inputSchema"]
            if mutation == "cursor":
                body["nextCursor"] = ""
            elif mutation == "duplicate":
                body["tools"] *= 2
            elif mutation == "oversize":
                body["tools"] = [{"name": str(i)} for i in range(33)]
            elif mutation == "extra_required":
                schema["required"].append("child_name")
            elif mutation == "limit":
                schema["properties"]["limit"]["maximum"] = 1
            elif mutation == "wrong_type":
                schema["properties"]["query"]["type"] = "array"
            elif mutation == "union":
                schema["oneOf"] = [{"required": ["secret"]}]
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": msg["id"], "result": body})

    server = Server(respond)
    with pytest.raises(McpError, match="invalid_response"):
        async with client(server):
            pytest.fail("invalid server was accepted")
    assert "tools/call" not in [msg["method"] for msg in server.messages]


@pytest.mark.asyncio
async def test_discovery_failure_closes_allocated_session():
    def respond(msg):
        if msg["method"] == "tools/list":
            return httpx.Response(500)
        return None

    server = Server(respond, session="opaque")
    with pytest.raises(McpError, match="upstream"):
        async with client(server):
            pass
    assert server.requests[-1].method == "DELETE"


@pytest.mark.asyncio
@pytest.mark.parametrize("session", ["", "unsafe\nheader", "s" * 257])
async def test_invalid_session_header_is_not_replayed(session):
    server = Server(session=session)
    with pytest.raises(McpError, match="invalid_response"):
        async with client(server):
            pass
    assert len(server.requests) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("field,value", [("minLength", True), ("minLength", 1.5), ("enum", [1])])
async def test_invalid_optional_string_schema_is_rejected_before_call(field, value):
    def respond(msg):
        if msg["method"] != "tools/list":
            return None
        body = result("tools/list")
        body["tools"][0]["inputSchema"]["properties"]["query"][field] = value
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": msg["id"], "result": body})

    server = Server(respond)
    with pytest.raises(McpError, match="invalid_response"):
        async with client(server):
            pass
    assert len(server.requests) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("status,body", [(200, b""), (202, b"not-empty")])
async def test_initialized_notification_requires_empty_202(status, body):
    def respond(msg):
        if msg["method"] == "notifications/initialized":
            return httpx.Response(status, content=body)
        return None

    server = Server(respond)
    with pytest.raises(McpError, match="invalid_response"):
        async with client(server):
            pass
    assert len(server.requests) == 2


@pytest.mark.asyncio
async def test_connection_failure_omits_dynamic_details_from_exception_and_trace(caplog):
    caplog.set_level("INFO")

    def respond(msg):
        if msg["method"] == "tools/call":
            raise httpx.ConnectError("SENSITIVE_CONNECTION_DETAIL")
        return None

    async with client(Server(respond)) as mcp:
        with pytest.raises(McpError, match="upstream") as error:
            await mcp.search(ARGS)
    assert "SENSITIVE_CONNECTION_DETAIL" not in str(error.value) + caplog.text
    assert "分数" not in caplog.text
    assert "analysis_mcp_rejected" in caplog.text and "reason=upstream" in caplog.text


@pytest.mark.asyncio
async def test_http_status_text_is_never_logged(caplog):
    caplog.set_level("INFO")
    server = Server(
        lambda message: httpx.Response(404, extensions={"reason_phrase": b"UPSTREAM_DETAIL"})
    )
    with pytest.raises(McpError, match="not_found"):
        async with client(server):
            pytest.fail("failed initialization must not proceed")
    assert "reason=not_found" in caplog.text
    assert "UPSTREAM_DETAIL" not in caplog.text


@pytest.mark.asyncio
async def test_debug_logging_omits_transport_headers_and_reason(monkeypatch, caplog):
    caplog.set_level("DEBUG")
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *a, **kw: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.1.1.1", 443))],
    )
    deadline = monotonic() + 2
    transport = mcp_client._PinnedTransport(deadline)
    transport._http._pool._network_backend = httpcore.AsyncMockBackend(
        [
            b"HTTP/1.1 403 PRIVATE_REASON\r\n"
            b"Mcp-Session-Id: PRIVATE_SESSION\r\nContent-Length: 0\r\n\r\n"
        ]
    )
    with pytest.raises(McpError, match="forbidden"):
        async with McpClient(deadline, AnalysisTrace("mcp", 1), transport=transport):
            pytest.fail("unavailable endpoint must not be used")
    assert "reason=forbidden" in caplog.text
    assert "PRIVATE_REASON" not in caplog.text
    assert "PRIVATE_SESSION" not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status,reason",
    [
        (401, "forbidden"),
        (403, "forbidden"),
        (404, "not_found"),
        (429, "rate_limited"),
        (500, "upstream"),
        (302, "upstream"),
    ],
)
async def test_http_failures_stop_batch_without_retry_or_redirect(status, reason):
    def respond(msg):
        if msg["method"] == "tools/call":
            return httpx.Response(status, headers={"Location": "http://127.0.0.1/secret"})
        return None

    server = Server(respond)
    async with client(server) as mcp:
        with pytest.raises(McpError) as error:
            await mcp.search(ARGS)
        assert error.value.reason == reason
        with pytest.raises(McpError):
            await mcp.search(ARGS)
    assert len(server.requests) == 4


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kind",
    [
        "id",
        "batch",
        "request",
        "rpc",
        "both",
        "duplicate_key",
        "surrogate",
        "encoding",
        "bytes",
        "large",
        "session",
        "version",
        "sse_duplicate",
        "sse_truncated",
        "sse_many",
        "sse_request",
    ],
)
async def test_untrusted_protocol_and_stream_responses_are_rejected(kind, caplog):
    def respond(msg):
        if msg["method"] != "tools/call":
            return None
        body = {"jsonrpc": "2.0", "id": msg["id"], "result": {}}
        headers = {"Content-Type": "application/json"}
        if kind == "id":
            body["id"] = "3"
        elif kind == "batch":
            body = [body]
        elif kind == "request":
            body = {"jsonrpc": "2.0", "id": msg["id"], "method": "sampling/createMessage"}
        elif kind in {"rpc", "both"}:
            body["error"] = {"code": -1, "message": "SENSITIVE_SERVER_BODY"}
            if kind == "rpc":
                del body["result"]
        data = json.dumps(body).encode()
        if kind == "duplicate_key":
            data = b'{"jsonrpc":"2.0","id":3,"id":3,"result":{}}'
        elif kind == "surrogate":
            data = b'{"jsonrpc":"2.0","id":3,"result":{"text":"\\ud800"}}'
        elif kind == "bytes":
            data = b"\xff"
        elif kind == "large":
            data = b" " * (256 * 1024 + 1)
        elif kind == "encoding":
            headers["Content-Encoding"] = "gzip"
        elif kind == "session":
            headers["Mcp-Session-Id"] = "not-negotiated"
        elif kind == "version":
            headers["MCP-Protocol-Version"] = "2024-11-05"
        elif kind.startswith("sse_"):
            headers["Content-Type"] = "text/event-stream"
            data = b"data: " + data + b"\n\n"
            if kind == "sse_duplicate":
                data *= 2
            elif kind == "sse_truncated":
                data = data[:-1]
            elif kind == "sse_many":
                data = b": heartbeat\n\n" * 32 + data
            else:
                data = b'data: {"jsonrpc":"2.0","id":3,"method":"tools/call"}\n\n'
        return httpx.Response(200, headers=headers, stream=Chunks([data]))

    async with client(Server(respond)) as mcp:
        with pytest.raises(McpError) as error:
            await mcp.search(ARGS)
        assert error.value.reason == (
            "rpc_error" if kind == "rpc" else "capacity" if kind == "large" else "invalid_response"
        )
        assert "SENSITIVE_SERVER_BODY" not in str(error.value) + caplog.text


@pytest.mark.asyncio
async def test_tool_error_is_returned_and_six_call_cap_is_enforced():
    def respond(msg):
        if msg["method"] == "tools/call":
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": msg["id"],
                    "result": {"isError": True, "content": []},
                },
            )
        return None

    server = Server(respond)
    async with client(server) as mcp:
        for _ in range(6):
            assert (await mcp.search(ARGS))["isError"] is True
        with pytest.raises(McpError, match="capacity"):
            await mcp.search(ARGS)
    assert len(server.requests) == 9


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "bad",
    [
        {**ARGS, "url": "https://elsewhere"},
        {**ARGS, "limit": True},
        {**ARGS, "query": ""},
        {**ARGS, "limit": 20},
    ],
)
async def test_invalid_arguments_have_zero_call_requests(bad):
    server = Server()
    async with client(server) as mcp:
        with pytest.raises(McpError, match="invalid_arguments"):
            await mcp.search(bad)
    assert len(server.requests) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("interrupt", ["timeout", "cancel"])
async def test_half_stream_interrupt_closes_connection_and_releases_slot(monkeypatch, interrupt):
    slots = BoundedSemaphore(2)
    monkeypatch.setattr(mcp_client, "REQUEST_SLOTS", slots)
    stream = Chunks([b'data: {"jsonrpc":'], wait=True)

    def respond(msg):
        if msg["method"] == "tools/call":
            return httpx.Response(200, headers={"Content-Type": "text/event-stream"}, stream=stream)
        return None

    async with client(Server(respond), seconds=0.05 if interrupt == "timeout" else 2) as mcp:
        if interrupt == "timeout":
            with pytest.raises(McpError, match="deadline"):
                await mcp.search(ARGS)
        else:
            task = asyncio.create_task(mcp.search(ARGS))
            await stream.started.wait()
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            with pytest.raises(McpError, match="invalid_response"):
                await mcp.search(ARGS)
    assert stream.closed
    assert slots.acquire(blocking=False) and slots.acquire(blocking=False)
    assert not slots.acquire(blocking=False)


@pytest.mark.asyncio
async def test_queue_time_is_in_absolute_deadline(monkeypatch):
    slots = BoundedSemaphore(2)
    slots.acquire()
    slots.acquire()
    monkeypatch.setattr(mcp_client, "REQUEST_SLOTS", slots)
    server = Server()
    with pytest.raises(McpError, match="deadline"):
        async with client(server, seconds=0.02):
            pass
    assert server.requests == []
    slots.release()
    slots.release()
    assert slots.acquire(blocking=False) and slots.acquire(blocking=False)
    assert not slots.acquire(blocking=False)


@pytest.mark.asyncio
async def test_expired_budget_never_reaches_even_immediate_transport():
    server = Server()
    with pytest.raises(McpError, match="deadline"):
        async with client(server, seconds=-1):
            pass
    assert server.requests == []


@pytest.mark.asyncio
async def test_batch_cannot_be_reentered_or_reused():
    server = Server()
    mcp = client(server)
    async with mcp:
        with pytest.raises(McpError, match="invalid_response"):
            await mcp.__aenter__()
    with pytest.raises(McpError, match="invalid_response"):
        await mcp.__aenter__()
    assert len(server.requests) == 3


def test_stuck_dns_does_not_hold_the_worker_event_loop_open(monkeypatch):
    entered, release = Event(), Event()

    def resolve(*args, **kwargs):
        entered.set()
        release.wait(timeout=4)
        return []

    async def run():
        async with McpClient(monotonic() + 0.5, AnalysisTrace.disabled()):
            pytest.fail("unresolved destination cannot start a session")

    # Isolate resolver shutdown from the cost of loading local CA certificates.
    monkeypatch.setattr(
        httpx, "AsyncHTTPTransport", lambda **kw: httpx.MockTransport(lambda req: pytest.fail())
    )
    monkeypatch.setattr(socket, "getaddrinfo", resolve)
    started = monotonic()
    try:
        with pytest.raises(McpError, match="deadline"):
            asyncio.run(run())
        assert entered.is_set()
        assert monotonic() - started < 2
    finally:
        release.set()


@pytest.mark.asyncio
async def test_default_transport_pins_numeric_destination_preserves_host_and_tls(monkeypatch):
    server = Server()
    resolutions = []

    def resolve(host, port, **kwargs):
        resolutions.append((host, port))
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.1.1.1", 443))]

    async def serve(transport, request):
        assert request.url.host == "1.1.1.1"
        assert request.headers["Host"] == "www.kebiao.org"
        assert request.extensions["sni_hostname"] == "www.kebiao.org"
        assert transport._pool._ssl_context.verify_mode == ssl.CERT_REQUIRED
        assert transport._pool._ssl_context.check_hostname
        return await server(request)

    monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:1")
    monkeypatch.setenv("SSL_CERT_FILE", "/nonexistent-ambient-certificate")
    monkeypatch.setattr(socket, "getaddrinfo", resolve)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", serve)
    async with McpClient(monotonic() + 2, AnalysisTrace.disabled()) as mcp:
        await mcp.search(ARGS)
    assert resolutions == [("www.kebiao.org", 443)] * 4
    assert all("cookie" not in req.headers for req in server.requests)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "address",
    [
        "127.0.0.1",
        "10.0.0.1",
        "169.254.169.254",
        "0.0.0.0",
        "224.0.0.1",
        "192.0.2.1",
        "::1",
        "fe80::1",
        "ff02::1",
        "::ffff:1.1.1.1",
        "2002:0101:0101::1",
    ],
)
async def test_nonpublic_and_transition_destinations_are_never_connected(monkeypatch, address):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (
                socket.AF_INET6 if ":" in address else socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                (address, 443),
            )
        ],
    )

    async def reject(transport, request):
        pytest.fail("unsafe destination was connected")

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", reject)
    with pytest.raises(McpError, match="invalid_address"):
        async with McpClient(monotonic() + 2, AnalysisTrace.disabled()):
            pass


@pytest.mark.asyncio
async def test_dns_rebinding_stops_before_second_connection(monkeypatch):
    remaining = iter(["1.1.1.1", "127.0.0.1"])
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", (next(remaining), 443))
        ],
    )
    server = Server()

    async def serve(transport, request):
        return await server(request)

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", serve)
    with pytest.raises(McpError, match="invalid_address"):
        async with McpClient(monotonic() + 2, AnalysisTrace.disabled()):
            pass
    assert len(server.requests) == 1
