const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { loadPage } = require("./harness");

const active = { id: "child", name: "小满", active: true };
const archive = { id: "old", name: "小禾", active: false };
const family = { familyId: "family", currentMember: { id: "parent", role: "manager" } };
const read = (file) => fs.readFileSync("apps/miniprogram/" + file, "utf8");
const tick = () => new Promise((resolve) => setImmediate(resolve));

function settings(profiles, scope = family) {
  const reads = [], nav = [];
  const loaded = loadPage("pages/settings/index.js", async (url, options) => {
    reads.push([url, options?.method || "GET"]);
    if (url === "/children?include_archived=true") return profiles;
    if (url.endsWith("/subjects") || url.endsWith("/daily-tasks")) return [];
    return { items: [] };
  }, { globalData: scope, wx: { navigateTo(req) { nav.push(req); } } });
  return { ...loaded, reads, nav };
}

test("6B replaces the calendar tab and retains the independent footprints host", () => {
  const config = JSON.parse(read("app.json"));
  assert.deepEqual(config.tabBar.list.map(x => x.pagePath), ["today", "mistakes", "records", "reports", "settings"].map(x => "pages/" + x + "/index"));
  assert.ok(config.pages.includes("pages/footprints/index"));
  const components = JSON.parse(read("pages/records/index.json")).usingComponents;
  assert.equal(Object.values(components).some(v => v.includes("/footprints/")), false);
  const markup = read("pages/records/index.wxml");
  assert.doesNotMatch(markup, /travel-diary|selectRecordType|openRecordTypes|travelOverlayOpen/);
  const setting = read("pages/settings/index.wxml");
  assert.equal((setting.match(/bindtap="openTravelDiary"/g) || []).length, 1);
});

for (const [label, profiles, role] of [
  ["active", [active, archive], "manager"], ["archived only", [archive], "manager"],
  ["viewer", [active], "viewer"], ["empty", [], "viewer"]
]) {
  test("settings opens the diary once without prefetch or writes for " + label, async () => {
    const { page, nav, reads } = settings(profiles, { ...family, currentMember: { id: "member", role } });
    await page.onShow();
    const before = reads.length;
    page.openTravelDiary(); page.openTravelDiary();
    assert.equal(nav.length, 1);
    assert.equal(nav[0].url, "/pages/footprints/index" + (profiles.includes(active) ? "?child_id=child" : ""));
    assert.equal(reads.length, before);
    assert.ok(reads.every(([url, method]) => !url.startsWith("/footprints") && method === "GET"));
    nav[0].fail();
    assert.ok(page.data.diaryError);
    page.openTravelDiary();
    assert.equal(nav.length, 2);
    page.onHide(); await page.onShow();
    page.openTravelDiary();
    assert.equal(nav.length, 3);
  });
}

test("an explicit travel intent is consumed once, narrowed to a permitted archived child and goes back to settings", async () => {
  const { page: target, app: targetApp, nav } = settings([active, archive]);
  const switches = [], calls = [];
  const { page, app } = loadPage("pages/records/index.js", async url => {
    calls.push(url); return url === "/children" ? [active] : { items: [] };
  }, { globalData: { ...family, recordIntent: { type: "travel", childId: "old", text: "不应转发" } },
    wx: { switchTab({ url }) { switches.push(url); } } });
  targetApp.globalData = app.globalData;
  await page.onShow();
  assert.deepEqual(switches, ["/pages/settings/index"]);
  assert.equal(app.globalData.recordIntent, undefined);
  assert.doesNotMatch(JSON.stringify(app.globalData), /不应转发/);
  assert.deepEqual(calls, []);
  await target.onShow();
  assert.equal(nav[0].url, "/pages/footprints/index?child_id=old");
  target.onHide(); await target.onShow();
  assert.equal(nav.length, 1);
  page.onShow(); await tick();
  assert.equal(switches.length, 1);
  assert.ok(calls.includes("/children"));
});

test("legacy targets fail closed for unknown children, changed families, members and missing IDs", async () => {
  for (const scenario of ["unknown", "missing", "family", "member", "mismatched"]) {
    const intent = { type: "travel", childId: scenario === "unknown" ? "other" : scenario === "missing" ? "" : "child" };
    if (scenario === "mismatched") intent.familyId = "another";
    const { page, app } = loadPage("pages/records/index.js", async () => [], {
      globalData: { ...family, recordIntent: intent }
    });
    await page.onShow();
    const s = settings([active]);
    s.app.globalData = app.globalData;
    if (scenario === "family") app.globalData.familyId = "another";
    if (scenario === "member") app.globalData.currentMember = { id: "other", role: "manager" };
    await s.page.onShow();
    assert.equal(s.nav.length, 0, scenario);
    assert.ok(s.page.data.diaryError, scenario);
  }
});

test("a stale requested child never falls through to a different child's photos", async () => {
  const reads = [];
  const { page } = loadPage("pages/footprints/index.js", async url => {
    reads.push(url);
    if (url.startsWith("/children?")) return [active];
    return { items: [] };
  }, { globalData: family, api: { removePreview() {} } });
  page.onLoad({ child_id: "unavailable" }); await page.onShow();
  assert.equal(page.data.childId, "");
  assert.ok(page.data.error);
  assert.equal(reads.some(url => /^\/footprints\/(summary|visits)/.test(url)), false);
});

test("archived-only access preserves draft visibility for editors, with no new import or viewer write", async () => {
  for (const role of ["manager", "viewer"]) {
    const calls = [];
    const { page } = loadPage("pages/footprints/index.js", async (url, options) => {
      calls.push([url, options?.method || "GET"]);
      if (url.startsWith("/children?")) return [archive];
      if (url.includes("summary")) return { drafts: 2 };
      return { items: [] };
    }, { globalData: { ...family, currentMember: { role } }, api: { removePreview() {} } });
    page.onLoad({}); await page.onShow();
    assert.equal(page.data.childId, "old");
    assert.equal(page.data.archivedVisible, true);
    assert.equal(page.data.canWrite, role === "manager");
    assert.equal(page.data.summary.drafts, 2);
    await page.beginImport();
    assert.ok(calls.every(([, method]) => method === "GET"));
    assert.ok(calls.some(([url]) => url.startsWith("/footprints/visits?child_id=old")));
  }
});

test("a legacy travel preference is removed in isolation while the learning entry remains usable", () => {
  const values = { recordType: "travel", other: "unchanged" };
  const { page } = loadPage("pages/records/index.js", async () => [], { wx: {
    getStorageSync: key => values[key], removeStorageSync(key) { delete values[key]; }
  } });
  page.onLoad();
  assert.deepEqual(values, { other: "unchanged" });
  assert.equal(page.data.saving, false);
  page.onUnload();
});

test("a root diary link waits for family binding, then gets exactly one settings return frame", async () => {
  let finish;
  const tabs = [];
  const { page, app } = loadPage("pages/footprints/index.js", async () => {
    throw Error("root link must be redirected before reading photos");
  }, { globalData: { bootstrapState: "loading" }, getCurrentPages: () => [page],
    wx: { switchTab({ url }) { tabs.push(url); } } });
  app.bootstrapReady = new Promise(resolve => { finish = resolve; });
  page.onLoad({ child_id: archive.id, family_id: "family" });
  const landing = page.onShow();
  assert.deepEqual(tabs, []);
  Object.assign(app.globalData, family, { bootstrapState: "bound" });
  finish(); await landing;
  assert.deepEqual(tabs, ["/pages/settings/index"]);
  const s = settings([archive]);
  s.app.globalData = app.globalData;
  await s.page.onShow();
  assert.equal(s.nav[0].url, "/pages/footprints/index?child_id=old");
  assert.equal(app.globalData.diaryEntry, undefined);
  const inner = loadPage("pages/footprints/index.js", async url =>
    url.startsWith("/children?") ? [archive] : { items: [] },
  { getCurrentPages: () => [s.page, inner.page], globalData: app.globalData,
    wx: { switchTab({ url }) { tabs.push(url); } }, api: { removePreview() {} } });
  inner.page.onLoad({ child_id: archive.id });
  await inner.page.onShow();
  assert.equal(inner.page.data.childId, archive.id);
  assert.equal(tabs.length, 1);
});

test("a failed legacy tab handoff or a departure during the family read never replays a diary intent", async () => {
  const source = loadPage("pages/records/index.js", async () => [], { globalData: family,
    wx: { switchTab({ fail }) { fail(); } } });
  source.page.onLoad({ type: "travel", child_id: "child" });
  await source.page.onShow();
  assert.equal(source.app.globalData.diaryEntry, undefined);
  source.page.onUnload();
  let finish;
  const targets = [];
  const settingsHost = loadPage("pages/settings/index.js", () => new Promise(resolve => { finish = resolve; }),
    { wx: { navigateTo({ url }) { targets.push(url); } } });
  const { page, app } = loadPage("pages/records/index.js", async () => [], {
    globalData: { ...family, recordIntent: { type: "travel", childId: "child" } }
  });
  await page.onShow();
  settingsHost.app.globalData = app.globalData;
  const opening = settingsHost.page.onShow();
  settingsHost.page.onHide();
  finish([active]); await opening;
  assert.deepEqual(targets, []);
  assert.equal(app.globalData.diaryEntry, undefined);
});

test("diary system back keeps dirty edits and pending uploads until explicit discard", async () => {
  const prompts = [];
  const { page } = loadPage("pages/footprints/index.js", async () => [], { wx: {
    showModal(options) { prompts.push(options); }, nextTick(callback) { callback(); }
  } });
  let reloads = 0;
  page.load = async () => { reloads++; };
  for (const sheet of ["edit", "upload-error"]) {
    page.pendingFiles = sheet === "edit" ? null : ["local-only"];
    page.setData({ sheet, editing: { id: "draft" }, form: { city: "未提交" }, hasPendingUpload: !!page.pendingFiles });
    const cancel = page.onSheetBack();
    page.onSheetBack();
    assert.equal(prompts.length, 1);
    prompts.shift().success({ confirm: false }); await cancel;
    assert.equal(page.data.sheet, sheet);
    assert.equal(page.data.form.city, "未提交");
    if (sheet === "upload-error") assert.equal(page.pendingFiles.length, 1);
    const close = page.onSheetBack();
    prompts.shift().success({ confirm: true }); await close;
    assert.equal(page.data.sheet, "");
    assert.equal(page.pendingFiles, null);
  }
  assert.equal(reloads, 2);
});

test("system back closes a clean layer first, blocks a busy operation and ignores a stale confirmation", async () => {
  let confirm;
  const { page } = loadPage("pages/footprints/index.js", async () => [], { wx: {
    showModal(options) { confirm = options.success; }, nextTick(callback) { callback(); }
  }, api: { removePreview() {} } });
  let reloads = 0;
  page.load = async () => { reloads++; };
  for (const sheet of ["review", "photo"]) {
    page.setData({ sheet });
    await page.onSheetBack();
    assert.equal(page.data.sheet, "");
  }
  page.setData({ sheet: "uploading", saving: true });
  await page.onSheetBack();
  assert.equal(page.data.sheet, "uploading");
  page.setData({ saving: false, sheet: "edit", childId: "old" });
  const pending = page.onSheetBack();
  page.setData({ childId: "another", sheet: "photo" });
  confirm({ confirm: true }); await pending;
  assert.equal(page.data.sheet, "photo");
  assert.equal(reloads, 2);
});
