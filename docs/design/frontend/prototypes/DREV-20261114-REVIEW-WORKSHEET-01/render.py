"""Build the offline review design and export the six-theme candidate matrix."""

import base64
import hashlib
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
DESIGN = HERE.name
OUT = HERE.parents[1] / "snapshots" / "UI-001" / DESIGN
APPROVAL = OUT / "APPROVAL.md"
FEC = "FEC-20261107-AGENT-DEVICE-MATRIX-03"
TASK = "specs/active/FEAT-014-DAILY-REVIEW-WORKSHEET.md / FEAT-014-SPEC-01"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    registry, glyphs = json.loads(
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
    theme_art = {}
    for entry in registry:
        if asset := entry["assets"]["hero"]:
            image = (ROOT / "apps/miniprogram" / asset.lstrip("/")).read_bytes()
            theme_art[entry["id"]] = "data:image/jpeg;base64," + base64.b64encode(image).decode()
    policy = json.loads((ROOT / "tools/frontend_viewports.json").read_text())
    baseline = policy["current"]
    sizes = policy["byBaseline"][baseline]
    source = (HERE / "source.html").read_text()
    names = (
        "sprout",
        "camera",
        "plus",
        "calendar",
        "book",
        "chart",
        "sliders",
        "list",
        "sparkle",
        "clock",
        "cloud-off",
        "warn",
        "info",
        "pen",
    )
    values = {
        "THEMES": [{key: theme[key] for key in ("id", "name", "tokens")} for theme in registry],
        "SIZES": sizes,
        "ART": theme_art,
        "GLYPHS": {key: glyphs[key] for key in names},
    }
    for key, value in values.items():
        source = source.replace(f"__{key}__", json.dumps(value, ensure_ascii=False))
    preview = HERE / "index.html"
    preview.write_text(source)
    return preview, [theme["id"] for theme in registry], sizes, baseline


GEOMETRY = r"""() => {
  const phone = document.querySelector(".phone");
  const box = phone.getBoundingClientRect();
  const controls = [...phone.querySelectorAll("button, textarea")];
  const targets = controls.map(control => control.getBoundingClientRect());
  const columns = [...phone.querySelectorAll(".two-actions")].every(group => {
    const [a, b] = [...group.children].map(button => button.getBoundingClientRect());
    return b.left - a.right >= 8 && Math.abs(a.width - b.width) <= 1;
  });
  const nav = phone.querySelector(".nav-back");
  return {
    viewport: box.width === innerWidth && box.height === innerHeight,
    noHorizontalOverflow: phone.scrollWidth === phone.clientWidth
      && document.documentElement.scrollWidth === innerWidth,
    targets: targets.every(r => r.width >= 44 && r.height >= 44
      && r.left >= box.left - .5 && r.right <= box.right + .5),
    columns,
    back: !nav || nav.getBoundingClientRect().bottom
      <= phone.querySelector(".nav").getBoundingClientRect().bottom,
    questionCount: phone.querySelectorAll(".question").length,
    answerCount: phone.querySelectorAll(".solution:not(.form)").length,
    sourceCount: phone.querySelectorAll(".source").length,
    editCount: phone.querySelectorAll("[data-edit], .form").length,
    entryCount: phone.querySelectorAll(".entry").length,
    invalidCount: phone.querySelectorAll("[aria-invalid=true]").length
  };
}"""


CONTRAST = r"""() => {
  const classic = value => value.match(/[\d.]+/g).slice(0, 3).map(Number);
  const luminosity = value => {
    const colors = classic(value).map(n => {
      const x = n / 255;
      return x <= .04045 ? x / 12.92 : Math.pow((x + .055) / 1.055, 2.4);
    });
    return colors[0] * .2126 + colors[1] * .7152 + colors[2] * .0722;
  };
  const selector = ".question h2,.topic,.reveal,.solution p,.field-error,.entry-meta,"
    + ".search-fallback,.btn,.notice h2";
  const nodes = document.querySelectorAll(selector);
  return Math.min(...[...nodes].map(el => {
    const fg = getComputedStyle(el).color;
    let ancestor = el;
    while (ancestor && getComputedStyle(ancestor).backgroundColor === "rgba(0, 0, 0, 0)") {
      ancestor = ancestor.parentElement;
    }
    if (!ancestor) return 21;
    const bg = getComputedStyle(ancestor).backgroundColor;
    const pair = [luminosity(fg),luminosity(bg)].sort((a,b) => b-a);
    return (pair[0]+.05)/(pair[1]+.05);
  }), 21);
}"""


def verify_states(scene, geometry):
    if scene.startswith("today-"):
        has_entry = scene not in {"today-empty", "today-complete"}
        assert geometry["entryCount"] == int(has_entry), (scene, geometry)
    elif scene in {"ready", "answer", "no-search", "editing", "edit-error", "readonly"}:
        assert geometry["questionCount"] == 3, (scene, geometry)
        assert geometry["answerCount"] == int(scene in {"answer", "readonly"}), (scene, geometry)
        assert geometry["sourceCount"] == int(scene in {"answer", "readonly"}), (scene, geometry)
        assert geometry["invalidCount"] == int(scene == "edit-error"), (scene, geometry)
        assert geometry["editCount"] == int(scene in {"answer", "editing", "edit-error"}), (
            scene,
            geometry,
        )


def verify_flow(page, url, size):
    page.set_viewport_size(size)
    page.goto(url)
    entry = page.get_by_role("button", name="今日复习题 3 道题")
    entry.focus()
    page.keyboard.press("Enter")
    disclosures = page.get_by_role("button", name="看答案与解析")
    assert disclosures.count() == 3
    disclosures.first.focus()
    page.keyboard.press("Space")
    answer_text = "第二张纸涂色部分更大。少涂两份后，两张纸的涂色部分一样大。"
    assert page.get_by_text(answer_text).is_visible()
    assert page.get_by_role("button", name="复制链接").is_visible()
    page.get_by_role("button", name="改这道题").click()
    answer = page.get_by_label("参考答案")
    answer.fill("")
    page.get_by_role("button", name="应用本次").click()
    assert answer.evaluate("(field) => !field.validity.valid")
    answer.fill("第二张纸更大，之后一样大。")
    page.get_by_role("button", name="应用本次").click()
    assert page.get_by_text("第二张纸更大，之后一样大。").is_visible()
    assert page.get_by_role("button", name="复制链接").count() == 0
    page.get_by_role("button", name="返回今日").click()
    assert entry.is_visible()


def export(preview, themes, sizes):
    rows, errors, external = [], [], []
    worst_contrast = 21
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page(device_scale_factor=1, reduced_motion="reduce")
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "request",
            lambda request: (
                external.append(request.url) if request.url.startswith("http") else None
            ),
        )
        page.goto(preview.as_uri())
        scenes = page.locator("#scene option").evaluate_all(
            "options => options.map(option => option.value).slice(1)"
        )
        for width_text, height in sizes.items():
            width = int(width_text)
            size = {"width": width, "height": height}
            page.set_viewport_size(size)
            for theme in themes:
                base = f"{preview.as_uri()}?export&theme={theme}&width={width}&scene="
                for scene in scenes:
                    page.goto(base + scene)
                    page.evaluate("Promise.all([...document.images].map(image => image.decode()))")
                    page.evaluate("document.fonts.ready")
                    geometry = page.evaluate(GEOMETRY)
                    required = ("viewport", "noHorizontalOverflow", "targets", "columns", "back")
                    assert all(geometry[key] for key in required), (width, theme, scene, geometry)
                    verify_states(scene, geometry)
                    contrast = page.evaluate(CONTRAST)
                    assert contrast >= 4.5, (width, theme, scene, contrast)
                    worst_contrast = min(contrast, worst_contrast)
                    filename = f"{theme}-{scene}-{width}x{height}.png"
                    page.screenshot(path=OUT / filename)
                    rows.append(
                        (filename, f"{theme} / {scene}", f"{width}x{height}", sha(OUT / filename))
                    )
                verify_flow(page, base + "today-ready", size)
        browser.close()
    assert not errors, errors
    assert not external, external
    return rows, worst_contrast


def manifest(preview, baseline, rows, contrast):
    relative_source = preview.relative_to(ROOT)
    frontend_spec = (HERE / "FRONTEND-SPEC.md").relative_to(ROOT)
    lines = [
        f"# {DESIGN} — 候选设计审批清单",
        "",
        "- Status: AWAITING_APPROVAL",
        "- UI ID: UI-001",
        f"- Design Revision: {DESIGN}",
        f"- Frontend baseline revision: {baseline}",
        f"- Frontend engineering revision: {FEC}",
        f"- Task Spec path and revision: {TASK}",
        f"- Frontend spec path: {frontend_spec}",
        f"- Editable design source path(s): {relative_source}",
        f"- Editable source SHA-256: {relative_source}={sha(preview)}",
        "- Approved by: PENDING",
        "- Approved at: PENDING",
        "- Approval evidence: PENDING",
        "",
        f"Chromium 候选导出 {len(rows)} 张。应用路由未实现，原生节点、真机和读屏为 NOT_RUN。",
        "六主题两视口通过 HTML 横向边界、44px 触区、表单两列和键盘流程检查。"
        f"最低抽样正文对比 {contrast:.2f}:1。",
        "",
        "## Export manifest",
        "",
        "| File | State | Viewport | Scale | SHA-256 |",
        "|---|---|---|---|---|",
    ]
    lines.extend(
        f"| {name} | {state} | {size} | 1x | {digest} |" for name, state, size, digest in rows
    )
    APPROVAL.write_text("\n".join(lines) + "\n")


def main():
    if APPROVAL.exists() and "- Status: APPROVED" in APPROVAL.read_text():
        raise SystemExit("Approved design snapshot is immutable.")
    OUT.mkdir(parents=True, exist_ok=True)
    preview, themes, sizes, baseline = build()
    rows, contrast = export(preview, themes, sizes)
    manifest(preview, baseline, rows, contrast)
    print(f"{len(rows)} exports, {len(themes) * len(sizes)} flows, contrast {contrast:.2f}:1")


if __name__ == "__main__":
    main()
