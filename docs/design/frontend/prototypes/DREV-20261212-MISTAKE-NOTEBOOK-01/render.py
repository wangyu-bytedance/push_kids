"""Build the offline candidate, verify interactions and export the local design matrix."""

import argparse
import base64
import hashlib
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
OUT = ROOT / "docs/design/frontend/snapshots/UI-019" / HERE.name
MANIFEST = OUT / "APPROVAL.md"
SPEC = "specs/active/FEAT-017-MISTAKE-NOTEBOOK.md"
HTML = HERE / "index.html"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    if MANIFEST.exists() and "- Status: AWAITING_APPROVAL" not in MANIFEST.read_text():
        raise SystemExit("Frozen candidate. Create another design revision.")
    data = json.loads(
        subprocess.check_output(
            [
                "node",
                "-p",
                "JSON.stringify({THEMES:require('./apps/miniprogram/presentation/theme/registry')"
                ".listThemes(),GLYPHS:require('./apps/miniprogram/presentation/theme/glyphs')})",
            ],
            cwd=ROOT,
            text=True,
        )
    )
    media = {}
    for theme in data["THEMES"]:
        for role in ("hero",):
            asset = theme["assets"][role]
            if not asset or asset in media:
                continue
            path = ROOT / "apps/miniprogram" / asset.lstrip("/")
            mime = "image/jpeg" if path.suffix == ".jpg" else "image/png"
            media[asset] = f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()
    policy = json.loads((ROOT / "tools/frontend_viewports.json").read_text())
    baseline = policy["current"]
    data["SIZES"] = policy["byBaseline"][baseline]
    data["MEDIA"] = media
    source = (HERE / "source.html").read_text()
    for key, value in data.items():
        source = source.replace(f"__{key}__", json.dumps(value, ensure_ascii=False))
    HTML.write_text(source)
    return [t["id"] for t in data["THEMES"]], data["SIZES"], baseline


CHECK = r"""async () => {
    await document.fonts.ready;
    await Promise.all([...document.images].map(i=>i.decode()));
    const $=s=>document.querySelector(s), {modal,readonly}=preview.view(), fail=[];
    if(!!modal!==!!$('#overlay') || !!modal!==$('main').inert) fail.push('overlay');
    if(readonly && $('[data-act=add],[data-act=edit],[data-act=remove],[data-act=learning]'))
        fail.push('viewer');
    if(document.documentElement.scrollWidth>innerWidth||$('main').scrollWidth>$('main').clientWidth)
        fail.push('width');
    for(const el of document.querySelectorAll('#phone button,#phone input')){
        const r=el.getBoundingClientRect();
        if(r.width<43.99||r.height<43.99||r.left<-.1||r.right>innerWidth+.1)
            fail.push([el.dataset.act,r.x,r.width,r.height]);
    }
    return fail;
}"""


def run_flows(page):
    def tap(action):
        page.locator(f'[data-act="{action}"]').first.click(timeout=2200)

    def show(scene):
        page.evaluate("s=>preview.show(s)", scene)

    show("list")
    tap("q0")
    tap("learning")
    tap("close")
    tap("edit")
    page.locator("[data-field=note]").fill("核对题干")
    tap("save")
    tap("remove")
    tap("close")
    tap("back")
    tap("subject")
    tap("opt1")
    assert page.locator(".question").count() == 2
    tap("reset")
    tap("add")
    tap("photo")
    tap("choose1")
    tap("regions")
    tap("clear")
    assert page.locator("[data-act=extract]").is_disabled()
    tap("select0")
    tap("select1")
    tap("extract")
    page.wait_for_selector("[data-act=missing]", timeout=3000)
    tap("missing")
    show("manual")
    tap("submitManual")
    assert page.locator("#toast").is_visible()
    show("conflict")
    page.keyboard.press("Escape")
    assert page.locator("[data-field=note]").input_value()
    show("markers")
    tap("regions")
    tap("range1")
    assert page.locator("[data-field=numbers]").input_value()


def export(check_only):
    themes, sizes, baseline = build()
    errors, rows = [], []
    if not check_only:
        OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        print(f"Chrome {browser.version}", flush=True)
        for w, h in sizes.items():
            page = browser.new_page(viewport={"width": int(w), "height": h}, device_scale_factor=1)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on(
                "request",
                lambda req: (
                    errors.append(req.url[:60])
                    if not req.url.startswith(("file:", "data:"))
                    else None
                ),
            )
            page.goto(f"{HTML.as_uri()}?export&width={w}")
            if errors:
                raise ValueError(errors)
            scenes = page.evaluate("preview.scenes")
            run_flows(page)
            print(f"{w}x{h} interaction checks passed", flush=True)
            for theme in themes:
                for scene, phase, name, _ in scenes:
                    page.evaluate("([s,t])=>preview.show(s,t)", [scene, theme])
                    failures = page.evaluate(CHECK)
                    if failures:
                        errors.append((w, theme, scene, failures))
                    if not check_only:
                        path = OUT / f"{theme}-{scene}-{w}x{h}.png"
                        page.screenshot(path=path, animations="disabled")
                        state = f"{phase} / {theme} / {name}"
                        rows.append(f"| {path.name} | {state} | {w}x{h} | 1x | {digest(path)} |")
            page.close()
        browser.close()
    if errors:
        raise ValueError((len(errors), errors[:6]))
    total = len(themes) * len(sizes) * len(scenes)
    print(f"{total} viewport / theme / state checks passed")
    if check_only:
        return
    assert len(rows) == total
    src = HTML.relative_to(ROOT)
    spec = (HERE / "FRONTEND-SPEC.md").relative_to(ROOT)
    MANIFEST.write_text(
        f"""# {HERE.name} — 错题集与错题录入

- Status: AWAITING_APPROVAL
- UI ID: UI-019
- Design Revision: {HERE.name}
- Frontend baseline revision: {baseline}
- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Task Spec path and revision: {SPEC} / MISTAKE-NOTEBOOK-SPEC-01
- Frontend spec path: {spec}
- Editable design source path(s): {src}
- Editable source SHA-256: {src}={digest(HTML)}
- Approved by: PENDING
- Approved at: PENDING
- Approval evidence: PENDING

UI-019 错题集、详情、选题及 UI-001 记录页错题模式。普通页面先上线，第二个菜单由 6B 负责。
{len(scenes)} 个场景 × {len(themes)} 个主题 × {len(sizes)} 个视口，共 {total} 张设计导出。
原生及真机 NOT_RUN。

## Export manifest

| File | State | Viewport | Scale | SHA-256 |
| --- | --- | --- | --- | --- |
"""
        + "\n".join(rows)
        + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-only", action="store_true")
    export(parser.parse_args().check_only)
