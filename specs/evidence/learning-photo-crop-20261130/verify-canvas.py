"""Verify the production crop geometry and Canvas transforms with synthetic browser pixels."""

import base64
import io
import json
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
CROP = ROOT / "apps/miniprogram/pages/learning-photo-crop"


def fixture(width, height, mode, exif_orientation=None):
    image = Image.new("RGB", (width, height))
    mid_x, mid_y = width // 2, height // 2
    for box, color in [
        ((0, 0, mid_x, mid_y), "red"),
        ((mid_x, 0, width, mid_y), (0, 255, 0)),
        ((0, mid_y, mid_x, height), "blue"),
        ((mid_x, mid_y, width, height), "yellow"),
    ]:
        image.paste(color, box)
    options = {}
    if exif_orientation:
        exif = image.getexif()
        exif[274] = exif_orientation
        options["exif"] = exif
    output = io.BytesIO()
    image.save(output, mode, **options)
    return f"data:image/{mode.lower()};base64," + base64.b64encode(output.getvalue()).decode()


CHECK = """async ({ modules, cases }) => {
  const output = document.createElement("canvas");
  output.createImage = () => new Image();
  const files = new Map();
  let pathId = 0;
  let current;
  const wx = {
    getImageInfo({success}) {success(current.info);},
    getFileInfo({filePath, success}) {success({size: files.get(filePath).size});},
    canvasToTempFilePath({canvas, fileType, quality, destWidth, destHeight, success}) {
      if (canvas.width !== destWidth || canvas.height !== destHeight) throw Error("export size");
      canvas.toBlob((blob) => {
        const path = "synthetic-" + (++pathId);
        const size = current.oversized && fileType === "png" ? 11 * 1024 * 1024 : blob.size;
        files.set(path, {blob, size});
        success({tempFilePath: path});
      }, fileType === "jpg" ? "image/jpeg" : "image/png", quality);
    },
    getFileSystemManager() {return {unlink({filePath}) {files.delete(filePath);}};}
  };
  const loaded = {};
  function load(name) {
    if (!loaded[name]) {
      const module = {exports: {}};
      new Function("module", "require", "wx", modules[name])(module, load, wx);
      loaded[name] = module.exports;
    }
    return loaded[name];
  }
  const {loadImage, exportCrop} = load("./canvas");
  const rows = [];
  for (current of cases) {
    const source = await loadImage(output, current.src);
    const path = await exportCrop(output, source, current.rect, () => true);
    const blob = files.get(path).blob;
    const bitmap = await createImageBitmap(blob);
    const check = document.createElement("canvas");
    check.width = bitmap.width;
    check.height = bitmap.height;
    const ctx = check.getContext("2d");
    ctx.drawImage(bitmap, 0, 0);
    const pixel = [...ctx.getImageData(check.width / 2, check.height / 2, 1, 1).data].slice(0, 3);
    rows.push({name: current.name, width: check.width, height: check.height, pixel,
        format: blob.type, retained: files.size,
        canvasReleased: output.width === 1 && output.height === 1});
    bitmap.close();
    files.clear();
  }
  return rows;
}"""


def case(name, media, width, height, rect, orientation="up", exif=None, oversized=False):
    left, top, right, bottom = rect
    return {
        "name": name,
        "src": fixture(width, height, media, exif),
        "info": {
            "width": width,
            "height": height,
            "type": media.lower(),
            "orientation": orientation,
        },
        "rect": {"l": left, "t": top, "r": right, "b": bottom},
        "oversized": oversized,
    }


def main():
    cases = [
        case("PNG 四角", "PNG", 240, 360, (500, 500, 1000, 1000)),
        case("EXIF 6 浏览器已旋转", "JPEG", 240, 360, (0, 0, 500, 500), "right", exif=6),
        case("EXIF 6 原始像素", "JPEG", 240, 360, (0, 0, 500, 500), "right"),
        case("EXIF 2 原始像素", "JPEG", 240, 360, (0, 0, 500, 500), "up-mirrored"),
        case("长截图上半部", "PNG", 1080, 5400, (500, 0, 1000, 500)),
        case("PNG 超限后用 JPEG", "PNG", 240, 360, (500, 500, 1000, 1000), oversized=True),
    ]
    modules = {
        f"./{name}": (CROP / f"{name}.js").read_text(encoding="utf-8")
        for name in ("geometry", "selection", "canvas")
    }
    modules["../../presentation/theme/registry"] = (
        CROP.parents[1] / "presentation/theme/registry.js"
    ).read_text(encoding="utf-8")
    with sync_playwright() as play:
        browser = play.chromium.launch()
        page = browser.new_page()
        rows = page.evaluate(CHECK, {"cases": cases, "modules": modules})
    expected = [
        (120, 180, (255, 255, 0), "image/png"),
        (180, 120, (0, 0, 255), "image/jpeg"),
        (180, 120, (0, 0, 255), "image/jpeg"),
        (120, 180, (0, 255, 0), "image/jpeg"),
        (540, 2700, (0, 255, 0), "image/png"),
        (120, 180, (255, 255, 0), "image/jpeg"),
    ]
    assert len(rows) == len(expected)
    for index, (width, height, color, media) in enumerate(expected):
        row = rows[index]
        assert (row["width"], row["height"], row["format"]) == (width, height, media), row
        assert len(row["pixel"]) == len(color)
        assert max(abs(actual - color[i]) for i, actual in enumerate(row["pixel"])) <= 4, row
        assert row["retained"] == 1 and row["canvasReleased"], row
    print(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
