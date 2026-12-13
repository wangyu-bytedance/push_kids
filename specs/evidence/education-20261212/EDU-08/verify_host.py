"""Compare the two pending offline designs, including the selected-mode swap."""

import hashlib
import io
import json
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
FRONTEND = ROOT / "docs/design/frontend"
LEARNING = "DREV-20261212-EDU-LEARNING-01"
MISTAKES = "DREV-20261212-EDU-MISTAKES-01"
GEOMETRY = """selectors=>selectors.map(s=>{
 const r=document.querySelector(s).getBoundingClientRect();
 return [r.x,r.y,r.width,r.height]
})"""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def differences(left, right, rectangle):
    diff = ImageChops.difference(left.crop(rectangle), right.crop(rectangle))
    return sum(pixel != (0, 0, 0) for pixel in diff.getdata())


def compare(browser, width, height):
    files, images, rects = {}, [], []
    for rev, folder, query, selectors in (
        (LEARNING, "UI-001", f"width={width}", ["header", ".intro", ".chip", ".seg", "footer"]),
        (
            MISTAKES,
            "UI-019",
            f"w={width}&scene=input",
            ["#brand", "header", ".chip", ".seg", "nav"],
        ),
    ):
        source = FRONTEND / "prototypes" / rev / "index.html"
        page = browser.new_page(viewport={"width": width, "height": height}, offline=True)
        page.goto(f"{source.as_uri()}?export&{query}")
        if rev == LEARNING:
            page.evaluate("reset('entry')")
        page.evaluate("document.fonts.ready")
        page.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
        rects.append(page.evaluate(GEOMETRY, selectors + [".seg button", ".seg button+button"]))
        assert page.locator(".seg [aria-pressed=true]").inner_text() == (
            "学习内容" if rev == LEARNING else "错题"
        )
        files[str(source.relative_to(ROOT))] = digest(source)
        actual = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
        images.append(actual)
        filename = (
            f"original-entry-{width}x{height}.png" if rev == LEARNING else f"input-{width}.png"
        )
        path = FRONTEND / "snapshots" / folder / rev / filename
        expected = Image.open(path).convert("RGB")
        files[str(path.relative_to(ROOT))] = digest(path)
        assert not ImageChops.difference(expected, actual).getbbox(), path
        if rev == MISTAKES:
            # Change only aria-pressed in memory to compare the segment's paint.
            page.evaluate("""document.querySelectorAll('.seg button').forEach(
                (b,i)=>b.setAttribute('aria-pressed',i===0))""")
            same_mode = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
        page.close()
    regions = {
        "header": differences(*images, (0, 0, width, 132)),
        "tabs": differences(*images, (0, height - 106, width, height)),
        "mode_normalized_segment": differences(images[0], same_mode, (0, 132, width, 182)),
    }
    print(width, rects, regions)
    assert rects[0] == rects[1] and not any(regions.values())
    return dict(inputs=files, rectangles=rects[0], changed_pixels=regions)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        report = {w: compare(browser, w, h) for w, h in ((390, 844), (430, 932))}
        browser.close()
    (HERE / "host.json").write_text(json.dumps(report, indent=2) + "\n")
