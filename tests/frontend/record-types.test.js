const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");
const tick = () => new Promise((resolve) => setImmediate(resolve));

function learningEntry(entry, method) {
  const calls = [];
  const loaded = loadPage("pages/records/index.js", async (url, options) => {
    calls.push({ url, options });
    if (url === "/children") return [{ id: "child", name: "合成孩子", active: true }];
    return { items: [], pending_count: 0, has_processing: false };
  });
  loaded.page.setData({ childId: "child" });
  const caller = loadPage(entry, async () => [], { wx: {
    switchTab({ url }) { assert.equal(url, "/pages/records/index"); loaded.page.onShow(); }
  } });
  caller.app.globalData = loaded.app.globalData;
  caller.page.setData({ childId: "child" });
  return { ...loaded, calls, enter: () => caller.page[method]() };
}

for (const [entry, method] of [["pages/today/index.js", "recordLearning"], ["pages/reports/index.js", "goRecord"]]) {
  test(`${method} uses the real entry, learning load and intent consumption without mounting the diary`, async () => {
    const { page: p, app, calls, enter } = learningEntry(entry, method);
    let mounted = false;
    p.selectComponent = () => { mounted = true; };
    enter(); await tick(); await tick();
    assert.ok(calls.every(({ url }) => !url.startsWith("/footprints")));
    assert.equal(p.data.loading, false);
    assert.equal(p.data.childId, "child");
    assert.equal(app.globalData.recordIntent, undefined);
    assert.equal(mounted, false);
    assert.ok(calls.some(({ url }) => url === "/children"));
    assert.ok(calls.every(({ options }) => !options || !options.method || options.method === "GET"));
  });
}

test("leaving the records tab preserves the unsent form, cancels voice and resumes scroll", async () => {
  const moves = [];
  const { page: p } = loadPage("pages/records/index.js", async url =>
    url === "/children" ? [{ id: "child", name: "合成孩子" }] : { items: [] },
    { wx: { pageScrollTo(options) { moves.push(options.scrollTop); } } });
  let cancels = 0;
  p.voiceController = { cancel() { cancels++; } };
  const before = { childId: "child", text: "未提交内容", hasText: true, photos: ["private-local-file"],
    date: "2020-01-01", time: "12:30", submissionKey: "stable-key" };
  p.setData(before);
  p.onPageScroll({ scrollTop: 152 });
  p.onHide();
  assert.equal(p.hidden, true);
  await p.onShow();
  for (const key of Object.keys(before)) assert.deepEqual(p.data[key], before[key], key);
  assert.equal(cancels, 1);
  assert.deepEqual(moves, [152]);
  assert.equal(p.hidden, false);
});

test("late learning responses and polling stop on tab departure, refresh stays on learning", async () => {
  let resolveProfiles, refresh = 0;
  const { page: p, timers } = loadPage("pages/records/index.js",
    () => new Promise(resolve => { resolveProfiles = resolve; }),
    { wx: { stopPullDownRefresh() { refresh++; } } });
  p.setData({ childId: "original", pendingProcessing: true });
  const pending = p.load();
  p.schedulePoll();
  assert.equal(timers.size, 1);
  p.onHide();
  resolveProfiles([{ id: "late-child", name: "过期响应" }]);
  await pending;
  assert.equal(p.data.childId, "original");
  assert.equal(timers.size, 0);
  p.load = async () => {};
  await p.onPullDownRefresh();
  assert.equal(refresh, 1);
});

test("independent footprints page releases playback timers and owns its own state", () => {
  const { page: p, timers } = loadPage("pages/footprints/index.js", async () => [], { api: { removePreview() {} } });
  const { page: other } = loadPage("pages/footprints/index.js", async () => []);
  p.data.visits.push({ id: "only-a" });
  assert.equal(other.data.visits.length, 0);
  p.setData({ mode: "playback", playback: [{ id: "point", latitude: 1, longitude: 2 }] });
  p.togglePlayback(); assert.equal(timers.size, 1);
  p.onHide(); assert.equal(p.data.playing, false);
  p.togglePlayback(); p.onUnload();
  assert.equal(timers.size, 0); assert.equal(p.hidden, true);
});

test("detaching travel while import creation waits prevents late upload", async () => {
  let finish, uploaded = 0;
  const { page: p } = loadPage("pages/footprints/index.js", () => new Promise((resolve) => { finish = resolve; }), {
    wx: { chooseMedia({ success }) { success({ tempFiles: [{ tempFilePath: "synthetic-a" }] }); } },
    api: { removePreview() {}, uploadFootprint: async () => { uploaded++; } }
  });
  p.sequence = 1; p.hidden = false; p.setData({ childId: "child", child: { id: "child", active: true } });
  const pending = p.beginImport(); await tick();
  p.onUnload(); finish({ id: "batch", photos: [{ id: "a" }] }); await pending;
  assert.equal(uploaded, 0);
});

test("selecting an older archived profile keeps the visible picker aligned to that child", async () => {
  const { page: p } = loadPage("pages/footprints/index.js", async () => [], {
    wx: { showActionSheet({ success }) { success({ tapIndex: 0 }); } }, api: { removePreview() {} }
  });
  p.sequence = 1; p.hidden = false; p.load = async () => {};
  p.setData({ childId: "active", childIndex: 0, children: [{ id: "active" }],
    allChildren: [{ id: "archived", active: false }, { id: "active", active: true }] });
  await p.showArchived();
  assert.equal(p.data.childId, "archived"); assert.equal(p.data.childIndex, 0);
  assert.equal(p.data.children[p.data.childIndex].id, p.data.childId);
});

test("an upload remains protected across backgrounding until its outstanding request terminates", async () => {
  let finish;
  const { page: c } = loadPage("pages/footprints/index.js", () => new Promise((resolve) => { finish = resolve; }), { api: { removePreview() {} } });
  c.sequence = 1; c.hidden = false; c.pendingFiles = ["private-local-file"];
  const pending = c.uploadBatch();
  c.onHide();
  assert.equal(c.data.saving, true);
  // A hidden upload finishes no further files; the existing retry context survives.
  finish({ id: "synthetic-batch", photos: [{ id: "synthetic-photo" }] });
  await pending;
  assert.equal(c.data.saving, false); assert.equal(c.pendingFiles.length, 1);
  assert.equal(c.uploading, false);
});
