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
SPEC = "specs/active/FEAT-001-NAVIGATION-SIMPLIFICATION.md"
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
        for role in ("hero", "report", "calendar", "travel", "activity", "upload"):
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
    const $=s=>document.querySelector(s), rect=e=>e.getBoundingClientRect();
    const {page,phase,modal,mode,archived,viewer}=preview.view();
    const labels=[...document.querySelectorAll('.tabs button')]
        .map(b=>b.lastElementChild.textContent);
    const expected=phase==='6A'?'今日日程记录报表设置':'今日错题集记录报表设置';
    const isolated=modal||page==='footprints';
    const fail=[];
    const selected=$('.tabs [aria-current]')?.dataset.act;
    if(isolated?$('.tabs'):labels.join('')!==expected||selected!=='tab-'+page)
        fail.push('tabs');
    if(page==='records'&&(/旅行|足迹/.test($('main').innerText)||!!$('.segment')!==(phase==='6B')))
        fail.push('record modes');
    if(page==='settings'&&document.querySelectorAll('[data-act=travel]').length!==1)fail.push('entry');
    if(page==='footprints'&&(viewer||archived)&&$('[data-act=photo]'))
        fail.push('import permission');
    if(viewer&&$('[data-act=add],[data-act=drafts]'))fail.push('readonly');
    if(modal&&!$('main').inert)fail.push('modal');
    if(document.documentElement.scrollWidth>innerWidth||$('main').scrollWidth>$('main').clientWidth)
        fail.push('width');
    const child=$('.child')&&rect($('.child'));
    if(child && (rect($('h1')).right>child.left||child.right>innerWidth))
        fail.push('title');
    for(const el of document.querySelectorAll('#phone button,#phone textarea')){
        const r=rect(el);
        if(r.width<43.99||r.height<43.99||r.left<-.1||r.right>innerWidth+.1)
            fail.push([el.dataset.act,r.x,r.width,r.height]);
    }
    if($('.badge')&&(!$('.camera .badge')||$('.badge').innerText!=='99+'))fail.push('badge');
    return fail;
}"""


def run_flows(page):
    def show(scene):
        page.evaluate("s=>preview.show(s,'original')", scene)

    def tap(action):
        scope = "#overlay" if page.locator("#overlay").count() else "#phone"
        page.locator(f'{scope} [data-act="{action}"]').first.click(timeout=3000)

    def expect(**items):
        state = page.evaluate("preview.view()")
        assert all(state[k] == v for k, v in items.items()), (items, state)

    show("settings-a")
    tap("travel")
    tap("drafts")
    tap("preview")
    tap("close")
    expect(modal="drafts")
    page.keyboard.press("Escape")
    assert page.evaluate("document.activeElement.dataset.act") == "drafts"
    tap("more")
    tap("archived")
    tap("child2")
    expect(archived=True)
    assert page.locator('[data-act="photo"]').count() == 0
    tap("back")
    expect(page="settings")
    assert page.evaluate("document.activeElement.dataset.act") == "travel"
    tap("tab-calendar")
    expect(page="calendar")
    tap("tab-records")
    tap("photo")
    tap("close")
    expect(page="records", phase="6A", modal="")
    show("viewer")
    tap("more")
    tap("child2")
    expect(archived=True, viewer=True)
    assert not page.locator('[data-act="drafts"],[data-act="photo"]').count()
    show("no-active")
    tap("travel")
    expect(archived=True)
    tap("drafts")
    tap("close")
    tap("back")
    show("empty")
    tap("add")
    expect(mode=1, page="records")
    tap("mode0")
    page.fill("#input", "练习 24 × 3")
    tap("tab-mistakes")
    tap("add")
    expect(modal="guard")
    tap("close")
    expect(page="mistakes", modal="")
    tap("add")
    tap("continue")
    expect(page="records", mode=1)
    assert not page.input_value("#input")
    tap("mode0")
    assert page.input_value("#input") == "练习 24 × 3"
    tap("picker")
    tap("child1")
    expect(modal="guard")
    tap("continue")
    expect(child=1)
    assert not page.input_value("#input")
    tap("picker")
    tap("child0")
    assert page.input_value("#input") == "练习 24 × 3"
    tap("tab-settings")
    tap("theme")
    tap("theme3")
    tap("tab-records")
    assert page.input_value("#input") == "练习 24 × 3"
    show("error")
    tap("retry")
    tap("filter0")
    tap("pick1")
    assert page.locator(".entry").count() == 1
    tap("item0")
    tap("close")
    show("readonly")
    tap("tab-records")
    assert page.locator('[data-act="submit"]').count() == 0
    show("legacy")
    expect(day=13, page="today")
    tap("day12")
    expect(day=12)
    tap("tab-reports")
    tap("history")
    tap("tab-settings")
    tap("travel")
    tap("back")
    expect(page="settings", phase="6B")
    show("legacy-travel")
    tap("back")
    expect(page="settings")
    show("invalid")
    assert page.locator("[role=alert]").count() == 1
    expect(day=12, modal="")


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
        f"""# {HERE.name} — 知芽导航与旅行入口

- Status: AWAITING_APPROVAL
- UI ID: UI-001
- Design Revision: {HERE.name}
- Frontend baseline revision: {baseline}
- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Task Spec path and revision: {SPEC} / NAV-SIMPLIFICATION-SPEC-01
- Frontend spec path: {spec}
- Editable design source path(s): {src}
- Editable source SHA-256: {src}={digest(HTML)}
- Approved by: PENDING
- Approved at: PENDING
- Approval evidence: PENDING

UI-001 主导航，关联 UI-018 独立宿主及拟议 UI-019 入口。6B 依赖 2、3、5。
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
