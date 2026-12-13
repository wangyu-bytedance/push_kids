"""Render one offline design revision. Refuse to rewrite approved snapshots."""

import argparse
import hashlib
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
REV = "DREV-20261212-EDU-LEARNING-01"
SOURCE = ROOT / "docs/design/frontend/prototypes" / REV / "index.html"
OUT = ROOT / "docs/design/frontend/snapshots/UI-001" / REV
APPROVAL = OUT / "APPROVAL.md"
POLICY = json.loads((ROOT / "tools/frontend_viewports.json").read_text())
MATRIX = POLICY["byBaseline"]["FDB-20261107-05"]

LAYOUT = """() => {
 const main = document.querySelector("main")
 const issues = []
 const phone = document.querySelector("#phone")
 if (phone.scrollWidth > innerWidth || main.scrollWidth > main.clientWidth + 1)
   issues.push('page overflow')
 const controls = [...phone.querySelectorAll("button,input,select,textarea")]
 for (const b of controls) {
   const r = b.getBoundingClientRect(), parent = b.parentElement.getBoundingClientRect()
   if (r.width < 43.99 || r.height < 43.99 || r.left < -1 || r.right > innerWidth+1 ||
       r.left < parent.left-1 || r.right > parent.right+1 ||
       b.scrollWidth > b.clientWidth+1 ||
       !b.matches("textarea") && b.scrollHeight > b.clientHeight+1)
     issues.push([b.dataset.to || b.id, r.width, r.height, r.left, r.right,
                  b.scrollWidth, b.clientWidth])
 }
 for (const g of phone.querySelectorAll(".split,.seg,.grid,.cols,.between")) {
   const rects = [...g.children].map(b=>b.getBoundingClientRect())
   for (let i=1;i<rects.length;i++) {
     const a=rects[i-1], b=rects[i]
     if (b.top < a.bottom-1 && b.left < a.right+7.9) issues.push(["gap",g.className])
     if (!g.matches(".between") && Math.abs(a.width-b.width)>1) issues.push(["width",g.className])
   }
 }
 const visible = controls.filter(b=>
    !b.hasAttribute("aria-label")&&!b.innerText.trim()&&b.tagName==="BUTTON")
 if (visible.length) issues.push('unnamed button')
 return {issues,controls:controls.length,body:main.clientHeight,
   scroll:main.scrollHeight-main.clientHeight,
   minWidth:Math.min(...controls.map(el=>el.getBoundingClientRect().width)),
   minHeight:Math.min(...controls.map(el=>el.getBoundingClientRect().height))}
}"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exercise(page):
    def start(scene):
        page.evaluate("s=>reset(s)", scene)

    def tap(action):
        page.locator('#phone [data-to="' + action + '"]').first.click()

    def state():
        return page.evaluate("scene")

    start("review")
    tap("sources")
    tap("source")
    tap("continued")
    assert "第 5 至 12 小问" in page.locator("main").inner_text()
    tap("origin")
    assert state() == "sources"
    start("review")
    tap("definition")
    tap("approve")
    assert state() == "defined" and "确认保存 2 项" in page.locator("footer").inner_text()
    tap("submit")
    assert "已保存 2 项" in page.locator("main").inner_text()
    start("review")
    tap("pick-hanzi")
    assert page.locator('[data-to="submit"]').is_disabled()
    tap("edit")
    page.locator("#name").fill("")
    tap("edited")
    assert state() == "invalid"
    start("backfill")
    assert page.locator('[data-to="date"]').is_disabled()
    tap("chapter0")
    tap("date")
    assert page.locator('[data-to="finishBack"]').is_disabled()
    assert page.locator('[data-to="opt"]').get_attribute("aria-checked") == "false"
    page.locator("#day").fill("2026-11-18")
    tap("finishBack")
    assert state() == "backdone" and "没有新增复习" in page.locator("main").inner_text()
    start("all")
    tap("unit0")
    assert "已选 123 项" in page.locator("footer").inner_text()
    tap("date")
    assert "剩余 23 项" in page.locator("main").inner_text()
    page.locator("#day").fill("2026-11-18")
    tap("finishBack")
    assert "已补录 100 项" in page.locator("main").inner_text()
    tap("many")
    tap("date")
    tap("finishBack")
    assert "已补录 123 项" in page.locator("main").inner_text()
    start("remaining")
    tap("definition")
    tap("approve")
    assert "确认保存 1 项" in page.locator("footer").inner_text()
    start("blank")
    assert page.locator('[data-to="upload"]').is_disabled()
    page.locator("#text").fill("合成文字")
    tap("upload")
    tap("cancel")
    tap("cancelled")
    assert state() == "cancelled"
    start("review")
    tap("questions")
    tap("reassign")
    tap("stale")
    assert "已过期" in page.locator("main").inner_text()
    start("readonly")
    assert not page.locator('[data-to="submit"]').count()
    start("forbidden")
    assert "小禾" not in page.locator("main").inner_text()


def render(export):
    if export and APPROVAL.exists() and "- Status: AWAITING_APPROVAL" not in APPROVAL.read_text():
        raise RuntimeError("Refusing to replace a frozen or unknown manifest")
    rows, records, errors = [], [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        version = browser.version
        for w, h in MATRIX.items():
            width = int(w)
            page = browser.new_page(
                viewport={"width": width, "height": h},
                locale="zh-CN",
                device_scale_factor=1,
                timezone_id="Asia/Shanghai",
            )
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.route("https://**", lambda route: route.abort())
            page.route("http://**", lambda route: route.abort())
            page.goto(SOURCE.as_uri() + "?export&width=" + w)
            page.evaluate("document.fonts.ready")
            scenes = page.evaluate("scenes")
            exercise(page)
            for key, label in scenes.items():
                page.evaluate("s=>reset(s)", key)
                page.evaluate("Promise.all([...document.images].map(i => i.decode()))")
                data = page.evaluate(LAYOUT)
                if key in ("entry", "blank", "nine", "denied", "legacy"):
                    host = page.evaluate("""() => {
                      const rect = el => {
                        const {x,y,width,height}=el.getBoundingClientRect()
                        return {x,y,width,height}
                      }
                      const camera=document.querySelector('.tabs .active span')
                      const seg=document.querySelector('main .seg')
                      const expected=document.createElement('div')
                      expected.innerHTML=icon('camera')
                      return {camera:rect(camera),seg:rect(seg),
                        main:rect(document.querySelector('main')),
                        glyph:camera.querySelector('svg').isEqualNode(expected.firstChild),
                        radius:getComputedStyle(seg).borderRadius}
                    }""")
                    data["host"] = host
                    camera = host["camera"]
                    assert host["glyph"]
                    assert abs(camera["x"] + camera["width"] / 2 - width / 2) < 1
                    assert camera["width"] == camera["height"] == 52
                    assert camera["y"] >= host["main"]["y"] + host["main"]["height"]
                    assert host["radius"] == "999px"
                    if key == "entry":
                        submit = page.locator('main [data-to="upload"]').bounding_box()
                        assert submit["y"] + submit["height"] <= camera["y"] - 8
                records.append(dict(scene=key, width=width, **data))
                if data["issues"]:
                    errors.append([key, w, data["issues"]])
                if not export:
                    continue
                positions = list(range(0, data["scroll"], max(1, data["body"] - 48)))
                positions.append(data["scroll"])
                for i, top in enumerate(positions):
                    page.locator("main").evaluate("(el,y)=>el.scrollTop=y", top)
                    name = f"original-{key}-{w}x{h}" + (f"-scroll{i}" if i else "") + ".png"
                    path = OUT / name
                    page.screenshot(path=path, animations="disabled")
                    rows.append(
                        f"| {name} | original / {key} / {label} / y={top} | "
                        f"{width}x{h} | 1x | {sha(path)} |"
                    )
            page.close()
        browser.close()
    print(f"Chromium {version}, {len(scenes)} scenes, {len(records)} views, {len(rows)} PNGs")
    if errors:
        print(json.dumps(errors, ensure_ascii=False))
        raise SystemExit(1)
    if not export:
        return
    path = SOURCE.relative_to(ROOT)
    manifest = f"""# EDU-07 · 学习录入、核对与教材补录

- Status: AWAITING_APPROVAL
- UI ID: UI-001
- Design Revision: {REV}
- Frontend baseline revision: FDB-20261107-05
- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Task Spec path and revision: specs/active/EDU-07-LEARNING-MINIPROGRAM-UI.md / EDU-07-SPEC-02
- Frontend spec path: {path}
- Editable design source path(s): {path}
- Editable source SHA-256: {path}={sha(SOURCE)}
- Approved by: PENDING
- Approved at: PENDING
- Approval evidence: PENDING

设计说明内嵌于源稿「审阅说明与界面边界」。仅原始风格，{len(scenes)} 个合成场景，
{len(records)} 组逻辑视口，含滚动续屏共 {len(rows)} 张 PNG。y 为正文的纵向滚动偏移。
浏览器稿不替代原生节点、真机、真实回执或内容评测。其余五主题延期。未授权生产实施与发布。

## Export manifest

| File | State | Viewport | Scale | SHA-256 |
| --- | --- | --- | --- | --- |
"""
    APPROVAL.write_text(manifest + "\n".join(rows) + "\n")
    result = dict(
        revision=REV,
        chromium=version,
        source_sha256=sha(SOURCE),
        renderer_sha256=sha(Path(__file__)),
        manifest_sha256=sha(APPROVAL),
        design_only=True,
        scenes=len(scenes),
        exports=len(rows),
        views=records,
    )
    (HERE / "browser.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--export", action="store_true", help="Write pending design PNGs and SHA manifest"
    )
    options = parser.parse_args()
    if options.export:
        OUT.mkdir(parents=True, exist_ok=True)
    render(options.export)
