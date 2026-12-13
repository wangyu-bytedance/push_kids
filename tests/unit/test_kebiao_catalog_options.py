"""Fixed-source, complete-set and disposable-cache contracts, without network access."""

import asyncio
import json

import httpx
import pytest
from push_kids.agent_processing import curriculum_options as catalog


def book(identity="upper", volume="上册", **changes):
    return {
        "edition_id": identity,
        "edition_name": "人教版",
        "stage": "primary",
        "subject": "数学",
        "grade": 1,
        "resource_type": "student_textbook",
        "volume": volume,
        **changes,
    }


def payload(rows=None, **meta):
    rows = [book(), book("lower", "下册")] if rows is None else rows
    return {
        "data": rows,
        "meta": {
            "total": len(rows),
            "data_version": "public-v1",
            "limit": 101,
            "offset": 0,
            **meta,
        },
    }


def parse(value):
    return catalog.parse_catalogue(json.dumps(value, ensure_ascii=False).encode(), "数学", 1)


def test_projection_groups_explicit_revisions_and_start_without_inventing_metadata():
    value = payload(
        [
            book(),
            book("lower", "下册"),
            book("new", "全一册", explicit_revision="2026年版"),
            book("first", "全一册", starting_grade="一年级"),
            book(
                "missing", None, edition_name="北师大版", secret="ignored", url="https://evil.test"
            ),
        ]
    )
    options = parse(value)
    assert options.total_count == 4
    paired = next(item for item in options.items if set(item.available_volumes) == {"上册", "下册"})
    assert paired.source_edition_ids == ("lower", "upper")
    assert paired.explicit_revision is None and paired.starting_grade is None
    assert len({item.option_id for item in options.items}) == 4
    unknown = next(item for item in options.items if item.edition_name == "北师大版")
    assert unknown.available_volumes == (None,)
    assert (
        "secret" not in options.model_dump_json() and "evil.test" not in options.model_dump_json()
    )
    value["data"].reverse()
    assert parse(value) == options


@pytest.mark.parametrize(
    "value",
    [
        payload(total=3),
        payload(total=101),
        payload(offset=1),
        payload(data_version=""),
        payload([book(grade=2)]),
        payload([book(subject="语文")]),
        payload([book(stage="junior")]),
        payload([book(resource_type="teacher_book")]),
        payload([book(), book("upper", "下册")]),
        payload([book(edition_name="<script>")]),
        payload([book(edition_name="https://evil.test")]),
        payload([book(grade=True)]),
        {"data": [], "meta": {}},
    ],
)
def test_incomplete_malformed_or_scope_mismatched_catalogues_fail(value):
    with pytest.raises(catalog.CatalogUnavailable):
        parse(value)


def test_source_and_output_byte_budgets_and_hundred_row_cap():
    hundred = payload([book(str(i), edition_name=f"版本{i}") for i in range(100)])
    result = parse(hundred)
    assert len(result.items) == 100 and len(result.model_dump_json().encode()) < 65536
    with pytest.raises(catalog.CatalogUnavailable):
        parse(payload([book(str(i)) for i in range(101)]))
    with pytest.raises(catalog.CatalogUnavailable):
        catalog.parse_catalogue(b" " * (256 * 1024 + 1), "数学", 1)
    # Each row is valid but their combined public projection exceeds 64 KiB.
    with pytest.raises(catalog.CatalogUnavailable):
        parse(
            payload(
                [
                    book(
                        str(i),
                        edition_name="版" * 78 + str(i),
                        explicit_revision="修" * 80,
                        starting_grade="起" * 20,
                    )
                    for i in range(100)
                ]
            )
        )


def test_fixed_source_request_cache_expiry_and_source_failure(monkeypatch):
    requests = []

    def handler(request):
        requests.append(request)
        assert request.method == "GET"
        assert str(request.url).split("?")[0] == catalog.CATALOG_URL
        assert dict(request.url.params) == {
            "stage": "primary",
            "subject": "数学",
            "grade": "1",
            "resource_type": "student_textbook",
            "limit": "101",
            "offset": "0",
        }
        assert request.content == b"" and "authorization" not in request.headers
        assert request.headers["accept-encoding"] == "identity"
        return httpx.Response(200, json=payload())

    source = catalog.KebiaoCatalog(transport=httpx.MockTransport(handler))
    clock = [10.0]
    monkeypatch.setattr(catalog, "monotonic", lambda: clock[0])
    first = source.read("数学", 1)
    assert first.total_count == 1
    assert source.read("数学", 1) == first and len(requests) == 1
    clock[0] = 610
    assert source.peek("数学", 1) is None
    assert source.read("数学", 1) == first and len(requests) == 2
    for subject, grade in [("私有儿童文字", 1), ("数学", 7), ("数学", True)]:
        with pytest.raises(ValueError):
            source.read(subject, grade)
    assert len(requests) == 2


@pytest.mark.parametrize("status", [302, 404, 500, 503])
def test_redirects_and_http_errors_do_not_retry(status):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(status, headers={"Location": "https://evil.test/private"})

    source = catalog.KebiaoCatalog(transport=httpx.MockTransport(handler))
    with pytest.raises(catalog.CatalogUnavailable):
        source.read("数学", 1)
    assert len(requests) == 1 and source.peek("数学", 1) is None


def test_total_deadline_and_stream_byte_cap(monkeypatch):
    calls = []

    async def delayed(request):
        calls.append(request)
        await asyncio.Event().wait()

    monkeypatch.setattr(catalog, "TIMEOUT_SECONDS", 0.01)
    source = catalog.KebiaoCatalog(transport=httpx.MockTransport(delayed))
    with pytest.raises(catalog.CatalogUnavailable):
        source.read("数学", 1)
    assert len(calls) == 1
    source = catalog.KebiaoCatalog(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, content=b"x" * (catalog.MAX_BYTES + 1))
        )
    )
    with pytest.raises(catalog.CatalogUnavailable):
        source.read("数学", 1)


def test_cache_is_bounded_even_if_the_public_mapping_expands(monkeypatch):
    def handler(request):
        grade = int(request.url.params["grade"])
        return httpx.Response(200, json=payload([book(grade=grade)]))

    source = catalog.KebiaoCatalog(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(catalog, "MAX_CACHE_KEYS", 2)
    for grade in (1, 2, 3):
        source.read("数学", grade)
    assert len(source._cache) == 2
    assert source.peek("数学", 1) is None
    assert source.peek("数学", 2) is not None


@pytest.mark.parametrize("failure", [False, True])
def test_same_key_singleflight_shares_success_or_failure_and_releases_producer(
    monkeypatch, failure
):
    from concurrent.futures import Future, ThreadPoolExecutor
    from threading import Event, Lock

    started, release, joined = Event(), Event(), Event()
    gate = Lock()
    waiters = [0]
    calls = []

    class ObservedFuture(Future):
        def result(self, timeout=None):
            with gate:
                waiters[0] += 1
                if waiters[0] == 3:
                    joined.set()
            return super().result(timeout)

    monkeypatch.setattr(catalog, "Future", ObservedFuture)

    async def handler(request):
        calls.append(request)
        started.set()
        assert await asyncio.to_thread(release.wait, 5)
        return httpx.Response(503 if failure else 200, json=payload())

    source = catalog.KebiaoCatalog(transport=httpx.MockTransport(handler))
    with ThreadPoolExecutor(max_workers=4) as executor:
        pending = [executor.submit(source.read, "数学", 1) for _ in range(4)]
        try:
            assert started.wait(5) and joined.wait(5)
        finally:
            release.set()
        if failure:
            for future in pending:
                with pytest.raises(catalog.CatalogUnavailable):
                    future.result(5)
        else:
            results = [future.result(5) for future in pending]
            assert all(result == results[0] for result in results)
    assert len(calls) == 1 and not source._flights
    if failure:
        assert source.peek("数学", 1) is None
        # A later explicit retry elects a fresh producer rather than reusing failure.
        source._transport = httpx.MockTransport(lambda request: httpx.Response(200, json=payload()))
        assert source.read("数学", 1).status == "ok"


def test_singleflight_different_keys_can_fetch_concurrently():
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    barrier = Barrier(2)

    async def handler(request):
        await asyncio.to_thread(barrier.wait, 5)
        row = book(subject=request.url.params["subject"], grade=int(request.url.params["grade"]))
        return httpx.Response(200, json=payload([row]))

    source = catalog.KebiaoCatalog(transport=httpx.MockTransport(handler))
    with ThreadPoolExecutor(max_workers=2) as executor:
        pending = [executor.submit(source.read, subject, 1) for subject in ("数学", "英语")]
        assert all(future.result(10).status == "ok" for future in pending)
    assert not source._flights and len(source._cache) == 2


def test_singleflight_wait_and_pending_key_capacity_are_bounded(monkeypatch):
    from concurrent.futures import Future

    source = catalog.KebiaoCatalog()
    pending = Future()
    source._flights[("数学", 1)] = pending
    monkeypatch.setattr(catalog, "TIMEOUT_SECONDS", 0.01)
    with pytest.raises(catalog.CatalogUnavailable):
        source.read("数学", 1)
    assert not pending.done()  # A follower cannot cancel the elected producer.
    monkeypatch.setattr(catalog, "MAX_CACHE_KEYS", 1)
    with pytest.raises(catalog.CatalogUnavailable):
        source.read("英语", 1)
    assert len(source._flights) == 1 and not source._cache


def test_stream_budget_stops_at_the_first_excess_chunk_and_rejects_compression():
    reads = []

    class LargeStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            for index in range(1000):
                reads.append(index)
                yield b"x" * 8192

    source = catalog.KebiaoCatalog(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, stream=LargeStream()))
    )
    with pytest.raises(catalog.CatalogUnavailable):
        source.read("数学", 1)
    assert len(reads) == 33  # 256 KiB accepted plus one fixed 8 KiB rejection chunk.
    reads.clear()
    source = catalog.KebiaoCatalog(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200, stream=LargeStream(), headers={"Content-Encoding": "gzip"}
            )
        )
    )
    with pytest.raises(catalog.CatalogUnavailable):
        source.read("数学", 1)
    assert not reads  # No compressed bytes are read or decoded.
