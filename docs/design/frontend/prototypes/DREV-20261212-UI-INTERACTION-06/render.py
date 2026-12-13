"""Export pending Today annotations without changing approved or production files."""

import hashlib
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
PREVIOUS = HERE.parent / "DREV-20261212-UI-INTERACTION-05"
OUT = ROOT / "docs/design/frontend/snapshots/UI-001" / HERE.name
SPEC = "specs/active/UI-20261212-FUTURE-REVIEW-NOTICE.md"
SCENES = (
    "S02-future",
    "S03-zero",
    "S03-nonzero",
    "S06-loading",
    "S06-error",
    "S07-viewer",
)
FOLD = """function fold(kind,label,summary,content){
const open=state[kind+'Open'],schedule=kind==='schedule';
const chevron=`<i class="chev ${open?'down':''}"></i>`;
const add=schedule&&!state.viewer?act('addSchedule',icon('plus')+'添加','link'):'';
const arrow=schedule?`<button class="foldarrow" data-act="scheduleToggle"
aria-label="展开或收起日程安排" aria-expanded="${open}">${chevron}</button>`:'';
return `<section class="section"><div class="foldhead">
<button class="foldtoggle" data-act="${kind}Toggle" aria-expanded="${open}">
<span><b>${label}</b><small>${summary}</small></span>${schedule?'':chevron}</button>
${add}${arrow}</div>${open?`<div class="foldbody">${content}</div>`:''}</section>`;}
"""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    manifest = OUT / "APPROVAL.md"
    if manifest.exists() and "- Status: AWAITING_APPROVAL" not in manifest.read_text():
        raise SystemExit("Approved design is immutable; create a new revision.")
    expected = "bdb266651b5b613d6bb461546b51a08edc35c09a6c4dd545aa5392c780d72056"
    assert digest(PREVIOUS / "index.html") == expected
    notice = "${state.future?note('下次复习：12月15日。','info'):''}"
    for name in ("index.html", "source.html"):
        source = (PREVIOUS / name).read_text()
        assert source.count(notice) == 1
        source = source.replace(notice, "")
        old_fold = next(line for line in source.splitlines() if line.startswith("function fold("))
        source = source.replace(old_fold, FOLD.rstrip())
        source = source.replace(
            "</style>",
            ".foldarrow{width:44px;min-width:44px;flex:none;padding:8px}</style>",
        )
        source = source.replace("DREV-20261212-UI-INTERACTION-05", HERE.name)
        source = source.replace("交互减法设计05", "交互减法设计06")
        source = source.replace("只有未来复习 / 保留原主卡条件", "只有未来复习 / 无额外日期提示")
        source = source.replace(
            "show(params.get('scene')||scenes[0][0]", "show(params.get('scene')||'S03-zero'"
        )
        (HERE / name).write_text(source)


def export():
    build()
    themes = json.loads(
        subprocess.check_output(
            [
                "node",
                "-p",
                "JSON.stringify(require('./apps/miniprogram/presentation/theme/registry').listThemes().map(t=>t.id))",
            ],
            cwd=ROOT,
            text=True,
        )
    )
    policy = json.loads((ROOT / "tools/frontend_viewports.json").read_text())
    viewports = policy["byBaseline"][policy["current"]]
    results, exports, errors = [], [], []
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        version = browser.version
        for w, h in viewports.items():
            viewport = {"width": int(w), "height": h}
            old_page = browser.new_page(viewport=viewport)
            old_page.goto((PREVIOUS / "index.html").as_uri() + f"?export&width={w}")
            page = browser.new_page(viewport=viewport, device_scale_factor=1)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on(
                "request",
                lambda r: (
                    errors.append(r.url) if not r.url.startswith(("file:", "data:")) else None
                ),
            )
            page.goto((HERE / "index.html").as_uri() + f"?export&width={w}")
            for theme in themes:
                old_page.evaluate("([s,t])=>preview.show(s,t)", ["S02-future", theme])
                assert old_page.get_by_text("下次复习：12月15日。", exact=True).count() == 1
                before = old_page.locator(".stack").evaluate("e=>e.scrollHeight")
                for scene in SCENES:
                    page.evaluate("([s,t])=>preview.show(s,t)", [scene, theme])
                    page.evaluate(
                        "async()=>{await document.fonts.ready;"
                        "await Promise.all([...document.images].map(i=>i.decode()))}"
                    )
                    assert page.get_by_text("下次复习：12月15日。", exact=True).count() == 0
                    assert page.locator("main").evaluate("e=>e.scrollWidth<=e.clientWidth")
                    after = page.locator(".stack").evaluate("e=>e.scrollHeight")
                    if scene == "S02-future":
                        assert page.locator(".stack>.notice.info").count() == 0
                        assert after < before
                    view = page.evaluate("preview.view()")
                    assert view["theme"] == theme
                    head = page.locator('.foldhead:has([data-act="scheduleToggle"])')
                    actions = head.locator("button").evaluate_all(
                        "els=>els.map(e=>({act:e.dataset.act,x:e.getBoundingClientRect().x,"
                        "right:e.getBoundingClientRect().right,w:e.getBoundingClientRect().width,"
                        "h:e.getBoundingClientRect().height}))"
                    )
                    expected = ["scheduleToggle", "scheduleToggle"]
                    if scene != "S07-viewer":
                        expected.insert(1, "addSchedule")
                    assert [a["act"] for a in actions] == expected
                    assert all(a["w"] >= 43.99 and a["h"] >= 43.99 for a in actions)
                    assert all(
                        a["right"] <= actions[i + 1]["x"] for i, a in enumerate(actions[:-1])
                    )
                    for section in ("review", "schedule", "daily"):
                        page.locator(f'[data-act="{section}Toggle"]').last.click()
                        assert page.get_by_text("下次复习：12月15日。", exact=True).count() == 0
                    page.evaluate("([s,t])=>preview.show(s,t)", [scene, theme])
                    arrow = page.locator('[data-act="scheduleToggle"]').last
                    arrow.click()
                    changed = page.evaluate("preview.view()")
                    assert changed["scheduleOpen"] != view["scheduleOpen"]
                    assert changed["reviewOpen"] == view["reviewOpen"]
                    assert changed["dailyOpen"] == view["dailyOpen"]
                    page.locator('[data-act="scheduleToggle"]').first.click()
                    assert page.evaluate("preview.view().scheduleOpen") == view["scheduleOpen"]
                    if scene != "S07-viewer":
                        page.locator('[data-act="addSchedule"]').click()
                        assert page.evaluate("preview.view().modal") == "schedule"
                        assert page.evaluate("preview.view().scheduleOpen") == view["scheduleOpen"]
                        page.locator('[data-act="close"]').first.click()
                    page.evaluate("([s,t])=>preview.show(s,t)", [scene, theme])
                    for position in ("start", "end"):
                        page.locator("main").evaluate(
                            "(e,p)=>e.scrollTop=p==='end'?e.scrollHeight:0", position
                        )
                        target = OUT / f"{theme}-{scene}-{w}x{h}-{position}.png"
                        page.screenshot(path=target, animations="disabled")
                        exports.append(
                            {
                                "file": target.name,
                                "state": f"{scene} / {theme} / {position}",
                                "viewport": f"{w}x{h}",
                                "sha256": digest(target),
                            }
                        )
                    results.append(
                        {
                            "theme": theme,
                            "scene": scene,
                            "viewport": f"{w}x{h}",
                            "banner_after": 0,
                            "future_stack_before": before if scene == "S02-future" else None,
                            "stack_after": after,
                            "header_actions": actions,
                            "fold_add_actions": "PASS",
                            "overflow": False,
                        }
                    )
            page.close()
            old_page.close()
        browser.close()
    assert not errors, errors
    report = {
        "scope": "offline design only; no native/device/runtime acceptance",
        "chrome": version,
        "source_sha256": digest(HERE / "index.html"),
        "cases": results,
        "exports": exports,
        "errors": errors,
    }
    (HERE / "checks.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    lines = [
        f"# {HERE.name} — 删除未来复习提示并调整日程操作顺序",
        "",
        "- Status: AWAITING_APPROVAL",
        "- UI ID: UI-001",
        f"- Design Revision: {HERE.name}",
        "- Frontend baseline revision: FDB-20261107-05",
        "- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03",
        f"- Task Spec path and revision: {SPEC} / UI-INTERACTION-SPEC-06",
        f"- Frontend spec path: {HERE.relative_to(ROOT)}/FRONTEND-SPEC.md",
        f"- Editable design source path(s): {HERE.relative_to(ROOT)}/index.html; "
        f"{HERE.relative_to(ROOT)}/source.html",
        f"- Editable source SHA-256: {HERE.relative_to(ROOT)}/index.html="
        f"{digest(HERE / 'index.html')}; "
        f"{HERE.relative_to(ROOT)}/source.html={digest(HERE / 'source.html')}",
        f"- Build tool path: {HERE.relative_to(ROOT)}/render.py",
        f"- Build tool SHA-256: {digest(HERE / 'render.py')}",
        "- Approved by: PENDING",
        "- Approved at: PENDING",
        "- Approval evidence: PENDING；用户批注是需求输入，尚未具名批准06修订。",
        "",
        "Future notice removed; schedule actions are Add then trailing fold arrow.",
        "144 offline Chrome PNG exports; native geometry/device/release NOT_RUN.",
        "",
        "## Export manifest",
        "",
        "| File | State | Viewport | Scale | SHA-256 |",
        "| --- | --- | --- | --- | --- |",
    ]
    lines.extend(
        f"| {e['file']} | {e['state']} | {e['viewport']} | 1x | {e['sha256']} |" for e in exports
    )
    manifest = OUT / "APPROVAL.md"
    manifest.write_text("\n".join(lines) + "\n")
    print(
        json.dumps(
            {
                "cases": len(results),
                "exports": len(exports),
                "errors": errors,
                "source_sha256": report["source_sha256"],
            }
        )
    )


if __name__ == "__main__":
    export()
