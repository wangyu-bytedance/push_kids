"""Build the offline prototype and capture the candidate design matrix."""

import base64
import hashlib
import json
import subprocess
from pathlib import Path
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
REVISION = HERE.name
OUT = HERE.parents[1] / "snapshots" / "UI-001" / REVISION
TASK = "specs/active/FEAT-001-FEAT-014-KNOWLEDGE-EXAM-QUESTIONS.md"
GLYPHS = (
    "book",
    "calendar",
    "chart",
    "check",
    "clock",
    "close",
    "cloud-off",
    "image",
    "info",
    "list",
    "more",
    "note",
    "sliders",
    "sparkle",
    "sprout",
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    themes, glyphs = json.loads(
        subprocess.check_output(
            [
                "node",
                "-p",
                "JSON.stringify([require('./apps/miniprogram/presentation/theme/registry')"
                ".listThemes(), require('./apps/miniprogram/presentation/theme/glyphs')])",
            ],
            cwd=ROOT,
            text=True,
        )
    )
    policy = json.loads((ROOT / "tools/frontend_viewports.json").read_text())
    baseline = policy["current"]
    sizes = policy["byBaseline"][baseline]
    art = {}
    for theme in themes:
        if asset := theme["assets"]["hero"]:
            image = (ROOT / "apps/miniprogram" / asset.lstrip("/")).read_bytes()
            art[theme["id"]] = "data:image/jpeg;base64," + base64.b64encode(image).decode()
    source = (HERE / "source.html").read_text()
    values = {
        "THEMES": [{key: item[key] for key in ("id", "name", "tokens")} for item in themes],
        "SIZES": sizes,
        "ART": art,
        "GLYPHS": {key: glyphs[key] for key in GLYPHS},
    }
    for key, value in values.items():
        source = source.replace(f"__{key}__", json.dumps(value, ensure_ascii=False))
    preview = HERE / "index.html"
    preview.write_text(source)
    return preview, [theme["id"] for theme in themes], sizes, baseline


GEOMETRY = """() => {
    const phone = document.querySelector(".phone");
    const { width, height } = phone.getBoundingClientRect();
    const targets = [...phone.querySelectorAll("button,summary,textarea")]
      .filter(control => !control.closest("[inert]") && control.getClientRects().length)
      .map(control => [control.textContent.trim(), control.getBoundingClientRect()]);
    return {
      size: width === innerWidth && height === innerHeight,
      overflow: phone.scrollWidth > phone.clientWidth
        || document.querySelector(".mini-main").scrollWidth > phone.clientWidth
        || document.documentElement.scrollWidth > innerWidth,
      small: targets.filter(([, box]) => box.width < 44 || box.height < 44).map(([label]) => label)
    };
}"""

CONTRAST = """() => {
    const nodes = document.querySelectorAll(".content-list li, .point-tests li span, "
      + ".review-brief dt, .review-brief dd, "
      + ".question h3, .question-topic, .solution p, .notice p, .notice h3, .link-meta, "
      + ".sheet label, .sheet .meta, .btn, .text-btn");
    const channels = color => color.match(/[\\d.]+/g).map(Number);
    const value = colors => colors.slice(0, 3).map(n => {
      const x = n / 255;
      return x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4;
    }).reduce((sum, n, i) => sum + n * [.2126, .7152, .0722][i], 0);
    const opaque = color => {
      const parts = channels(color);
      return parts.length === 3 || parts[3] === 1;
    };
    const visible = [...nodes].filter(node =>
      node.getClientRects().length && !node.closest("[inert]")
    );
    return Math.min(...visible.map(node => {
        const ink = value(channels(getComputedStyle(node).color));
        let surface = node;
        while (!opaque(getComputedStyle(surface).backgroundColor)) surface = surface.parentElement;
        const paper = value(channels(getComputedStyle(surface).backgroundColor));
        return (Math.max(ink, paper) + .05) / (Math.min(ink, paper) + .05);
      }));
}"""


def capture(preview, themes, sizes):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    minimum = 21.0
    with sync_playwright() as play:
        browser = play.chromium.launch()
        for width, height in sizes.items():
            page = browser.new_page(viewport={"width": int(width), "height": height})
            faults = []
            page.on("pageerror", lambda error, faults=faults: faults.append(str(error)))
            page.goto(preview.as_uri())
            scenes = page.locator("#scene option").evaluate_all(
                "options => options.map(item => item.value)"
            )
            for theme in themes:
                for scene in scenes:
                    query = urlencode({"export": 1, "theme": theme, "size": width, "scene": scene})
                    page.goto(f"{preview.as_uri()}?{query}", wait_until="load")
                    page.locator("#phone .mini-main").wait_for()
                    page.evaluate("document.fonts.ready")
                    geometry = page.evaluate(GEOMETRY)
                    if not geometry["size"] or geometry["overflow"] or geometry["small"] or faults:
                        raise ValueError((theme, scene, width, geometry, faults))
                    contrast = page.evaluate(CONTRAST)
                    minimum = min(minimum, contrast if contrast is not None else 21.0)
                    name = f"{theme}-{scene}-{width}x{height}.png"
                    target = OUT / name
                    page.screenshot(path=str(target), animations="disabled")
                    rows.append(
                        f"| {name} | {theme} / {scene} | {width}x{height} | 1x | {digest(target)} |"
                    )
            page.close()
        browser.close()
    return rows, minimum


def manifest(preview, baseline, rows, minimum):
    source_path = preview.relative_to(ROOT).as_posix()
    spec_path = (HERE / "FRONTEND-SPEC.md").relative_to(ROOT).as_posix()
    lines = [
        f"# {REVISION} — 候选设计审批清单",
        "",
        "- Status: AWAITING_APPROVAL",
        "- UI ID: UI-001",
        f"- Design Revision: {REVISION}",
        f"- Frontend baseline revision: {baseline}",
        "- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03",
        f"- Task Spec path and revision: {TASK} / KNOWLEDGE-EXAM-QUESTIONS-SPEC-01",
        f"- Frontend spec path: {spec_path}",
        f"- Editable design source path(s): {source_path}",
        f"- Editable source SHA-256: {source_path}={digest(preview)}",
        "- Approved by: PENDING",
        "- Approved at: PENDING",
        "- Approval evidence: PENDING",
        "",
        f"Chromium 候选导出 {len(rows)} 张，覆盖六主题与两个视口。视口、横向边界和 44px 触区通过。",
        f"采样文本最低对比度 {minimum:.2f}:1。微信原生节点、真机及系统辅助功能为 NOT_RUN。",
        "",
        "## Export manifest",
        "",
        "| File | State | Viewport | Scale | SHA-256 |",
        "| --- | --- | --- | --- | --- |",
        *rows,
        "",
    ]
    (OUT / "APPROVAL.md").write_text("\n".join(lines))


if __name__ == "__main__":
    approval = OUT / "APPROVAL.md"
    if approval.is_file() and "- Status: APPROVED" in approval.read_text():
        raise SystemExit("Approved design exports are frozen. Start a new Design Revision.")
    preview, theme_ids, viewports, revision = build()
    exports, minimum_contrast = capture(preview, theme_ids, viewports)
    if minimum_contrast < 4.5:
        raise ValueError(f"minimum contrast {minimum_contrast:.2f}:1")
    manifest(preview, revision, exports, minimum_contrast)
    print(f"{len(exports)} exports, minimum contrast {minimum_contrast:.2f}:1")
