"""Export candidate designs from the authoritative theme/viewport registries."""

import hashlib
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
REV = HERE.name
OUT = ROOT / "docs/design/frontend/snapshots/UI-001" / REV
SCENES = [
    "inventory",
    "inventory-answer",
    "record",
    "today",
    "loading",
    "error",
    "missing",
    "readonly-long",
]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    approval = OUT / "APPROVAL.md"
    if approval.exists() and "- Status: APPROVED" in approval.read_text():
        raise SystemExit("Approved design is immutable")
    themes = json.loads(
        subprocess.check_output(
            [
                "node",
                "-p",
                "JSON.stringify(require('./apps/miniprogram/presentation/theme/registry').listThemes().map(({id,name,tokens})=>({id,name,tokens})))",
            ],
            cwd=ROOT,
            text=True,
        )
    )
    policy = json.loads((ROOT / "tools/frontend_viewports.json").read_text())
    sizes = policy["byBaseline"][policy["current"]]
    preview = HERE / "index.html"
    preview.write_text(
        (HERE / "source.html")
        .read_text()
        .replace("__THEMES__", json.dumps(themes, ensure_ascii=False))
    )
    rows = []
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="chrome")
        for width, height in sizes.items():
            page = browser.new_page(
                viewport={"width": int(width), "height": height}, device_scale_factor=1
            )
            for theme in themes:
                for scene in SCENES:
                    page.goto(preview.as_uri() + f"?export=1&theme={theme['id']}&scene={scene}")
                    page.evaluate("document.fonts.ready")
                    audit = page.evaluate(
                        """() => ({
                            overflow:document.documentElement.scrollWidth>innerWidth,
                            small:[...document.querySelectorAll('button,summary')]
                              .filter(n=>n.getClientRects().length)
                              .filter(n=>{const r=n.getBoundingClientRect();
                                return r.width<44||r.height<44}).length
                        })"""
                    )
                    if audit["overflow"] or audit["small"]:
                        raise ValueError((theme["id"], scene, width, audit))
                    name = f"{theme['id']}-{scene}-{width}x{height}.png"
                    page.screenshot(path=str(OUT / name), full_page=True)
                    rows.append(
                        {
                            "file": name,
                            "theme": theme["id"],
                            "state": scene,
                            "viewport": f"{width}x{height}",
                            "scale": 1,
                            "capture": "full-page",
                            "sha256": digest(OUT / name),
                            **audit,
                        }
                    )
            page.close()
        browser.close()
    (OUT / "exports.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    source_path = preview.relative_to(ROOT).as_posix()
    lines = [
        f"# {REV} — 候选设计审批清单",
        "",
        "- Status: AWAITING_APPROVAL",
        "- UI ID: UI-001",
        f"- Design Revision: {REV}",
        f"- Frontend baseline revision: {policy['current']}",
        "- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03",
        "- Task Spec path and revision: "
        "specs/active/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md / CATALOG-DETAILS-SPEC-01",
        f"- Editable design source path(s): {source_path}",
        f"- Editable source SHA-256: {source_path}={digest(preview)}",
        "- Approved by: PENDING",
        "- Approved at: PENDING",
        "- Approval evidence: PENDING",
        "",
        f"HTML候选导出{len(rows)}份，六主题×两视口×八状态。导出为固定视口下的完整滚动内容截图，允许高度超过视口，不隐藏溢出。横向溢出与44px热区检查PASS。原生节点、截图、系统大字、读屏与真机NOT_RUN；不将HTML设计导出作原生验收。",
        "",
        "| File | State | Viewport | Scale | SHA-256 |",
        "| --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| {r['file']} | {r['theme']}/{r['state']} | {r['viewport']} | "
        f"1x full-page | {r['sha256']} |"
        for r in rows
    ]
    approval.write_text("\n".join(lines) + "\n")
    print(
        json.dumps(
            {
                "exports": len(rows),
                "themes": len(themes),
                "viewports": sizes,
                "source_sha256": digest(preview),
                "geometry": "PASS_DESIGN_ONLY",
            }
        )
    )


if __name__ == "__main__":
    main()
