"""Generate an offline settings-empty proposal; app files are read-only."""

import hashlib
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
BASE = HERE.parent / "DREV-20261212-UI-INTERACTION-06"
OUT = ROOT / "docs/design/frontend/snapshots/UI-001" / HERE.name
SPEC = "specs/active/UI-20261213-SETTINGS-EMPTY.md"
SCENES = ("S19-empty", "S19-viewer", "S19-archived")
SETTINGS = """function settings(){
if(!state.settingsEmpty)return configuredSettings();
const link=(a,title,sub,glyph)=>`<button class="row settings-link" data-act="${a}">
<span class="symbol">${icon(glyph)}</span><span class="grow"><b>${title}</b>
<small>${sub}</small></span><i class="chev"></i></button>`;
return header('按你们的节奏来','')+`<div class="stack settings-start-stack">
${state.viewer?note('你是只读成员，档案由家庭管理员建立。','info'):''}
<section class="panel settings-start"><div class="row start-title">
<span class="symbol">${icon('sprout')}</span><h2>还没有学习档案</h2></div>
<p class="sub">先为孩子建立档案，开始记录学习。</p>
${!state.viewer?act('createChild','建立学习档案','primary'):''}</section>
<section class="panel settings-links" aria-label="通用设置">
${link('family','家庭与成员','查看家庭与成员','user')}
${link('notifications','提醒设置','家人申请、课前一小时、每晚复习','clock')}
${link('style','界面风格',theme.name,'book')}</section>
${state.archived?`<section class="panel settings-links"><h2>已归档档案</h2>
${link('restoreChild','小禾的学习档案','已归档 · 查看或恢复','book')}</section>`:''}
<section class="settings-more"><h2>更多记录</h2><div class="panel settings-links">
${link('travel','旅行日记','查看孩子足迹与旅行照片','compass')}</div></section>
</div>`;}
"""
CSS = """.settings-start{text-align:left}.settings-start .start-title{border:0;padding:0;
min-height:44px;margin-bottom:12px}.settings-start .start-title h2{font-size:20px}
.settings-start .primary{margin-top:20px}.settings-links{padding:0 16px}
.settings-link{width:100%;text-align:left;min-height:68px;gap:12px}
.settings-link b{font-size:16px}.settings-links h2{padding-top:16px}
.settings-more h2{margin:4px 0 12px;font-size:17px}
"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    manifest = OUT / "APPROVAL.md"
    if manifest.exists() and "- Status: AWAITING_APPROVAL" not in manifest.read_text():
        raise SystemExit("Approved artifacts are immutable")
    assert sha(BASE / "index.html") == (
        "0b44520e58dbdc915fdb4919349c205fcd7c519389e5630c7161758f25d9e3f5"
    )
    scenes = """['S19-empty','设置','无档案 / 管理员','settings',
{settingsEmpty:true,nochild:true}],
['S19-viewer','设置','无档案 / 只读','settings',
{settingsEmpty:true,nochild:true,viewer:true}],
['S19-archived','设置','无活跃档案 / 已归档','settings',
{settingsEmpty:true,nochild:true,archived:true}],"""
    for name in ("source.html", "index.html"):
        source = (BASE / name).read_text()
        source = source.replace("const scenes=[", "const scenes=[\n" + scenes)
        old = next(line for line in source.splitlines() if line.startswith("function settings()"))
        source = source.replace(
            old, old.replace("function settings()", "function configuredSettings()")
        )
        source = source.replace("function bookContent()", SETTINGS + "function bookContent()")
        source = source.replace("</style>", CSS + "</style>")
        source = source.replace("DREV-20261212-UI-INTERACTION-06", HERE.name)
        source = source.replace("交互减法设计06", "设置空态优化（待批准）")
        source = source.replace("||'S03-zero'", "||'S19-empty'")
        (HERE / name).write_text(source)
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
    results, exports, errors = [], [], []
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        version = browser.version
        for w, h in policy["byBaseline"][policy["current"]].items():
            page = browser.new_page(viewport={"width": int(w), "height": h})
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on(
                "request",
                lambda r: (
                    errors.append(r.url) if not r.url.startswith(("file:", "data:")) else None
                ),
            )
            page.goto((HERE / "index.html").as_uri() + f"?export&width={w}")
            for theme in themes:
                for scene in SCENES:
                    page.evaluate("([s,t])=>preview.show(s,t)", [scene, theme])
                    assert page.locator('[data-act="createChild"]').count() == (
                        scene != "S19-viewer"
                    )
                    assert page.locator('[data-act="family"]').count() == 1
                    assert page.locator('[data-act="notifications"]').count() == 1
                    assert page.locator('[data-act="style"]').count() == 1
                    assert page.locator('[data-act="travel"]').count() == 1
                    assert page.locator('[data-act="restoreChild"]').count() == (
                        scene == "S19-archived"
                    )
                    assert page.locator("main").evaluate("e=>e.scrollWidth<=e.clientWidth")
                    targets = page.locator("#phone button").evaluate_all(
                        "es=>es.map(e=>({w:e.getBoundingClientRect().width,"
                        "h:e.getBoundingClientRect().height}))"
                    )
                    assert all(t["w"] >= 43.99 and t["h"] >= 43.99 for t in targets)
                    for position in ("start", "end"):
                        page.locator("main").evaluate(
                            "(e,p)=>e.scrollTop=p==='end'?e.scrollHeight:0", position
                        )
                        target = OUT / f"{theme}-{scene}-{w}x{h}-{position}.png"
                        page.screenshot(path=target, animations="disabled")
                        exports.append(
                            {
                                "file": target.name,
                                "state": f"{scene}/{theme}/{position}",
                                "viewport": f"{w}x{h}",
                                "sha256": sha(target),
                            }
                        )
                    results.append(
                        {
                            "scene": scene,
                            "theme": theme,
                            "viewport": f"{w}x{h}",
                            "controls": "PASS",
                            "overflow": False,
                        }
                    )
            page.close()
        browser.close()
    assert not errors, errors
    (HERE / "checks.json").write_text(
        json.dumps(
            {
                "chrome": version,
                "cases": results,
                "exports": exports,
                "errors": errors,
                "scope": "offline design only",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    rel = HERE.relative_to(ROOT)
    lines = [
        f"# {HERE.name}",
        "",
        "- Status: AWAITING_APPROVAL",
        "- UI ID: UI-001",
        f"- Design Revision: {HERE.name}",
        "- Frontend baseline revision: FDB-20261107-05",
        "- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03",
        f"- Task Spec path and revision: {SPEC} / SETTINGS-EMPTY-SPEC-01",
        f"- Frontend spec path: {rel}/FRONTEND-SPEC.md",
        f"- Editable design source path(s): {rel}/index.html; {rel}/source.html",
        f"- Editable source SHA-256: {rel}/index.html={sha(HERE / 'index.html')}; "
        f"{rel}/source.html={sha(HERE / 'source.html')}",
        f"- Build tool path: {rel}/render.py",
        f"- Build tool SHA-256: {sha(HERE / 'render.py')}",
        "- Approved by: PENDING",
        "- Approved at: PENDING",
        "- Approval evidence: PENDING",
        "",
        "Offline only. Native/device/cloud acceptance NOT_RUN.",
        "",
        "| File | State | Viewport | Scale | SHA-256 |",
        "| --- | --- | --- | --- | --- |",
    ]
    lines.extend(
        f"| {e['file']} | {e['state']} | {e['viewport']} | 1x | {e['sha256']} |" for e in exports
    )
    manifest.write_text("\n".join(lines) + "\n")
    print(
        json.dumps(
            {
                "cases": len(results),
                "exports": len(exports),
                "source_sha256": sha(HERE / "index.html"),
                "errors": errors,
            }
        )
    )


if __name__ == "__main__":
    main()
