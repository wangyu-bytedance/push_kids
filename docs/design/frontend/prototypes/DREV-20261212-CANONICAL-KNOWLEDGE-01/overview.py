"""Compose the three candidate screens into local review sheets."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
OUT = ROOT / "specs/evidence/design-intake-20261212"
OUT.mkdir(parents=True, exist_ok=True)
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"
items = [
    ("CANONICAL-KNOWLEDGE-01", "multiple", "01  知识归属与去重"),
    ("AUTO-INTAKE-01", "photos", "02  统一录入与自动保存"),
    ("FOCUSED-REVIEW-01", "ready", "04  知识与本次考点"),
]
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    for theme in ["original", "midnight"]:
        sheet = Image.new("RGB", (1266, 958), "#eef0e9" if theme == "original" else "#172128")
        draw = ImageDraw.Draw(sheet)
        font = ImageFont.truetype(FONT, 22)
        small = ImageFont.truetype(FONT, 15)
        ink = "#203e30" if theme == "original" else "#edd4ad"
        for idx, (suffix, scene, title) in enumerate(items):
            page = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
            path = HERE.parent / ("DREV-20261212-" + suffix) / "index.html"
            page.goto(path.as_uri() + "?export&width=390&theme=" + theme + "&scene=" + scene)
            page.wait_for_timeout(120)
            shot = OUT / (theme + "-" + suffix + "-main.png")
            page.screenshot(path=shot, animations="disabled")
            draw.text((24 + idx * 414, 17), title, font=font, fill=ink)
            sheet.paste(Image.open(shot), (24 + idx * 414, 62))
            page.close()
        draw.text(
            (24, 925),
            "知芽 · 设计候选，待用户批准 · 虚构样例 · 390×844 · 浏览器示意，原生验收待实施",
            font=small,
            fill=ink,
        )
        sheet.save(OUT / ("overview-" + theme + ".png"))
    browser.close()
print("Created original and midnight overview sheets")
