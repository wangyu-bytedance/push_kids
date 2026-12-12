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
OUT = ROOT / "docs/design/frontend/snapshots/UI-001" / HERE.name
MANIFEST = OUT / "APPROVAL.md"
SPEC = "specs/active/FEAT-001-TODAY-SCHEDULES.md"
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
    const $=s=>document.querySelector(s), {day,tab,modal,home,readonly}=preview.view(), fail=[];
    if(document.querySelectorAll('.week button').length!==7)fail.push('week');
    if(document.querySelectorAll('[data-act=add]').length!==(readonly?0:1))fail.push('add');
    if((day>home||readonly)&&$('[data-act=practice]'))fail.push('future or viewer');
    if(modal?(!$('#overlay')||!$('main').inert||$('.tabs')):!$('.tabs [aria-current]'))
        fail.push('overlay');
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
    def show(scene):
        page.evaluate("s=>preview.show(s,'original')", scene)

    def tap(action):
        page.locator(f'[data-act="{action}"]').first.click(timeout=3000)

    show("today")
    tap("day13")
    assert page.evaluate("preview.view().day===13&&preview.view().home===12")
    assert not page.locator("[data-act=practice]").count()
    tap("prev")
    tap("home")
    tap("add")
    page.fill("[data-field=name]", "练琴")
    tap("mode2")
    tap("kind1")
    tap("save")
    assert page.locator("[data-act=new]").count()
    tap("edit")
    tap("remove")
    tap("cancel")
    tap("remove")
    tap("delete")
    assert not page.locator("[data-act=edit]").count()
    show("error")
    tap("retry")
    tap("tab1")
    assert page.evaluate("preview.view().tab===1")
    tap("tab0")
    tap("child")
    tap("kid1")
    assert not page.locator(".slot").count()
    show("failed")
    assert page.locator("[data-field=name]").input_value()
    page.keyboard.press("Escape")
    assert page.evaluate("!preview.view().modal")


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
        f"""# {HERE.name} — 日程并入今日

- Status: AWAITING_APPROVAL
- UI ID: UI-001
- Design Revision: {HERE.name}
- Frontend baseline revision: {baseline}
- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Task Spec path and revision: {SPEC} / TODAY-SCHEDULES-SPEC-01
- Frontend spec path: {spec}
- Editable design source path(s): {src}
- Editable source SHA-256: {src}={digest(HTML)}
- Approved by: PENDING
- Approved at: PENDING
- Approval evidence: PENDING

UI-001 今日和日程，关联 UI-017 出行投影。五个菜单保持，6B 另行交付。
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
