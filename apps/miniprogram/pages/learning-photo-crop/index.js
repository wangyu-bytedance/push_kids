const { withThemePage } = require("../../presentation/theme/adapters");
const { PHOTO_LIMIT, discardCrops } = require("./selection");
const { FULL, RANGE, fitImage, moveEdge } = require("./geometry");
const { loadImage, paint, exportCrop } = require("./canvas");

const UNAVAILABLE = "当前设备暂时无法裁剪，可以继续使用整图。";
const FAILED = "未能生成裁剪图，可重试或取消裁剪。";
const EDGES = [
  { id: "l", name: "左边界" }, { id: "t", name: "上边界" },
  { id: "r", name: "右边界" }, { id: "b", name: "下边界" }
];

function stageNodes() {
  return new Promise((resolve, reject) => {
    wx.createSelectorQuery()
      .select("#crop-preview").fields({ node: true, size: true, rect: true })
      .select("#crop-output").fields({ node: true })
      .exec(([preview, output] = []) => {
        if (!preview?.node || preview.width <= 44 || preview.height <= 44 || !output?.node) {
          reject(new Error(UNAVAILABLE));
        } else {
          resolve({ preview, output: output.node });
        }
      });
  });
}

function selectionView(rect) {
  const l = rect.l / 10;
  const t = rect.t / 10;
  const r = rect.r / 10;
  const b = rect.b / 10;
  return {
    sliders: EDGES.map((edge) => ({ ...edge, value: rect[edge.id] })),
    frame: `left:${l}%;top:${t}%;width:${r - l}%;height:${b - t}%`
  };
}

Page(withThemePage({
  data: {
    entry: "add", state: "review", images: [], selected: 0, notice: "", adjusting: false, closing: false,
    frame: "", sliders: [], fitStyle: "", range: RANGE,
    corners: ["lt", "rt", "lb", "rb"]
  },
  onLoad() {
    this.photos = [];
    this.generation = 0;
    this.updateDensity();
    this.channel = this.getOpenerEventChannel?.();
    this.receive = ({ paths, entry }) => {
      if (this.disposed || this.photos.length) return;
      this.photos = paths.slice(0, PHOTO_LIMIT).map((input) => ({ input }));
      this.setData({ entry });
      this.showReview(0);
    };
    this.channel?.on("learningPhotosStart", this.receive);
  },
  onResize() {
    this.drag = null;
    this.updateDensity();
    if (this.source) this.measure();
  },
  updateDensity() {
    const window = wx.getWindowInfo?.() || wx.getSystemInfoSync?.() || {};
    this.dpr = Math.max(1, Math.min(2, window.pixelRatio || 1));
  },
  showReview(selected, notice = "") {
    this.resetEditor();
    wx.setNavigationBarTitle({ title: this.data.entry === "resume" ? "补传照片" : "添加照片" });
    this.setData({
      state: notice ? "unavailable" : "review", adjusting: false, selected, notice,
      images: this.photos.map((photo, index) => ({
        key: index, path: photo.output || photo.input, cropped: !!photo.output,
        label: `第 ${index + 1} 张${photo.output ? "，已裁剪" : ""}`
      }))
    });
  },
  choosePhoto(event) {
    const index = Number(event.currentTarget.dataset.index);
    if (!this.data.closing && this.photos[index] && index !== this.data.selected) this.showReview(index);
  },
  previewError(event) {
    if (this.data.state === "review" && Number(event.currentTarget.dataset.index) === this.data.selected) {
      this.showReview(this.data.selected, "照片暂时无法预览，可以返回重新选择。");
    }
  },
  beginCrop() {
    const { selected, state, closing } = this.data;
    const photo = this.photos[selected];
    if (!photo || state !== "review" || closing) return;
    if (!wx.createSelectorQuery || !wx.canvasToTempFilePath || !wx.getFileInfo || !wx.getImageInfo) {
      return this.showReview(selected, UNAVAILABLE);
    }
    const ticket = ++this.generation;
    this.rect = { ...(photo.selection || FULL) };
    wx.setNavigationBarTitle({ title: "裁剪照片" });
    this.setData({ state: "loading", notice: "", fitStyle: "", ...selectionView(this.rect) },
      () => this.prepareImage(photo, ticket));
  },
  async prepareImage(photo, ticket) {
    try {
      if (ticket !== this.generation) return;
      const { preview, output } = await stageNodes();
      if (ticket !== this.generation) return;
      if (typeof output.createImage !== "function") return this.showReview(this.data.selected, UNAVAILABLE);
      const source = await loadImage(output, photo.input);
      if (ticket !== this.generation) return;
      this.source = source;
      this.output = output;
      this.paintStage(preview);
      this.setData({ state: "edit" }, () => this.measure());
    } catch (error) {
      if (ticket === this.generation) {
        const message = error.message === "照片尺寸过大，无法在本机裁剪。"
          ? "照片尺寸过大，可以继续使用整图。" : UNAVAILABLE;
        this.showReview(this.data.selected, message);
      }
    }
  },
  resetEditor() {
    this.generation += 1;
    this.source = null;
    this.output = null;
    this.preview = null;
    this.fit = null;
    this.drag = null;
  },
  paintStage(preview) {
    this.preview = preview;
    this.fit = fitImage(this.source, preview);
    const { x, y, width, height } = this.fit;
    this.drawSelection();
    this.setData({ fitStyle: `left:${x}px;top:${y}px;width:${width}px;height:${height}px` });
  },
  drawSelection() {
    if (!this.preview || !this.source) return;
    paint(this.preview.node, this.preview, this.source, this.fit, this.dpr, this.rect,
      this.data.theme.id, this.data.state !== "exporting");
  },
  async measure() {
    const ticket = this.generation;
    try {
      const { preview } = await stageNodes();
      if (ticket === this.generation && this.source) this.paintStage(preview);
    } catch {
      if (ticket === this.generation && this.data.state !== "exporting") {
        this.showReview(this.data.selected, UNAVAILABLE);
      }
    }
  },
  toggleAdjust() {
    if (!this.canEdit()) return;
    this.setData({ adjusting: !this.data.adjusting }, () => this.measure());
  },
  canEdit() {
    return this.fit && (this.data.state === "edit" || this.data.state === "error");
  },
  setSelection(rect) {
    this.rect = rect;
    this.drawSelection();
    this.setData(selectionView(rect));
  },
  resetSelection() {
    if (this.canEdit()) this.setSelection({ ...FULL });
  },
  changeEdge(event) {
    if (!this.canEdit()) return;
    this.setSelection(moveEdge(this.rect, event.currentTarget.dataset.edge, event.detail.value));
  },
  startDrag(event) {
    const touch = event.touches[0];
    if (!this.canEdit() || !touch) return;
    const point = this.touchPoint(touch);
    const corner = event.currentTarget.dataset.corner || this.cornerAt(point);
    if (corner) this.drag = { ...point, original: { ...this.rect }, corner };
  },
  touchPoint(touch) {
    return { x: touch.clientX ?? touch.x + this.preview.left, y: touch.clientY ?? touch.y + this.preview.top };
  },
  cornerAt(point) {
    const { x, y, width, height } = this.fit;
    let distance = Infinity;
    let closest;
    for (const corner of this.data.corners) {
      const dx = point.x - this.preview.left - x - width * this.rect[corner[0]] / RANGE;
      const dy = point.y - this.preview.top - y - height * this.rect[corner[1]] / RANGE;
      if (Math.abs(dx) > 22 || Math.abs(dy) > 22 || dx * dx + dy * dy >= distance) continue;
      distance = dx * dx + dy * dy;
      closest = corner;
    }
    return closest;
  },
  moveDrag(event) {
    const touch = event.touches[0];
    if (!this.canEdit() || !touch || !this.drag) return;
    const point = this.touchPoint(touch);
    const { x, y, original, corner } = this.drag;
    const [horizontal, vertical] = corner;
    const updated = moveEdge(original, horizontal,
      original[horizontal] + (point.x - x) * RANGE / this.fit.width, this.fit);
    this.setSelection(moveEdge(updated, vertical,
      original[vertical] + (point.y - y) * RANGE / this.fit.height, this.fit));
  },
  endDrag() { this.drag = null; },
  cancelCrop() { this.showReview(this.data.selected); },
  async useCrop() {
    if (!this.canEdit()) return;
    const selected = this.data.selected;
    const photo = this.photos[selected];
    const selection = { ...this.rect };
    if (EDGES.every(({ id }) => selection[id] === FULL[id])) {
      discardCrops([photo.output].filter(Boolean));
      this.photos[selected] = { input: photo.input };
      return this.showReview(selected);
    }
    const ticket = this.generation;
    const active = () => ticket === this.generation && !this.disposed;
    this.setData({ state: "exporting", notice: "" }, () => this.measure());
    try {
      const output = await exportCrop(this.output, this.source, selection, active);
      if (!active()) return discardCrops([output].filter(Boolean));
      discardCrops([photo.output].filter(Boolean));
      this.photos[selected] = { input: photo.input, output, selection };
      this.showReview(selected);
    } catch {
      if (active()) this.setData({ state: "error", notice: FAILED }, () => this.measure());
    }
  },
  confirmBatch() {
    if (this.data.closing || !this.photos.length || !["review", "unavailable"].includes(this.data.state)) return;
    this.transfer = {
      paths: this.photos.map((photo) => photo.output || photo.input),
      owned: this.photos.map((photo) => photo.output).filter(Boolean)
    };
    this.setData({ closing: true });
    wx.navigateBack({
      fail: () => { this.transfer = null; this.setData({ closing: false, notice: "暂时无法返回，请重试。" }); }
    });
  },
  onUnload() {
    this.disposed = true;
    this.resetEditor();
    if (!this.transfer || !this.channel) discardCrops(this.photos.map((photo) => photo.output).filter(Boolean));
    this.photos = [];
    this.channel?.off("learningPhotosStart", this.receive);
    this.channel?.emit("learningPhotosDone", this.transfer || null);
    this.transfer = null;
  }
}));
