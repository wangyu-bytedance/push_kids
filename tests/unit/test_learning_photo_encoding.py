import asyncio
import base64
import io
from hashlib import sha256
from threading import Event
from time import monotonic
from types import SimpleNamespace

import pytest
from PIL import Image, PngImagePlugin
from push_kids.agent_processing.failures import StageFailure
from push_kids.agent_processing.stage_contracts import MatchingResult
from push_kids.agent_processing.stage_provider import StagedArkProvider
from push_kids.agent_processing.telemetry import AnalysisTrace
from push_kids.platform.config import Settings


def request_image(monkeypatch, path, *, max_bytes=10 * 1024 * 1024):
    requests = []

    class Client:
        def __init__(self, **kwargs):
            self.responses = self
            self.http_client = kwargs["http_client"]

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            await self.http_client.aclose()

        async def create(self, **kwargs):
            requests.append(kwargs)
            return SimpleNamespace(
                status="completed",
                usage=None,
                output_text='{"decisions":[{"candidate":"i0","match":null,"uncertain":false}]}',
            )

    monkeypatch.setattr("push_kids.agent_processing.stage_provider.AsyncOpenAI", Client)
    provider = StagedArkProvider(Settings(ARK_API_KEY="synthetic", upload_max_bytes=max_bytes))
    asyncio.run(
        provider.generate_stage(
            "match",
            "instructions",
            {"safe": "text"},
            MatchingResult,
            [("m1", path)] if path else [],
            monotonic() + 3,
            AnalysisTrace.disabled(),
        )
    )
    return requests[0]


def image_bytes(request):
    content = request["input"][0]["content"]
    assert content[1] == {"type": "input_text", "text": "材料短编号 m1"}
    url = content[2]["image_url"]
    assert url.startswith("data:image/jpeg;base64,")
    return base64.b64decode(url.split(",", 1)[1])


def test_photo_request_is_bounded_jpeg_and_original_keeps_digest(monkeypatch, tmp_path):
    path = tmp_path / "photo.png"
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("private-child", "private-sentinel")
    Image.effect_noise((2200, 2800), 40).save(path, pnginfo=metadata)
    original = path.read_bytes()
    request = request_image(monkeypatch, path)
    raw = image_bytes(request)
    with Image.open(io.BytesIO(raw)) as decoded:
        assert decoded.format == "JPEG"
        assert decoded.mode == "RGB"
        assert decoded.size == (830, 1056)
        assert not decoded.getexif()
        assert "private-child" not in decoded.info
    assert len(raw) < len(original) // 4
    assert b"private-sentinel" not in raw
    assert sha256(path.read_bytes()).digest() == sha256(original).digest()
    assert request["store"] is False


def test_exif_rotation_is_applied_and_small_photo_is_not_upscaled(monkeypatch, tmp_path):
    path = tmp_path / "rotated.jpg"
    exif = Image.Exif()
    exif[274] = 6
    exif[315] = "private-sentinel"
    Image.new("RGB", (30, 50), "red").save(path, exif=exif)
    raw = image_bytes(request_image(monkeypatch, path))
    with Image.open(io.BytesIO(raw)) as decoded:
        assert decoded.size == (50, 30)
        assert not decoded.getexif()
    assert b"private-sentinel" not in raw


@pytest.mark.parametrize("mode,color", [("RGBA", (255, 0, 0, 0)), ("LA", (0, 0))])
def test_transparent_background_becomes_white(monkeypatch, tmp_path, mode, color):
    path = tmp_path / "transparent.png"
    Image.new(mode, (50, 40), color).save(path)
    with Image.open(io.BytesIO(image_bytes(request_image(monkeypatch, path)))) as decoded:
        assert decoded.size == (50, 40)
        assert min(decoded.getpixel((20, 20))) >= 250


def test_palette_transparency_becomes_white(monkeypatch, tmp_path):
    path = tmp_path / "palette.png"
    source = Image.new("P", (40, 40), 0)
    source.save(path, transparency=0)
    with Image.open(io.BytesIO(image_bytes(request_image(monkeypatch, path)))) as decoded:
        assert min(decoded.getpixel((20, 20))) >= 250


@pytest.mark.parametrize(
    "kind,reason",
    [("broken", "unreadable"), ("missing", "unreadable"), ("pixels", "capacity")],
)
def test_invalid_or_oversized_photo_is_safe_before_network(
    monkeypatch, tmp_path, caplog, kind, reason
):
    path = tmp_path / "private-sentinel.jpg"
    if kind == "broken":
        path.write_bytes(b"private-sentinel corrupt image")
    elif kind == "pixels":
        Image.new("RGB", (4001, 4000), "white").save(path)
    calls = []

    def should_not_create(**kwargs):
        calls.append(kwargs)
        raise AssertionError("invalid image reached model client")

    monkeypatch.setattr("push_kids.agent_processing.stage_provider.AsyncOpenAI", should_not_create)
    with pytest.raises(StageFailure) as caught:
        request_image_no_mock(path)
    assert caught.value.reason == reason
    assert caught.value.retryable is False
    assert calls == []
    assert "private-sentinel" not in str(caught.value) + caplog.text


def request_image_no_mock(path):
    return asyncio.run(
        StagedArkProvider(Settings(ARK_API_KEY="synthetic")).generate_stage(
            "match",
            "instructions",
            {},
            MatchingResult,
            [("m1", path)],
            monotonic() + 3,
            AnalysisTrace.disabled(),
        )
    )


def test_source_byte_limit_is_checked_before_decoding(monkeypatch, tmp_path):
    path = tmp_path / "large.png"
    Image.new("RGB", (20, 20), "white").save(path)
    with pytest.raises(StageFailure, match="capacity"):
        request_image(monkeypatch, path, max_bytes=20)


def test_plain_text_does_not_acquire_an_image(monkeypatch):
    request = request_image(monkeypatch, None)
    assert request["input"][0]["content"] == [{"type": "input_text", "text": '{"safe": "text"}'}]


def test_cancelled_encoding_keeps_capacity_until_worker_finishes(monkeypatch, tmp_path):
    entered, finish, completed = Event(), Event(), Event()

    class Slots:
        releases = 0

        def acquire(self, blocking=False):
            return True

        def release(self):
            assert completed.is_set()
            self.releases += 1

    slots = Slots()

    def blocking_encoding(*args):
        entered.set()
        try:
            assert finish.wait(2)
            return b"unused"
        finally:
            completed.set()

    def should_not_create(**kwargs):
        raise AssertionError("cancelled encoding started a network request")

    monkeypatch.setattr("push_kids.agent_processing.stage_provider._REQUEST_SLOTS", slots)
    monkeypatch.setattr(
        "push_kids.agent_processing.stage_provider.encode_learning_photo", blocking_encoding
    )
    monkeypatch.setattr("push_kids.agent_processing.stage_provider.AsyncOpenAI", should_not_create)

    async def scenario():
        task = asyncio.create_task(
            StagedArkProvider(Settings(ARK_API_KEY="synthetic")).generate_stage(
                "match",
                "",
                {},
                MatchingResult,
                [("m1", tmp_path / "page")],
                monotonic() + 3,
                AnalysisTrace.disabled(),
            )
        )
        try:
            assert await asyncio.to_thread(entered.wait, 1)
            task.cancel()
            await asyncio.sleep(0)
            task.cancel()
            await asyncio.sleep(0)
            assert not task.done() and slots.releases == 0
        finally:
            finish.set()
            results = await asyncio.gather(task, return_exceptions=True)
        assert isinstance(results[0], asyncio.CancelledError)

    asyncio.run(scenario())
    assert slots.releases == 1
