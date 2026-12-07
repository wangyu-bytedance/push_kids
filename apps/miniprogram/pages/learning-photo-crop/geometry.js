const RANGE = 1000;
const FULL = Object.freeze({ l: 0, t: 0, r: RANGE, b: RANGE });

function fitImage(source, stage) {
  const scale = Math.min((stage.width - 44) / source.width, (stage.height - 44) / source.height);
  const width = source.width * scale;
  const height = source.height * scale;
  return { width, height, x: (stage.width - width) / 2, y: (stage.height - height) / 2 };
}

function moveEdge(rect, edge, value, fit) {
  const horizontal = edge === "l" || edge === "r";
  const dimension = fit && (horizontal ? fit.width : fit.height);
  const min = dimension ? Math.min(RANGE, Math.ceil(52 * RANGE / dimension)) : 1;
  const leading = edge === "l" || edge === "t";
  const opposite = horizontal ? (leading ? "r" : "l") : (leading ? "b" : "t");
  const lower = leading ? 0 : Math.min(RANGE, rect[opposite] + min);
  const upper = leading ? Math.max(0, rect[opposite] - min) : RANGE;
  return { ...rect, [edge]: Math.max(lower, Math.min(upper, Math.round(value))) };
}

function pixelRegion(rect, width, height) {
  const x = Math.floor(rect.l * width / RANGE);
  const y = Math.floor(rect.t * height / RANGE);
  return {
    x, y,
    width: Math.ceil(rect.r * width / RANGE) - x,
    height: Math.ceil(rect.b * height / RANGE) - y
  };
}

function imageOrientation(image, info) {
  const { width: w, height: h } = image;
  const transforms = {
    "up-mirrored": [-1, 0, 0, 1, w, 0],
    down: [-1, 0, 0, -1, w, h],
    "down-mirrored": [1, 0, 0, -1, 0, h],
    "left-mirrored": [0, 1, 1, 0, 0, 0],
    right: [0, 1, -1, 0, h, 0],
    "right-mirrored": [0, -1, -1, 0, h, w],
    left: [0, -1, 1, 0, 0, w]
  };
  const rotated = /^(right|left)/.test(info.orientation || "");
  const alreadyRotated = rotated && w !== h && w === info.height && h === info.width;
  const matrix = !alreadyRotated && transforms[info.orientation];
  return {
    image, type: info.type,
    width: rotated && matrix ? h : w,
    height: rotated && matrix ? w : h,
    matrix: matrix || [1, 0, 0, 1, 0, 0]
  };
}

module.exports = { RANGE, FULL, fitImage, moveEdge, pixelRegion, imageOrientation };
