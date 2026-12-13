"""Render EDU-08 design states only, with no application imports or external calls."""

import hashlib
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REV = "DREV-20261212-EDU-MISTAKES-01"
SOURCE = Path(f"docs/design/frontend/prototypes/{REV}/index.html")
OUT = ROOT / "docs/design/frontend/snapshots/UI-019" / REV
MANIFEST = OUT / "APPROVAL.md"
SPEC = "specs/active/EDU-08-MISTAKE-MINIPROGRAM-UI.md"
POLICY = json.loads((ROOT / "tools/frontend_viewports.json").read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


CHECK = """async () => {
  await document.fonts.ready;
  await Promise.all([...document.images].map(x => x.decode()));
  const phone = document.querySelector('#phone');
  const issues = [];
  let controls = 0;
  for(const el of phone.querySelectorAll('*')) {
    if(!(el instanceof HTMLElement) || !el.getClientRects().length) continue;
    const r=el.getBoundingClientRect();
    if(el.clientWidth && el.scrollWidth>el.clientWidth+1)
      issues.push('overflow '+el.tagName+'.'+el.className);
    if(!el.matches('button,select,input:not([type=checkbox]),label.check,textarea')) continue;
    controls++;
    if(r.width<43.99 || r.height<43.99) issues.push('small '+el.outerHTML.slice(0,50));
    if(r.x< -1 || r.right>phone.clientWidth+1) issues.push('edge '+el.tagName);
    if(el.dataset.go && el.dataset.go!=='pick' && !pages[el.dataset.go])
      issues.push('target '+el.dataset.go);
  }
  for(const group of phone.querySelectorAll('.pair,.trio,.grid')) {
    const rects=[...group.children].map(x=>x.getBoundingClientRect());
    const widths=rects.map(r=>r.width);
    if(Math.max(...widths)-Math.min(...widths)>1) issues.push('width');
    rects.forEach((r,i)=>rects.slice(i+1).forEach(s=>{
      if(Math.max(s.left-r.right,s.top-r.bottom)<7.99) issues.push('gap');
    }));
  }
  const scroll=document.querySelector('.body')||document.querySelector('main');
  return {issues,controls,height:scroll.clientHeight,range:scroll.scrollHeight-scroll.clientHeight};
}"""


def exercise(page):
    paths = [
        [
            "input",
            "photos",
            "assisted",
            "processing",
            "batch",
            "unclear",
            "cnSource",
            "unclear",
            "accepted",
        ],
        [
            "batch",
            "geometry",
            "supplement",
            "batch",
            "correct",
            "enSource",
            "correct",
            "reopen",
            "reopened",
        ],
        ["batch", "evidence", "source", "zoom", "source", "evidence", "withdraw", "withdrawn"],
        ["batch", "unclear", "edit", "edited", "excluded"],
        ["groups", "drill", "detail", "history", "previous"],
        ["before", "mark", "markedDone"],
        ["groups", "filter", "unmatched", "unknown", "match"],
        ["batch", "retry", "failed", "unclear"],
        ["batch", "evidence", "learn"],
    ]
    for start, *steps in paths:
        page.evaluate("id=>show(id)", start)
        for step in steps:
            root = ".dialog" if page.locator(".dialog").count() else "main"
            page.locator(f'{root} [data-go="{step}"]').first.click(timeout=3000)
            assert page.evaluate("scene") == step, step
    assert page.locator(".dialog .primary").is_disabled()
    page.locator("#learn").check()
    page.locator(".dialog .primary").click()
    assert page.evaluate("scene") == "learned"
    return len(paths)


def run():
    assert POLICY["current"] == "FDB-20261107-05"
    if MANIFEST.exists():
        assert "- Status: AWAITING_APPROVAL" in MANIFEST.read_text()
    OUT.mkdir(exist_ok=True, parents=True)
    rows, checks, errors, external, journeys = [], [], [], [], {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        version = browser.version
        for width, height in POLICY["byBaseline"][POLICY["current"]].items():
            page = browser.new_page(viewport={"width": int(width), "height": height}, offline=True)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on(
                "request",
                lambda r: (
                    external.append(r.url.split(":")[0]) if r.url.startswith("http") else None
                ),
            )
            page.goto((ROOT / SOURCE).as_uri() + f"?export&w={width}")
            states = page.evaluate("cases")
            assert len(set(s["id"] for s in states)) == len(states)
            journeys[width] = exercise(page)
            # Keep the final focused/scrolling element from the journey out of the exports.
            page.reload()
            for state in states:
                key = state["id"]
                page.evaluate("id=>show(id)", key)
                result = page.evaluate(CHECK)
                assert not result["issues"], (key, width, result)
                stops = [0]
                while stops[-1] < result["range"]:
                    stops.append(min(result["range"], stops[-1] + result["height"] - 90))
                for i, top in enumerate(stops):
                    page.evaluate("y=>($('.body')||$('main')).scrollTop=y", top)
                    filename = f"{key}-{width}" + (f"-{i + 1}" if i else "") + ".png"
                    path = OUT / filename
                    page.screenshot(path=path, animations="disabled")
                    label = f"{state['section']} · {state['title']} · {i + 1}/{len(stops)}"
                    rows.append(f"| {filename} | {label} | {width}×{height} | 1x | {sha(path)} |")
                checks.append(dict(state=key, width=int(width), tops=stops, **result))
            page.close()
        browser.close()
    assert not errors and not external, (errors, external)
    rendered = {row.split("|")[1].strip() for row in rows}
    assert len(rendered) == len(rows)
    assert rendered == {p.name for p in OUT.glob("*.png")}, {
        p.name for p in OUT.glob("*.png")
    } - rendered
    summary = dict(
        browser=version,
        source=sha(ROOT / SOURCE),
        states=len(states),
        groups=len(checks),
        screenshots=len(rows),
        paths=journeys,
        errors=errors,
        network=external,
    )
    (HERE / "browser.json").write_text(json.dumps(dict(**summary, checks=checks), indent=2) + "\n")
    MANIFEST.write_text(
        f"""# {REV} · 原始风格多科错题

- Status: AWAITING_APPROVAL
- UI ID: UI-019
- Design Revision: {REV}
- Frontend baseline revision: FDB-20261107-05
- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Task Spec path and revision: {SPEC} / EDU-08-SPEC-02
- Frontend spec path: {SOURCE}
- Editable design source path(s): {SOURCE}
- Editable source SHA-256: {SOURCE}={summary["source"]}
- Build tool path: {Path(__file__).resolve().relative_to(ROOT)}
- Build tool SHA-256: {sha(Path(__file__))}
- Approved by: PENDING
- Approved at: PENDING
- Approval evidence: PENDING

原始风格 {len(states)} 个独立设计场景 × 两档竖屏，含滚动续图共 {len(rows)} 张。
场景导航与可编辑设计同文件。仅离线合成数据。详见[设计与交接](../../../../../../specs/evidence/education-20261212/EDU-08/HANDOFF.md)。
未批准，未验证原生、设备、真实内容或发布。其他五主题延期。

## Export manifest

| File | State | Viewport | Scale | SHA-256 |
| --- | --- | --- | --- | --- |
"""
        + "\n".join(rows)
        + "\n"
    )
    print(summary)


if __name__ == "__main__":
    run()
