"""Export the candidate HTML evidence using the repository's theme and device registries."""

import hashlib
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
SOURCE = HERE / "index.html"
REVISION = HERE.name
OUT = HERE.parent.parent / "snapshots" / "UI-001" / REVISION
MANIFEST = OUT / "APPROVAL.md"
SPEC = "specs/active/FEAT-016-LEARNING-PHOTO-CROP.md"
FEC = "FEC-20261107-AGENT-DEVICE-MATRIX-03"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def embed_theme_registry():
    registry = "./apps/miniprogram/presentation/theme/registry"
    code = (
        f"const {{listThemes}} = require('{registry}');"
        "process.stdout.write(JSON.stringify(Object.fromEntries(listThemes().map("
        "({id, name, tokens}) => [id, {name, tokens}]))));"
    )
    themes = json.loads(subprocess.check_output(["node", "-e", code], cwd=ROOT))
    used = set(re.findall(r"--(pk-[\w-]+)", SOURCE.read_text(encoding="utf-8")))
    snapshot = {
        key: {
            "name": theme["name"],
            "tokens": {role: theme["tokens"][role] for role in sorted(used)},
        }
        for key, theme in themes.items()
    }
    source = SOURCE.read_text(encoding="utf-8")
    edited = re.sub(
        r'(<script id="theme-data" type="application/json">)\n.*?\n(</script>)',
        lambda match: match[1] + "\n" + json.dumps(snapshot, ensure_ascii=False) + "\n" + match[2],
        source,
        count=1,
        flags=re.DOTALL,
    )
    if edited != source:
        SOURCE.write_text(edited, encoding="utf-8")
    return snapshot


def verify_interaction(page, preview_url):
    page.goto(preview_url + "?export=1")
    page.get_by_role("button", name="裁剪", exact=True).click()
    handle = page.get_by_role("button", name="拖动左上角")
    box = handle.bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 24, y + 50, steps=5)
    page.mouse.up()
    assert float(page.locator('[data-edge="t"]').input_value()) > 0
    page.get_by_role("button", name="使用裁剪图").click()
    assert page.locator("#status").inner_text() == "已裁剪"
    page.get_by_role("button", name="第 2 张").click()
    assert page.locator("#status").inner_text() == ""
    page.get_by_role("button", name="第 1 张，已裁剪").click()
    page.get_by_role("button", name="重新裁剪").click()
    page.get_by_role("button", name="精确调整").click()
    right = page.get_by_role("slider", name="右边界")
    right.focus()
    right.press("ArrowLeft")
    assert int(right.input_value()) == 99
    page.get_by_role("button", name="取消裁剪").click()
    assert page.locator("#status").inner_text() == "已裁剪"
    page.get_by_role("button", name="重新裁剪").click()
    page.get_by_role("button", name="重置选区").click()
    page.get_by_role("button", name="使用裁剪图").click()
    assert page.locator("#status").inner_text() == ""
    page.get_by_role("button", name="添加照片").click()
    assert page.locator("#status").inner_text() == "已确认本批"

    page.goto(preview_url + "?export=1&scene=failure")
    assert page.get_by_role("alert").is_visible()
    page.get_by_role("button", name="重试").click()
    assert page.get_by_role("button", name="使用裁剪图").is_enabled()
    page.goto(preview_url + "?export=1&scene=unavailable")
    assert page.get_by_role("button", name="裁剪", exact=True).is_disabled()
    assert page.get_by_role("button", name="添加照片").is_enabled()


GEOMETRY = """() => {
    const viewport = document.documentElement;
    const controls = Array.from(document.querySelectorAll("button, input, select"))
        .filter(node => node.getClientRects().length);
    const invalid = controls.filter(node => {
        const rect = node.getBoundingClientRect();
        return rect.width < 44 || rect.height < 44 || rect.left < -1 || rect.right > innerWidth + 1
            || rect.top < -1 || rect.bottom > innerHeight + 1;
    });
    const left = document.querySelector("#secondary").getBoundingClientRect();
    const right = document.querySelector("#primary").getBoundingClientRect();
    return { invalid: invalid.map(node => node.id || node.className),
        overflow: viewport.scrollWidth > innerWidth || viewport.scrollHeight > innerHeight + 1,
        gap: right.left - left.right, buttonWidthDifference: Math.abs(right.width - left.width) };
}"""


def capture(themes, sizes):
    rows = []
    url = SOURCE.as_uri()
    errors = []
    with sync_playwright() as play:
        browser = play.chromium.launch()
        for width, height in sizes.items():
            page = browser.new_page(viewport={"width": int(width), "height": height})
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on(
                "request",
                lambda request: (
                    errors.append(request.url)
                    if request.url.startswith(("https:", "http:"))
                    else None
                ),
            )
            verify_interaction(page, url)
            scenes = page.locator("#scene option").evaluate_all(
                "options => options.map(o => o.value)"
            )
            for theme in themes:
                for scene in scenes:
                    query = urlencode({"export": 1, "theme": theme, "scene": scene})
                    page.goto(f"{url}?{query}")
                    page.evaluate("document.fonts.ready")
                    geometry = page.evaluate(GEOMETRY)
                    if (
                        errors
                        or geometry["overflow"]
                        or geometry["invalid"]
                        or geometry["gap"] < 8
                        or geometry["buttonWidthDifference"] > 1
                    ):
                        raise ValueError((theme, scene, width, geometry, errors))
                    name = f"{theme}-{scene}-{width}x{height}.png"
                    path = OUT / name
                    page.screenshot(path=str(path), animations="disabled")
                    rows.append(
                        f"| {name} | {theme} / {scene} | {width}x{height} | 1x | {sha256(path)} |"
                    )
            page.close()
    return rows


def main():
    if MANIFEST.exists() and "- Status: APPROVED" in MANIFEST.read_text(encoding="utf-8"):
        raise SystemExit("Approved design evidence is immutable")
    themes = embed_theme_registry()
    viewports = json.loads((ROOT / "tools/frontend_viewports.json").read_text(encoding="utf-8"))
    baseline = viewports["current"]
    OUT.mkdir(parents=True, exist_ok=True)
    rows = capture(themes, viewports["byBaseline"][baseline])
    source = SOURCE.relative_to(ROOT).as_posix()
    frontend_spec = (HERE / "FRONTEND-SPEC.md").relative_to(ROOT).as_posix()
    MANIFEST.write_text(
        "\n".join(
            [
                f"# {REVISION} — 候选设计审批清单",
                "",
                "- Status: AWAITING_APPROVAL",
                "- UI ID: UI-001",
                f"- Design Revision: {REVISION}",
                f"- Frontend baseline revision: {baseline}",
                f"- Frontend engineering revision: {FEC}",
                f"- Task Spec path and revision: {SPEC} / LEARNING-PHOTO-CROP-SPEC-01",
                f"- Frontend spec path: {frontend_spec}",
                f"- Editable design source path(s): {source}",
                f"- Editable source SHA-256: {source}={sha256(SOURCE)}",
                "- Approved by: pending",
                "- Approved at: pending",
                "- Approval evidence: pending",
                "",
                f"Chromium 1x 导出 {len(rows)} 张，检查控件 44px 下限、间距、等宽和视口范围。",
                "两视口均走查拖拽、逐张状态、键盘调整、取消、复位与失败恢复。微信原生、真机和交付待实施。",
                "",
                "## Export manifest",
                "",
                "| File | State | Viewport | Scale | SHA-256 |",
                "| --- | --- | --- | --- | --- |",
                *rows,
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(f"Captured {len(rows)} viewport/theme/state designs")


if __name__ == "__main__":
    main()
