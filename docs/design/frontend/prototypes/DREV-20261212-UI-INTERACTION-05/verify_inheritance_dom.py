"""Bounded supplemental check after an intermittent full pixel comparison failure."""

import io
import json

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
from verify_inheritance import FIXED_HTML, FIXED_TEMPLATE, HERE, OLD, OLD_REV, ROOT, digest


def verify():
    assert digest(OLD / "index.html") == FIXED_HTML
    assert digest(OLD / "source.html") == FIXED_TEMPLATE
    hashes = 0
    for ui in ("UI-001", "UI-019"):
        manifest = ROOT / "docs/design/frontend/snapshots" / ui / OLD_REV / "APPROVAL.md"
        for line in manifest.read_text().splitlines():
            if line.startswith("| ") and ".png |" in line:
                cells = [cell.strip() for cell in line.split("|")[1:-1]]
                assert digest(manifest.parent / cells[0]) == cells[4]
                hashes += 1
    checks, errors, requests = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for width, height in ((390, 844), (430, 932)):
            pages = []
            for path in (OLD / "index.html", HERE / "index.html"):
                page = browser.new_page(viewport={"width": width, "height": height})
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
                pages.append(page)
            scenes = pages[0].evaluate("preview.scenes.filter(s=>s[3]!=='today')")
            themes = pages[0].evaluate("THEMES.map(t=>t.id)")
            for theme in themes:
                for scene, *_ in scenes:
                    values = []
                    for page in pages:
                        page.evaluate("([s,t])=>preview.show(s,t)", [scene, theme])
                        values.append(page.evaluate("document.querySelector('main').outerHTML"))
                    assert values[0] == values[1], (width, theme, scene)
                    checks.append([width, theme, scene])
            for page in pages:
                page.close()
        # Fresh, isolated pages reproduce only the last failing scenario once.
        pixels = []
        for path in (OLD / "index.html", HERE / "index.html"):
            page = browser.new_page(viewport={"width": 430, "height": 932})
            page.goto(path.as_uri() + "?export&width=430&scene=S09-photo&theme=midnight")
            page.evaluate("document.fonts.ready")
            page.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
            pixels.append(Image.open(io.BytesIO(page.screenshot())).convert("RGB"))
            page.close()
        bbox = ImageChops.difference(*pixels).getbbox()
        browser.close()
    assert not errors and not requests
    report = {
        "status": "PARTIAL",
        "approval": "APPROVED_SPEC05_DREV05_COMBINATION_ONLY",
        "old_png_hashes_verified": hashes,
        "unchanged_host_dom_comparisons": len(checks),
        "dom_checks": checks,
        "full_pixel_run": {
            "390x844": "PASS_ALL_UNCHANGED_SCENES_AND_CONTINUATIONS",
            "430x932": "FAIL_INTERMITTENT_MIDNIGHT_S09_PHOTO_TOP",
            "root_cause": "NOT_PROVEN; no further whole-matrix retries",
        },
        "isolated_430_midnight_S09_photo_bbox": bbox,
        "isolated_pixel_result": "PASS" if bbox is None else "FAIL",
        "external_requests": requests,
        "runtime_errors": errors,
        "native_device": "NOT_RUN",
    }
    (HERE / "inheritance-results.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps({key: val for key, val in report.items() if key != "dom_checks"}))


if __name__ == "__main__":
    verify()
