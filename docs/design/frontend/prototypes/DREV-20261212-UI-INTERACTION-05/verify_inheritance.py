"""Verify unchanged review assets by their recorded hashes and live screenshot pixels."""

import hashlib
import io
import json
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
OLD_REV = "DREV-20261212-UI-INTERACTION-04"
OLD = HERE.parent / OLD_REV
FIXED_HTML = "dd2dacb9f7aea7c287c86c1e0bf9947943b0b328c613cc663d9a671a4eb777e8"
FIXED_TEMPLATE = "f4eb780f4df8ee88aba893ae33e040042ec9419f2977a98af1cd0da1e9b7592c"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(page, *, end=False):
    page.bring_to_front()
    page.evaluate("document.activeElement.blur();window.scrollTo(0,0)")
    page.evaluate(
        "end=>{const m=document.querySelector('main');m.scrollTop=end?m.scrollHeight:0}", end
    )
    page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
    return Image.open(io.BytesIO(page.screenshot(animations="disabled"))).convert("RGB")


def verify():
    assert digest(OLD / "index.html") == FIXED_HTML
    assert digest(OLD / "source.html") == FIXED_TEMPLATE
    hashes = []
    for ui in ("UI-001", "UI-019"):
        manifest = ROOT / "docs/design/frontend/snapshots" / ui / OLD_REV / "APPROVAL.md"
        text = manifest.read_text()
        assert "- Status: AWAITING_APPROVAL" in text
        for line in text.splitlines():
            if not line.startswith("| ") or ".png |" not in line:
                continue
            cells = [x.strip() for x in line.split("|")[1:-1]]
            path = manifest.parent / cells[0]
            assert digest(path) == cells[4], path
            hashes.append({"path": str(path.relative_to(ROOT)), "sha256": cells[4]})
    checks, errors, requests = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for width, height in ((390, 844), (430, 932)):
            pages = [
                browser.new_page(viewport={"width": width, "height": height}) for _ in range(2)
            ]
            pairs = ((pages[0], OLD / "index.html"), (pages[1], HERE / "index.html"))
            for page, path in pairs:
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on(
                    "request",
                    lambda req: (
                        requests.append(req.url)
                        if not req.url.startswith(("file:", "data:"))
                        else None
                    ),
                )
                page.goto(path.as_uri() + f"?export&width={width}")
            scenes = pages[0].evaluate("preview.scenes.filter(s=>s[3]!=='today')")
            themes = pages[0].evaluate("THEMES.map(t=>t.id)")
            for theme in themes:
                for scene, _, _, _, _ in scenes:
                    for page in pages:
                        page.evaluate("([s,t])=>preview.show(s,t)", [scene, theme])
                        page.evaluate("document.fonts.ready")
                        page.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
                        page.evaluate(
                            "new Promise(resolve=>requestAnimationFrame(()=>"
                            "requestAnimationFrame(resolve)))"
                        )
                        page.evaluate("document.activeElement.blur();window.scrollTo(0,0)")
                    left, right = [capture(page) for page in pages]
                    assert ImageChops.difference(left, right).getbbox() is None, (
                        width,
                        theme,
                        scene,
                        "top pixels differ",
                    )
                    checks.append({"width": width, "theme": theme, "scene": scene, "view": "top"})
                    extra = pages[0].evaluate(
                        "!preview.view().modal && document.querySelector('main').scrollHeight "
                        "> document.querySelector('main').clientHeight + 8"
                    )
                    if extra:
                        for page in pages:
                            page.evaluate(
                                "document.querySelector('main').scrollTop="
                                "document.querySelector('main').scrollHeight"
                            )
                        left, right = [capture(page, end=True) for page in pages]
                        assert ImageChops.difference(left, right).getbbox() is None, (
                            width,
                            theme,
                            scene,
                            "continuation pixels differ",
                        )
                        checks.append(
                            {"width": width, "theme": theme, "scene": scene, "view": "end"}
                        )
            for page in pages:
                page.close()
            print(f"{width}x{height}: unchanged-host pixels match", flush=True)
        browser.close()
    assert not errors, errors
    assert not requests, requests
    report = {
        "status": "PASS_UNAPPROVED_INHERITANCE_ONLY",
        "old_html_sha256": FIXED_HTML,
        "old_source_sha256": FIXED_TEMPLATE,
        "old_png_hashes_verified": len(hashes),
        "unchanged_scenes": len(scenes),
        "pixel_comparisons": len(checks),
        "pixel_checks": checks,
        "hash_checks": hashes,
        "runtime_errors": errors,
        "external_requests": requests,
        "approval": "AWAITING_APPROVAL",
        "native_device": "NOT_RUN",
    }
    (HERE / "inheritance-results.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    print(f"PASS: {len(hashes)} hashes; {len(checks)} pixel comparisons", flush=True)


if __name__ == "__main__":
    verify()
