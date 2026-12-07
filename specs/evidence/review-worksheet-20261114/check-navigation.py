"""Detect native back chevron and title in the simulator PNG, outside the WXML body."""

import argparse
import json
from pathlib import Path

from PIL import Image


def glyphs(image, box: tuple[int, int, int, int], foreground: str) -> int:
    return sum(
        ((max(pixel) < 75) if foreground == "black" else (min(pixel) > 225))
        for pixel in image.crop(box).getdata()
    )


def measure(path: Path, screenshot: Path, foreground: str) -> dict:
    geometry = json.loads(path.read_text())
    capsule = geometry["capsule"]
    logical_width = geometry.get("window", geometry.get("screen"))["screenWidth"]
    with Image.open(screenshot) as loaded:
        image = loaded.convert("RGB")
        scale = image.width / logical_width

        def box(x0, y0, x1, y1):
            return tuple(round(n * scale) for n in (x0, y0, x1, y1))

        middle = (capsule["top"] + capsule["bottom"]) / 2
        back = glyphs(image, box(7, middle - 11, 26, middle + 11), foreground)
        title = glyphs(
            image,
            box(logical_width / 2 - 41, middle - 9, logical_width / 2 + 41, middle + 9),
            foreground,
        )
    return {
        "name": screenshot.stem,
        "back_foreground_pixels": back,
        "title_foreground_pixels": title,
        "present": back >= 12 * scale**2 and title >= 42 * scale**2,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--registry", type=Path, required=True)
    args = parser.parse_args()
    fore = json.loads(args.registry.read_text())
    rows = []
    for geom in sorted(args.capture.glob("*.json")):
        if geom.name == "summary.json" or "-today-" in geom.stem:
            continue
        image = geom.with_suffix(".png")
        if not image.is_file():
            continue
        raw = json.loads(geom.read_text())
        if raw["route"] != "pages/review-worksheet/index":
            continue
        rows.append(measure(geom, image, fore[raw["theme"]]))
    print(json.dumps(rows, indent=2))
    if not rows or any(not row["present"] for row in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
