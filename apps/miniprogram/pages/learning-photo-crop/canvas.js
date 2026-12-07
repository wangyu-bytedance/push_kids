const { RANGE, imageOrientation, pixelRegion } = require("./geometry");
const { discardCrops } = require("./selection");
const { getTheme } = require("../../presentation/theme/registry");

const FILE_LIMIT = 10 * 1024 * 1024;
const DECODE_LIMIT = 16_000_000;
const OUTPUT_LIMIT = 8_000_000;
const OUTPUT_EDGE = 4096;
const READ_ERROR = "照片暂时无法读取，可以保留整图或重新选择。";
const EXPORT_ERROR = "未能生成裁剪图，可重试或取消裁剪。";

function fileSize(path) {
  return new Promise((resolve, reject) => wx.getFileInfo({
    filePath: path,
    success: ({ size }) => resolve(size),
    fail: reject
  }));
}

function loadImage(canvas, path) {
  if (!wx.getImageInfo) return Promise.reject(new Error(READ_ERROR));
  return new Promise((resolve, reject) => wx.getImageInfo({ src: path, success: resolve, fail: reject }))
    .then((info) => {
      if (!(info.width > 0 && info.height > 0 && info.width * info.height <= DECODE_LIMIT)) {
        throw new Error("照片尺寸过大，无法在本机裁剪。");
      }
      return new Promise((resolve, reject) => {
        const image = canvas.createImage();
        image.onload = () => {
          if (!(image.width > 0 && image.height > 0 && image.width * image.height <= DECODE_LIMIT)) {
            reject(new Error(READ_ERROR));
          } else {
            resolve(imageOrientation(image, info));
          }
        };
        image.onerror = () => reject(new Error(READ_ERROR));
        image.src = path;
      });
    });
}

function draw(context, source, xScale, yScale, x, y) {
  const [a, b, c, d, e, f] = source.matrix;
  context.setTransform(a * xScale, b * yScale, c * xScale, d * yScale, x + e * xScale, y + f * yScale);
  context.drawImage(source.image, 0, 0);
}

function paint(canvas, stage, source, fit, dpr, selection, themeId, showHandles) {
  const width = Math.round(stage.width * dpr);
  const height = Math.round(stage.height * dpr);
  if (canvas.width !== width) canvas.width = width;
  if (canvas.height !== height) canvas.height = height;
  const context = canvas.getContext("2d");
  context.setTransform(1, 0, 0, 1, 0, 0);
  context.clearRect(0, 0, width, height);
  draw(context, source, fit.width * dpr / source.width,
    fit.height * dpr / source.height, fit.x * dpr, fit.y * dpr);
  context.setTransform(dpr, 0, 0, dpr, fit.x * dpr, fit.y * dpr);
  // Native Canvas can paint above WXML, so the photo and its guides share one drawing surface.
  const l = fit.width * selection.l / RANGE;
  const r = fit.width * selection.r / RANGE;
  const t = fit.height * selection.t / RANGE;
  const b = fit.height * selection.b / RANGE;
  const tokens = getTheme(themeId).tokens;
  context.fillStyle = tokens["pk-photo-mask"];
  context.fillRect(0, 0, fit.width, t);
  context.fillRect(0, b, fit.width, fit.height - b);
  context.fillRect(0, t, l, b - t);
  context.fillRect(r, t, fit.width - r, b - t);
  context.strokeStyle = tokens["pk-photo-mask"];
  context.lineWidth = 4;
  context.strokeRect(l, t, r - l, b - t);
  context.strokeStyle = tokens["pk-photo-ink"];
  context.lineWidth = 2;
  context.strokeRect(l, t, r - l, b - t);
  context.beginPath();
  for (const step of [1 / 3, 2 / 3]) {
    const x = l + (r - l) * step;
    const y = t + (b - t) * step;
    context.moveTo(x, t);
    context.lineTo(x, b);
    context.moveTo(l, y);
    context.lineTo(r, y);
  }
  context.globalAlpha = .52;
  context.lineWidth = 1;
  context.stroke();
  context.globalAlpha = 1;
  if (!showHandles) return;
  context.fillStyle = tokens["pk-photo-ink"];
  context.strokeStyle = tokens["pk-photo-mask"];
  for (const [x, y] of [[l, t], [r, t], [l, b], [r, b]]) {
    context.beginPath();
    context.arc(x, y, 6, 0, 2 * Math.PI);
    context.fill();
    context.stroke();
  }
}

async function exportFile(canvas, fileType, region, width, height, source, isCurrent) {
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext("2d");
  if (fileType === "jpg") {
    context.fillStyle = "#ffffff";
    context.fillRect(0, 0, width, height);
  }
  draw(context, source, width / region.width, height / region.height,
    -region.x * width / region.width, -region.y * height / region.height);
  const path = await new Promise((resolve, reject) => wx.canvasToTempFilePath({
    canvas, x: 0, y: 0, width, height, destWidth: width, destHeight: height,
    fileType, quality: 0.94,
    success: ({ tempFilePath }) => resolve(tempFilePath),
    fail: reject
  }));
  if (!path) throw new Error(EXPORT_ERROR);
  try {
    const size = await fileSize(path);
    if (isCurrent() && size > 0 && size <= FILE_LIMIT) return path;
  } catch {
    discardCrops([path]);
    throw new Error(EXPORT_ERROR);
  }
  discardCrops([path]);
  return "";
}

async function exportCrop(canvas, source, selection, isCurrent) {
  const region = pixelRegion(selection, source.width, source.height);
  const scale = Math.min(1, OUTPUT_EDGE / Math.max(region.width, region.height),
    Math.sqrt(OUTPUT_LIMIT / (region.width * region.height)));
  const width = Math.max(1, Math.floor(region.width * scale));
  const height = Math.max(1, Math.floor(region.height * scale));
  try {
    if (source.type === "png") {
      const png = await exportFile(canvas, "png", region, width, height, source, isCurrent);
      if (png || !isCurrent()) return png;
    }
    const jpg = await exportFile(canvas, "jpg", region, width, height, source, isCurrent);
    if (!jpg && isCurrent()) throw new Error(EXPORT_ERROR);
    return jpg;
  } finally {
    canvas.width = 1;
    canvas.height = 1;
  }
}

module.exports = { loadImage, paint, exportCrop };
