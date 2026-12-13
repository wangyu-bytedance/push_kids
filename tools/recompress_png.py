"""Recompress local PNG image data without changing scanlines or other chunks."""

import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path


def recompress(path: Path) -> dict[str, object]:
    before = path.read_bytes()
    if before[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a PNG: {path}")
    chunks = []
    offset = 8
    while offset < len(before):
        size = struct.unpack(">I", before[offset : offset + 4])[0]
        kind = before[offset + 4 : offset + 8]
        data = before[offset + 8 : offset + 8 + size]
        crc = struct.unpack(">I", before[offset + 8 + size : offset + 12 + size])[0]
        if zlib.crc32(kind + data) != crc:
            raise ValueError(f"Invalid PNG chunk: {path}")
        chunks.append((kind, data, before[offset : offset + 12 + size]))
        offset += size + 12
    original = b"".join(data for kind, data, _ in chunks if kind == b"IDAT")
    scanlines = zlib.decompress(original)
    compressed = zlib.compress(scanlines, level=9)
    assert zlib.decompress(compressed) == scanlines
    image_chunk = (
        struct.pack(">I", len(compressed))
        + b"IDAT"
        + compressed
        + struct.pack(">I", zlib.crc32(b"IDAT" + compressed))
    )
    parts = [before[:8]]
    emitted = False
    for kind, _, raw in chunks:
        if kind != b"IDAT":
            parts.append(raw)
        elif not emitted:
            parts.append(image_chunk)
            emitted = True
    after = b"".join(parts)
    if len(after) < len(before):
        path.write_bytes(after)
    else:
        after = before
    return {
        "path": str(path),
        "before_bytes": len(before),
        "after_bytes": len(after),
        "saved_bytes": len(before) - len(after),
        "before_sha256": hashlib.sha256(before).hexdigest(),
        "after_sha256": hashlib.sha256(after).hexdigest(),
        "scanlines_sha256": hashlib.sha256(scanlines).hexdigest(),
        "non_image_chunks": "unchanged byte-for-byte",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs="+")
    print(json.dumps([recompress(path) for path in parser.parse_args().paths], indent=2))
