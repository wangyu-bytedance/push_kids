"""Build and verify only the offline review artifact; never touches app sources."""

import argparse
import base64
import hashlib
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
HTML = HERE / "index.html"
REV = HERE.name
SPEC = "specs/active/UI-20261212-INTERACTION-SIMPLIFICATION.md"
OUT = ROOT / "docs/design/frontend/snapshots"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    for ui in ("UI-001",):
        manifest = OUT / ui / REV / "APPROVAL.md"
        if manifest.exists() and "- Status: AWAITING_APPROVAL" not in manifest.read_text():
            raise SystemExit("Approved artifact is immutable. Create a new DREV.")
    data = json.loads(
        subprocess.check_output(
            [
                "node",
                "-p",
                "JSON.stringify({THEMES:require('./apps/miniprogram/presentation/theme/registry').listThemes(),"
                "GLYPHS:require('./apps/miniprogram/presentation/theme/glyphs')})",
            ],
            cwd=ROOT,
            text=True,
        )
    )
    media = {}
    for theme in data["THEMES"]:
        for role in ("hero", "learning", "calendar", "upload"):
            asset = theme["assets"][role]
            if asset and asset not in media:
                path = ROOT / "apps/miniprogram" / asset.lstrip("/")
                mime = {".jpg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}[
                    path.suffix
                ]
                media[asset] = f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()
    policy = json.loads((ROOT / "tools/frontend_viewports.json").read_text())
    data["SIZES"] = policy["byBaseline"][policy["current"]]
    data["MEDIA"] = media
    source = (HERE / "source.html").read_text()
    for key, value in data.items():
        source = source.replace(f"__{key}__", json.dumps(value, ensure_ascii=False))
    HTML.write_text(source)
    return data, policy["current"]


CHECK = """async () => {
    await document.fonts.ready;
    await Promise.all([...document.images].map(i=>i.decode()));
    const phone=document.querySelector('#phone'),main=document.querySelector('main'),fail=[];
    if(document.documentElement.scrollWidth>innerWidth||main.scrollWidth>main.clientWidth)
      fail.push('root overflow');
    const bounds=phone.getBoundingClientRect();
    if(Math.abs(bounds.top)>.1)fail.push(['viewport origin',bounds.top]);
    for(const el of phone.querySelectorAll('button,select,textarea,input:not([type=checkbox])')){
      if(!el.getClientRects().length)continue;
      const r=el.getBoundingClientRect();
      if(r.width<43.99||r.height<43.99)fail.push(['target',el.dataset.act||el.id,r.width,r.height]);
      if(r.left<bounds.left-.1||r.right>bounds.right+.1)
        fail.push(['overflow',el.dataset.act||el.id,r.left,r.right]);
    }
    for(const el of phone.querySelectorAll('.close')){
      const r=el.getBoundingClientRect();
      if(r.width!==44||r.height!==44)fail.push(['close',r.width,r.height]);
    }
    if(!!document.querySelector('#overlay')!==main.inert)fail.push('modal background');
    for(const el of phone.querySelectorAll('small,p,label,button,select,textarea')){
      if(el.getClientRects().length&&parseFloat(getComputedStyle(el).fontSize)<14)
        fail.push(['text floor',el.className]);
    }
    return fail;
}"""


def flows(page):
    def show(scene):
        page.evaluate("s=>preview.show(s)", scene)

    def tap(a):
        page.locator(f'[data-act="{a}"]').first.click(timeout=3000)

    def value():
        return page.evaluate("preview.view()")

    show("S02-review")
    original = value()
    tap("dailyToggle")
    assert not value()["dailyOpen"] and value()["dailyManual"]
    assert value()["reviewOpen"] == original["reviewOpen"]
    assert value()["scheduleOpen"] == original["scheduleOpen"]
    tap("dailyToggle")
    tap("taskDone")
    assert value()["dailyRemaining"] == 0 and value()["dailyOpen"]
    tap("taskDone")
    assert value()["dailyRemaining"] == 1 and value()["dailyOpen"]
    show("S03-daily-complete")
    assert not value()["dailyOpen"]
    tap("dailyToggle")
    tap("taskDone")
    assert value()["dailyRemaining"] == 1 and value()["dailyOpen"]
    show("S03-daily-empty")
    assert not value()["dailyOpen"]
    tap("dailyToggle")
    assert value()["dailyOpen"]
    show("S07-viewer")
    assert page.locator("[data-act=taskDone]").count() == 0
    show("S02-review")
    assert page.locator("[data-act=suggestion]").count() == 0
    assert page.get_by_text("学习建议", exact=True).count() == 0
    show("S03-nonzero")
    tap("scheduleToggle")
    assert not value()["scheduleOpen"] and value()["reviewOpen"]
    tap("reviewToggle")
    assert not value()["scheduleOpen"] and not value()["reviewOpen"]
    tap("addSchedule")
    assert value()["modal"] == "schedule" and not value()["scheduleOpen"]
    page.locator("#scheduleName").fill("家长输入保留")
    tap("saveSchedule")
    assert value()["scheduleName"] == "家长输入保留"
    show("S04-emptyday")
    assert value()["scheduleOpen"] and value()["zero"]
    tap("today")
    assert value()["selected"] == 12 and value()["scheduleOpen"]
    show("S09-empty")
    assert page.locator("[data-act=submit]").is_disabled()
    page.locator("#learningText").fill("纯文字学习")
    assert page.locator("[data-act=submit]").is_enabled()
    tap("addPhoto")
    tap("close")
    assert value()["photos"] == 0 and value()["text"] == "纯文字学习"
    tap("addPhoto")
    tap("pickPhoto")
    assert value()["photos"] == 1 and not value().get("result")
    tap("submit")
    assert value()["result"] == "processing"
    stamp, key = value()["batchTime"], value()["batchKey"]
    tap("finishDemo")
    assert value()["result"] == "draft"
    page.evaluate("()=>{preview.action('retryBatch')}")
    assert value()["batchTime"] == stamp and value()["batchKey"] == key
    show("S11-one")
    tap("submit")
    tap("finishDemo")
    tap("detail")
    assert value()["page"] == "mistake" and value()["modal"] == "detail"
    tap("photo")
    tap("backDetail")
    tap("close")
    assert value()["page"] == "mistake" and value()["result"] == "saved"
    tap("confirmLearning")
    assert not page.locator("#applyLearning").is_checked()
    assert page.locator("[data-act=applyLearning]").is_disabled()
    page.locator("#applyLearning").check()
    assert page.locator("[data-act=applyLearning]").is_enabled()
    tap("close")
    show("S15-settings")
    tap("book")
    page.locator("#edition").select_option("北师大版")
    tap("close")
    assert value()["edition"] == "人教版"
    tap("book")
    page.locator("#edition").select_option("北师大版")
    tap("saveBook")
    assert value()["edition"] == "北师大版" and not value().get("modal")
    show("S15-conflict")
    assert page.locator("[data-act=saveBook]").is_disabled()
    tap("readLatest")
    assert value()["draftEdition"] == "北师大版"
    assert page.locator("[data-act=saveBook]").is_enabled()
    show("S18-manager")
    assert page.locator(".close").bounding_box()["width"] == 44
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.closest('#overlay')!==null")
    page.keyboard.press("Escape")
    assert not value().get("modal")
    show("S07-saving")
    assert page.locator(".close").is_disabled()
    page.keyboard.press("Escape")
    assert value()["modal"] == "schedule"


def export(check_only):
    data, baseline = build()
    errors, rows = [], {"UI-001": []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        version = browser.version
        print(f"Chrome {version}", flush=True)
        for w, h in data["SIZES"].items():
            page = browser.new_page(viewport={"width": int(w), "height": h}, device_scale_factor=1)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on(
                "request",
                lambda req: (
                    errors.append("External request: " + req.url)
                    if not req.url.startswith(("file:", "data:"))
                    else None
                ),
            )
            page.goto(HTML.as_uri() + f"?export&width={w}")
            scene_list = page.evaluate("preview.scenes")
            flows(page)
            print(f"{w}x{h}: interaction paths passed", flush=True)
            for theme in data["THEMES"]:
                for scene, phase, label, host, _ in scene_list:
                    if host != "today":
                        continue
                    page.evaluate("([s,t])=>preview.show(s,t)", [scene, theme["id"]])
                    failures = page.evaluate(CHECK)
                    if failures:
                        errors.append([w, theme["id"], scene, failures])
                    if not check_only:
                        ui = "UI-001"
                        folder = OUT / ui / REV
                        folder.mkdir(parents=True, exist_ok=True)
                        path = folder / f"{theme['id']}-{scene}-{w}x{h}.png"
                        page.screenshot(path=path, animations="disabled")
                        rows[ui].append(
                            f"| {path.name} | {scene} / {theme['id']} / {phase} / {label} "
                            f"| {w}x{h} | 1x | {digest(path)} |"
                        )
                        extra = page.evaluate(
                            "!preview.view().modal && document.querySelector('main').scrollHeight "
                            "> document.querySelector('main').clientHeight + 8"
                        )
                        if extra:
                            page.evaluate(
                                "document.querySelector('main').scrollTop="
                                "document.querySelector('main').scrollHeight"
                            )
                            continuation = (
                                folder / f"{theme['id']}-{scene}-{w}x{h}-continuation.png"
                            )
                            page.screenshot(path=continuation, animations="disabled")
                            rows[ui].append(
                                f"| {continuation.name} | {scene} / {theme['id']} / {phase} "
                                f"/ {label} / scroll end | {w}x{h} | 1x | {digest(continuation)} |"
                            )
            page.close()
        browser.close()
    if errors:
        (HERE / "browser-errors.json").write_text(json.dumps(errors, ensure_ascii=False, indent=2))
        raise ValueError((len(errors), errors[:8]))
    print(
        f"PASS: {sum(s[3] == 'today' for s in scene_list)} Today scenes "
        f"× {len(data['THEMES'])} themes "
        f"× {len(data['SIZES'])} viewports; zero external requests and runtime errors",
        flush=True,
    )
    result = {
        "browser": version,
        "scenes": len(scene_list),
        "today_scenes": sum(s[3] == "today" for s in scene_list),
        "themes": [x["id"] for x in data["THEMES"]],
        "sizes": data["SIZES"],
        "geometry": "PASS_HTML_ONLY",
        "interactions": "PASS_OFFLINE_ONLY",
        "external_requests": 0,
        "runtime_errors": 0,
        "native": "NOT_RUN",
        "device": "NOT_RUN",
        "approval": "AWAITING_APPROVAL",
        "exports": {ui: len(r) for ui, r in rows.items()},
    }
    if check_only:
        return
    sources = [HTML, HERE / "source.html"]
    source_paths = "; ".join(str(x.relative_to(ROOT)) for x in sources)
    hashes = "; ".join(f"{x.relative_to(ROOT)}={digest(x)}" for x in sources)
    for ui, entries in rows.items():
        manifest = OUT / ui / REV / "APPROVAL.md"
        manifest.write_text(
            f"""# {REV} — {ui} interaction simplification

- Status: AWAITING_APPROVAL
- UI ID: {ui}
- Design Revision: {REV}
- Frontend baseline revision: {baseline}
- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Task Spec path and revision: {SPEC} / UI-INTERACTION-SPEC-05
- Frontend spec path: {HERE.relative_to(ROOT)}/FRONTEND-SPEC.md
- Editable design source path(s): {source_paths}
- Editable source SHA-256: {hashes}
- Build tool path: {HERE.relative_to(ROOT)}/render.py
- Build tool SHA-256: {digest(HERE / "render.py")}
- Approved by: PENDING
- Approved at: PENDING
- Approval evidence: PENDING; Spec05 + DREV05 approval is pending; Architecture02 remains approved.

{len(entries)} actual PNG exports, registry-derived six themes and both policy viewports.
Offline Chrome design review only. Native node geometry, WeChat screenshots, real camera,
keyboard, accessibility/device acceptance and release NOT_RUN.
No production files changed by this generator.

## Inherited unchanged evidence

The Spec05 + DREV05 approval target is the combined package: new Today PNG exports here
and unchanged records/settings/UI-019 regions explicitly inherited from DREV04.
DREV04 itself remains unapproved; this is not retroactive approval.
See FRONTEND-SPEC.md, inheritance-results.json and UI-019/05/INHERITANCE.md.
Original HTML SHA-256: dd2dacb9f7aea7c287c86c1e0bf9947943b0b328c613cc663d9a671a4eb777e8
UI-001: docs/design/frontend/snapshots/UI-001/DREV-20261212-UI-INTERACTION-04/APPROVAL.md
UI-019: docs/design/frontend/snapshots/UI-019/DREV-20261212-UI-INTERACTION-04/APPROVAL.md

## Export manifest

| File | State | Viewport | Scale | SHA-256 |
| --- | --- | --- | --- | --- |
"""
            + "\n".join(entries)
            + "\n"
        )
    (HERE / "browser-results.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-only", action="store_true")
    export(parser.parse_args().check_only)
