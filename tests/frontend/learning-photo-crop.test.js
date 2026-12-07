const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");
const { FULL, fitImage, moveEdge, pixelRegion } = require("../../apps/miniprogram/pages/learning-photo-crop/geometry");

function photoPicker(paths) {
  let preview;
  let navigation;
  return {
    wx: {
      chooseMedia({ success }) { success({ tempFiles: paths.map((tempFilePath) => ({ tempFilePath })) }); },
      navigateTo(options) {
        navigation = options;
        options.success({ eventChannel: { emit(event, value) { preview = { event, ...value }; } } });
      }
    },
    get preview() { return preview; },
    finish(paths, owned = []) { navigation.events.learningPhotosDone(paths ? { paths, owned } : null); }
  };
}

test("new learning photos wait for batch confirmation and upload the chosen version in order", async () => {
  const picker = photoPicker(["whole-a", "whole-b"]);
  const uploads = [];
  const { page } = loadPage("pages/records/index.js", async () => ({}), {
    wx: picker.wx,
    api: {
      uploadSubmission: async (path) => { uploads.push(path); return { id: "draft", media_count: 1 }; },
      appendSubmissionMedia: async (id, path) => { assert.equal(id, "draft"); uploads.push(path); }
    }
  });
  page.data.childId = "child";
  page.data.date = "2026-11-30";
  page.data.time = "09:00";
  page.load = async () => {};
  const selecting = page.addPhotos();
  await Promise.resolve();
  assert.deepEqual(Array.from(page.data.photos), []);
  assert.deepEqual(uploads, []);
  assert.equal(picker.preview.entry, "add");
  assert.deepEqual(Array.from(picker.preview.paths), ["whole-a", "whole-b"]);
  picker.finish(["cropped-a", "whole-b"], ["cropped-a"]);
  await selecting;
  await page.save();
  assert.deepEqual(uploads, ["cropped-a", "whole-b"]);
});

test("resuming awaits confirmation and uses only the selected files on the original draft", async () => {
  const picker = photoPicker(["whole-a", "whole-b"]);
  const writes = [];
  const { page } = loadPage("pages/submission/confirm.js", async (url, options) => {
    writes.push([url, options.method]);
  }, {
    wx: picker.wx,
    api: { appendSubmissionMedia: async (id, path) => writes.push([id, path]) }
  });
  page.data.id = "draft";
  page.data.submission = { id: "draft", child_id: "child", media_count: 1, awaiting_upload: true };
  page.load = async () => {};
  const selecting = page.resumePhotos();
  await Promise.resolve();
  assert.deepEqual(writes, []);
  assert.equal(picker.preview.entry, "resume");
  picker.finish(["whole-a", "cropped-b"], ["cropped-b"]);
  await selecting;
  assert.deepEqual(writes, [["draft", "whole-a"], ["draft", "cropped-b"], ["/submissions/draft/finalize", "POST"]]);
});

test("cloud supplement claims the cropped file using the existing batch ticket and draft", async () => {
  const picker = photoPicker(["whole"]);
  const transferred = [];
  const requests = [];
  const { page } = loadPage("pages/record-detail/index.js", async (url, options) => {
    requests.push([url, options]);
    if (url === "/media/upload-tickets") return { ticket_id: "ticket", cloud_path: "private/selected" };
    return {};
  }, {
    globalData: { useCloud: true },
    wx: {
      ...picker.wx,
      getFileInfo({ success }) { success({ size: 50 }); },
      getImageInfo({ success }) { success({ type: "png" }); },
      cloud: { uploadFile({ filePath, cloudPath, success }) {
        transferred.push([filePath, cloudPath]);
        success({ fileID: "cloud://synthetic/selected" });
      } }
    }
  });
  page.data.submission = { id: "draft", child_id: "child", media_count: 8, awaiting_upload: true, upload_batch_key: "batch" };
  page.load = async () => {};
  const selecting = page.resumePhotos();
  assert.deepEqual(requests, []);
  picker.finish(["cropped"], ["cropped"]);
  await selecting;
  assert.deepEqual(transferred, [["cropped", "private/selected"]]);
  assert.deepEqual(requests.map(([path]) => path),
    ["/media/upload-tickets", "/media/claims", "/submissions/draft/finalize"]);
  assert.equal(requests[0][1].idempotencyKey, "batch-media-8");
  assert.equal(requests[0][1].data.submission_id, "draft");
  assert.equal(requests[1][1].data.file_id, "cloud://synthetic/selected");
});

test("cancelling or switching a child discards the new batch without touching the existing form", async () => {
  const picker = photoPicker(["whole"]);
  const removed = [];
  const { page, app } = loadPage("pages/records/index.js", async () => assert.fail("unexpected write"), {
    wx: { ...picker.wx, getFileSystemManager: () => ({ unlink: ({ filePath }) => removed.push(filePath) }) }
  });
  page.data.childId = "child";
  page.data.photos = ["existing"];
  page.data.text = "保留文字";
  page.data.submissionKey = "existing-key";
  const cancelled = page.addPhotos();
  picker.finish(null);
  await cancelled;
  const stale = page.addPhotos();
  app.selectChild("other");
  picker.finish(["cropped"], ["cropped"]);
  await stale;
  assert.deepEqual(Array.from(page.data.photos), ["existing"]);
  assert.equal(page.data.text, "保留文字");
  assert.equal(page.data.submissionKey, "existing-key");
  assert.deepEqual(removed, ["cropped"]);
});

test("an expired crop asks for reselection and leaves text and upload untouched", async () => {
  const picker = photoPicker(["whole"]);
  const notices = [];
  const { page } = loadPage("pages/records/index.js", async () => assert.fail("unexpected draft write"), {
    wx: {
      ...picker.wx,
      getFileInfo({ fail }) { fail({ errMsg: "sensitive-file-path" }); },
      showToast({ title }) { notices.push(title); }
    },
    api: { uploadSubmission: async () => assert.fail("unexpected upload") }
  });
  page.data.childId = "child";
  page.data.text = "保留学习内容";
  const selecting = page.addPhotos();
  picker.finish(["cropped"], ["cropped"]);
  await selecting;
  await page.save();
  assert.deepEqual(notices, ["待传照片已失效，请重新选择"]);
  assert.equal(page.data.text, "保留学习内容");
  assert.equal(page.data.saving, false);
  assert.deepEqual(Array.from(page.data.photos), ["cropped"]);
});

for (const changed of [false, true]) {
  test(`supplement retry ${changed ? "refreshes a changed draft without guessing" : "reuses the same unacknowledged crop"}`, async () => {
    const picker = photoPicker(["whole-a", "whole-b"]);
    const attempts = [];
    const removed = [];
    const finalizations = [];
    let refreshes = 0;
    const draft = { id: "draft", child_id: "child", media_count: 1, awaiting_upload: true };
    const { page } = loadPage("pages/submission/confirm.js", async (url, options) => {
      if (options?.method === "POST") finalizations.push(url);
      else return { ...draft, media_count: changed ? 3 : 2 };
    }, {
      wx: { ...picker.wx, getFileSystemManager: () => ({ unlink: ({ filePath }) => removed.push(filePath) }) },
      api: { appendSubmissionMedia: async (_id, path) => {
        attempts.push(path);
        if (attempts.length === 2) throw new Error("上传失败");
      } }
    });
    page.data.submission = draft;
    page.load = async () => { refreshes += 1; };
    const picking = page.resumePhotos();
    picker.finish(["whole-a", "cropped-b"], ["cropped-b"]);
    await picking;
    assert.deepEqual(attempts, ["whole-a", "cropped-b"]);
    assert.deepEqual(finalizations, []);
    assert.deepEqual(removed, []);
    await page.resumePhotos();
    assert.deepEqual(attempts, changed ? ["whole-a", "cropped-b"] : ["whole-a", "cropped-b", "cropped-b"]);
    assert.deepEqual(finalizations, changed ? [] : ["/submissions/draft/finalize"]);
    assert.deepEqual(removed, ["cropped-b"]);
    assert.equal(refreshes, 1);
  });
}

test("free crop maps long portrait selections to pixels and clamps corners inside the image", () => {
  const fit = fitImage({ width: 1080, height: 5400 }, { width: 358, height: 512 });
  assert.equal(fit.height, 468);
  assert.ok(Math.abs(fit.width - 93.6) < 0.01);
  const first = moveEdge(FULL, "l", -80, fit);
  assert.equal(first.l, 0);
  const second = moveEdge(first, "r", 120, fit);
  assert.equal(second.r, 556);
  const narrow = fitImage({ width: 1080, height: 10000 }, { width: 358, height: 400 });
  assert.ok(narrow.width < 52);
  assert.equal(moveEdge(FULL, "l", 250, narrow).l, 0);
  const precise = moveEdge(FULL, "l", 250);
  assert.equal(precise.l, 250);
  assert.equal(moveEdge(precise, "r", 220).r, 251);
  assert.deepEqual(pixelRegion({ l: 100, t: 200, r: 901, b: 501 }, 1080, 5400),
    { x: 108, y: 1080, width: 866, height: 1626 });
});

function editorFixture() {
  const listeners = {};
  const deleted = [];
  const emitted = [];
  const exportCalls = [];
  const context = {
    fillRect() {}, setTransform() {}, drawImage() {}, clearRect() {}, strokeRect() {},
    beginPath() {}, moveTo() {}, lineTo() {}, stroke() {}, arc() {}, fill() {}
  };
  const canvas = {
    getContext: () => context,
    createImage() {
      return { width: 100, height: 200, set src(_path) { this.onload(); } };
    }
  };
  const preview = { node: canvas, width: 358, height: 500, left: 16, top: 52 };
  const { page } = loadPage("pages/learning-photo-crop/index.js", async () => assert.fail("unexpected network"), {
    wx: {
      getImageInfo({ success }) { success({ width: 100, height: 200, type: "png", orientation: "up" }); },
      getFileInfo({ success }) { success({ size: 100 }); },
      createSelectorQuery() {
        return { select() { return this; }, fields() { return this; }, exec(done) { done([preview, { node: canvas }]); } };
      },
      canvasToTempFilePath(options) { exportCalls.push(options); },
      getFileSystemManager: () => ({ unlink: ({ filePath }) => deleted.push(filePath) }),
      navigateBack() { page.onUnload(); }
    }
  });
  const setData = page.setData;
  page.setData = (data, next) => { setData(data); return next?.(); };
  const prepare = page.prepareImage;
  let preparation;
  page.prepareImage = (...args) => { preparation = prepare.apply(page, args); };
  page.getOpenerEventChannel = () => ({
    on(name, callback) { listeners[name] = callback; },
    off(name) { delete listeners[name]; },
    emit(name, payload) { emitted.push([name, payload]); }
  });
  page.onLoad();
  listeners.learningPhotosStart({ entry: "add", paths: ["whole-a", "whole-b"] });
  return { page, exportCalls, deleted, emitted, startCrop() { page.beginCrop(); return preparation; } };
}

test("touches on the native canvas drag the visible corner in local coordinates", async () => {
  const { page, startCrop } = editorFixture();
  await startCrop();
  const sliderValues = () => Object.fromEntries(Array.from(page.data.sliders, ({ id, value }) => [id, value]));
  assert.deepEqual(sliderValues(), { l: 0, t: 0, r: 1000, b: 1000 });
  const { x, y, width, height } = page.fit;
  const touch = (point) => ({ currentTarget: { dataset: {} }, touches: [point] });
  page.startDrag(touch({ x: x + width / 2, y: y + height / 2 }));
  assert.equal(page.drag, null);
  page.startDrag(touch({ x: x + width, y: y + height }));
  assert.equal(page.drag.corner, "rb");
  page.moveDrag(touch({ x: x + width * .75, y: y + height * .6 }));
  assert.equal(page.rect.r, 750);
  assert.equal(page.rect.b, 600);
  assert.deepEqual(sliderValues(), { l: 0, t: 0, r: 750, b: 600 });
  page.endDrag();
  assert.equal(page.drag, null);
  page.resetSelection();
  assert.deepEqual(sliderValues(), { l: 0, t: 0, r: 1000, b: 1000 });
});

test("export failure preserves the current selection and only successful paths leave the editor", async () => {
  const { page, exportCalls, deleted, emitted, startCrop } = editorFixture();
  await startCrop();
  page.changeEdge({ currentTarget: { dataset: { edge: "t" } }, detail: { value: 230 } });
  const first = page.useCrop();
  await page.useCrop();
  assert.equal(exportCalls.length, 1);
  assert.equal(exportCalls[0].height, 154);
  exportCalls[0].fail({});
  await first;
  assert.equal(page.data.state, "error");
  assert.deepEqual(emitted, []);
  const retry = page.useCrop();
  assert.equal(exportCalls[1].height, 154);
  exportCalls[1].success({ tempFilePath: "cropped-a" });
  await retry;
  assert.equal(page.data.images[0].cropped, true);
  await startCrop();
  page.resetSelection();
  page.cancelCrop();
  assert.deepEqual(deleted, []);
  assert.equal(page.data.images[0].path, "cropped-a");
  page.confirmBatch();
  assert.deepEqual(Array.from(emitted[0][1].paths), ["cropped-a", "whole-b"]);
  assert.deepEqual(Array.from(emitted[0][1].owned), ["cropped-a"]);
});

test("leaving during export cleans the late file and cancels the whole batch", async () => {
  const { page, exportCalls, deleted, emitted, startCrop } = editorFixture();
  await startCrop();
  page.changeEdge({ currentTarget: { dataset: { edge: "l" } }, detail: { value: 300 } });
  const pending = page.useCrop();
  page.onUnload();
  exportCalls[0].success({ tempFilePath: "late-crop" });
  await pending;
  assert.deepEqual(deleted, ["late-crop"]);
  assert.deepEqual(emitted, [["learningPhotosDone", null]]);
});
