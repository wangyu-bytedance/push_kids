"""Render the public, fictional TP-05 pages in an offline browser."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).with_name("pages.html")
SIZE = {"width": 1000, "height": 720}


def render(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=False)
    cases = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport=SIZE, device_scale_factor=1, offline=True)
        page.set_content(SOURCE.read_text(encoding="utf-8"))
        page.evaluate("document.fonts.ready")
        metadata = {"source_sha256": sha256(SOURCE.read_bytes()).hexdigest()}
        metadata.update(browser=browser.version, pixels=SIZE, cases=cases)
        digests = set()
        for article in page.locator("article").all():
            name = article.get_attribute("id")
            if not name or not article.evaluate(
                """el => {
                  const a = el.getBoundingClientRect()
                  return [...el.querySelectorAll('*')].every(item => {
                    if (item.closest('svg defs')) return true
                    const r = item.getBoundingClientRect()
                    return r.left >= a.left && r.right <= a.right &&
                      r.top >= a.top && r.bottom <= a.bottom
                  })
                }"""
            ):
                raise ValueError(f"page overflow or missing name: {name}")
            png = article.screenshot(animations="disabled")
            digest = sha256(png).hexdigest()
            if digest in digests or (output / f"{name}.png").exists():
                raise ValueError(f"duplicate: {name}")
            digests.add(digest)
            (output / f"{name}.png").write_bytes(png)
            case = cases.setdefault(name.split("-")[0], {"pages": []})
            case["pages"].append({"file": f"{name}.png", "sha256": digest})
            if name == "S32":
                case["selected_xywh_pixels"] = article.evaluate(
                    """el => {
                      const a = el.getBoundingClientRect()
                      const b = el.querySelector('#designated').getBoundingClientRect()
                      return [b.x-a.x, b.y-a.y, b.width, b.height].map(Math.round)
                    }"""
                )
        browser.close()
    assert list(cases) == [f"S{i:02d}" for i in range(1, 33)]
    for key, case in cases.items():
        names = [p["file"] for p in case["pages"]]
        assert names == (
            [f"{key}-1.png", f"{key}-2.png"] if key in {"S02", "S03"} else [f"{key}.png"]
        )
    (output / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"{len(cases)} cases, {len(digests)} distinct rendered pages")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("new_directory", type=Path)
    render(parser.parse_args().new_directory)
