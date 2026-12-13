"""Bounded in-memory copies of learning photos for staged model requests."""

import io
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from push_kids.agent_processing.failures import StageFailure

MAX_PIXELS = 16_000_000
LONG_EDGE = 1056
JPEG_QUALITY = 56
MAX_ENCODED_BYTES = 2 * 1024 * 1024


def encode_learning_photo(path: Path, max_source_bytes: int) -> bytes:
    """Preserve the uploaded bytes while sending an upright, metadata-free RGB JPEG."""
    try:
        with path.open("rb") as source:
            raw = source.read(max_source_bytes + 1)
        if len(raw) > max_source_bytes:
            raise StageFailure("capacity", retryable=False)
        with Image.open(io.BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as image:
            if image.width * image.height > MAX_PIXELS:
                raise StageFailure("capacity", retryable=False)
            if getattr(image, "is_animated", False):
                raise StageFailure("unreadable", retryable=False)
            with ImageOps.exif_transpose(image) as upright:
                upright.thumbnail((LONG_EDGE, LONG_EDGE), Image.Resampling.LANCZOS)
                # A fresh canvas excludes EXIF, ICC, PNG text and source identity metadata.
                with Image.new("RGB", upright.size, "white") as canvas:
                    if "A" in upright.getbands() or "transparency" in upright.info:
                        with upright.convert("RGBA") as rgba:
                            canvas.paste(rgba, mask=rgba.getchannel("A"))
                    else:
                        canvas.paste(upright)
                    output = io.BytesIO()
                    canvas.save(output, format="JPEG", quality=JPEG_QUALITY, optimize=True)
                    encoded = output.getvalue()
        if len(encoded) > MAX_ENCODED_BYTES:
            raise StageFailure("capacity", retryable=False)
        return encoded
    except Image.DecompressionBombError:
        raise StageFailure("capacity", retryable=False) from None
    except (OSError, UnidentifiedImageError, ValueError):
        raise StageFailure("unreadable", retryable=False) from None
