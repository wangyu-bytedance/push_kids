const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");
const fs = require("node:fs");
const path = require("node:path");

test("schedule header exposes Add before a separate trailing fold control", () => {
  const source = fs.readFileSync(path.join(__dirname,
    "../../apps/miniprogram/components/schedule-panel/index.wxml"), "utf8");
  const heading = source.slice(source.indexOf('class="schedule-heading'), source.indexOf('class="sec-rule"'));
  assert.ok(heading.indexOf('class="add-schedule') < heading.indexOf('class="schedule-fold-toggle'),
    "Add must precede the trailing fold action in reading and interaction order");
  assert.match(heading, /class="schedule-fold-toggle"[^>]*bindtap="toggleExpanded"/);
  assert.match(heading, /class="add-schedule[^>]*catchtap="openCreate"/);
  assert.match(heading, /class="schedule-toggle"[^>]*bindtap="toggleExpanded"/);
});

const tap = (dataset) => ({ currentTarget: { dataset } });
const settle = async () => { for (let i = 0; i < 25; i += 1) await Promise.resolve(); };
function panel(request = async () => ({ items: [] }), options = {}) {
  const fixture = loadPage("components/schedule-panel/index.js", request, options);
  const page = fixture.page;
  Object.assign(page, page.methods);
  page.events = [];
  page.triggerEvent = (name, detail) => page.events.push({ name, detail });
  page.lifetimes.attached.call(page);
  return { ...fixture, page };
}
const context = (extra = {}) => ({ childId: "child", canWrite: true, active: true, revision: 1, today: "2026-12-12", ...extra });

test("schedule defaults use actual arrangements including elapsed events, and empty days collapse", async () => {
  const empty = panel();
  await empty.page.updateContext(context()); await settle();
  assert.equal(empty.page.data.expanded, false);
  const filled = panel(async () => ({ items: [{ id: "morning", source: "calendar_event", name: "晨读",
    start_time: "07:00", end_time: "07:30" }] }));
  await filled.page.updateContext(context()); await settle();
  assert.equal(filled.page.data.expanded, true);
});

test("manual schedule folding survives metadata and data reloads without extra fold requests", async () => {
  let reads = 0;
  const { page } = panel(async () => { reads += 1; return { items: [{ id: "a", source: "calendar_event",
    name: "阅读", start_time: "18:00", end_time: "19:00" }] }; });
  await page.updateContext(context()); await settle();
  const before = reads;
  page.toggleExpanded();
  assert.equal(page.data.expanded, false);
  assert.equal(reads, before);
  await page.updateContext(context({ completed: [] }));
  assert.equal(page.data.expanded, false);
  await page.load(); await settle();
  assert.equal(page.data.expanded, false);
});

test("an explicit empty day or create intent expands while an open editor rejects collapse", async () => {
  const { page } = panel();
  await page.updateContext(context()); await settle();
  await page.chooseDay(tap({ day: "2026-12-13" }));
  assert.equal(page.data.expanded, true);
  page.openCreate();
  page.data.eventName = "保留输入";
  page.toggleExpanded();
  assert.equal(page.data.expanded, true);
  assert.equal(page.data.eventName, "保留输入");
  page.closeEditor();
  await page.updateContext(null);
  await page.updateContext(context({ intent: { day: "2026-12-12", create: true }, revision: 2 }));
  assert.equal(page.data.expanded, true);
  assert.equal(page.data.showEditor, true);
});

test("unknown and failed schedule counts are never presented as a confirmed empty day", async () => {
  const { page } = panel(async () => { throw new Error("离线"); });
  await page.updateContext(context()); await settle();
  assert.equal(page.data.countKnown, false);
  assert.match(page.data.error, /离线/);
  assert.doesNotMatch(page.data.summary || "", /0\s*项/);
});

test("refresh, reentry and a new scope reset the manual fold without changing business data", async () => {
  const { page } = panel(async () => ({ items: [{ id: "a", source: "calendar_event", name: "阅读", start_time: "18:00", end_time: "19:00" }] }));
  await page.updateContext(context()); await settle();
  page.toggleExpanded(); assert.equal(page.data.expanded, false);
  await page.updateContext(context({ revision: 2 })); await settle();
  assert.equal(page.data.expanded, true);
  page.toggleExpanded(); await page.updateContext(null);
  await page.updateContext(context({ revision: 2 })); await settle();
  assert.equal(page.data.expanded, true);
  page.toggleExpanded();
  await page.updateContext(context({ childId: "other", revision: 3 })); await settle();
  assert.equal(page.data.expanded, true);
  assert.equal(page.data.items.length, 1);
});

test("cached schedule refresh failure keeps its known count and manual folding", async () => {
  let fail = false;
  const { page } = panel(async () => {
    if (fail) throw Error("刷新离线");
    return { items: [{ id: "a", source: "calendar_event", name: "阅读", start_time: "18:00", end_time: "19:00" }] };
  });
  await page.updateContext(context()); await settle();
  page.toggleExpanded(); fail = true; await page.load(); await settle();
  assert.equal(page.data.expanded, false); assert.equal(page.data.countKnown, true);
  assert.equal(page.data.itemCount, 1); assert.match(page.data.summary, /1 项.*更新失败/);
});

test("adding from a folded schedule preserves the fold and cancelled edits make no request", async () => {
  let calls = 0;
  const { page } = panel(async () => { calls++; return { items: [] }; });
  await page.updateContext(context()); await settle();
  const before = calls;
  page.openCreate(); assert.equal(page.data.showEditor, true); assert.equal(page.data.expanded, false);
  page.toggleExpanded(); assert.equal(page.data.expanded, false);
  page.closeEditor(); assert.equal(page.data.expanded, false); assert.equal(calls, before);
});

test("schedule context metadata preserves selected day and draft without more requests", async () => {
  const calls = [];
  const { page } = panel(async (path) => { calls.push(path); return { items: [] }; });
  await page.updateContext(context()); await settle();
  await page.chooseDay(tap({ day: "2026-12-11" })); await settle();
  page.openCreate(); page.setField({ currentTarget: { dataset: { field: "eventName" } }, detail: { value: "保留草稿" } });
  const before = calls.length;
  await page.updateContext(context({ completed: [{ id: "activity", source: "activity_schedule", day: "2026-12-12", completed: true }] }));
  assert.equal(calls.length, before);
  assert.equal(page.data.selectedDay, "2026-12-11");
  assert.equal(page.data.eventName, "保留草稿");
  await page.updateContext(null);
  await page.updateContext(context({ revision: 2 })); await settle();
  assert.equal(page.data.showEditor, true);
  assert.equal(page.data.eventName, "保留草稿");
  await page.updateContext(context({ childId: "other", revision: 3 }));
  assert.equal(page.data.showEditor, false);
  assert.equal(page.data.eventName, "");
});

test("schedule practice links retain selected historical day and block future and readonly", async () => {
  let destination;
  const { page } = panel(undefined, { wx: { navigateTo(value) { destination = value.url; } } });
  await page.updateContext(context());
  page.data.items = [{ id: "a", source: "activity_schedule", subject_id: "subject" }];
  page.data.selectedDay = "2026-12-11";
  page.openActivity(tap({ id: "a" }));
  assert.equal(destination, "/pages/activity/edit?subjectId=subject&childId=child&day=2026-12-11");
  destination = ""; page.data.selectedDay = "2026-12-13";
  page.openActivity(tap({ id: "a" })); assert.equal(destination, "");
  page.data.selectedDay = "2026-12-12"; page.data.canWrite = false;
  page.openActivity(tap({ id: "a" })); assert.equal(destination, "");
});

test("server day corrects an untouched fallback date within the week without another read", async () => {
  let calls = 0;
  const { page } = panel(async () => { calls += 1; return { items: [] }; });
  await page.updateContext(context({ today: "" })); await settle();
  const selected = page.data.selectedDay, before = calls;
  const serverDay = page.data.week.find(day => day.key !== selected).key;
  await page.updateContext(context({ today: serverDay, suggestions: [] }));
  assert.equal(calls, before);
  assert.equal(page.data.selectedDay, serverDay);
  assert.equal(page.data.todayKey, serverDay);
  assert.match(page.data.dayTitle, /今天/);
});

test("late server day never overrides an explicit link and the same link works on a later visit", async () => {
  const { page } = panel();
  const intent = { day: "2026-12-13", create: true };
  await page.updateContext(context({ today: "", intent }));
  page.closeEditor();
  await page.updateContext(context({ intent }));
  assert.equal(page.data.showEditor, false);
  assert.equal(page.data.selectedDay, intent.day);
  await page.updateContext(null);
  await page.updateContext(context({ revision: 2, intent }));
  assert.equal(page.data.showEditor, true);
});

test("rapid day changes discard old responses, bound week cache and global reads to three", async () => {
  const pending = []; let running = 0; let peak = 0;
  const { page } = panel((path) => new Promise((resolve) => {
    running += 1; peak = Math.max(peak, running);
    pending.push(() => { running -= 1; resolve({ items: [{ id: path, source: "calendar", name: path, start_time: "18:00", end_time: "19:00" }] }); });
  }));
  const other = { ...page, data: JSON.parse(JSON.stringify(page.data)), events: [] };
  other.setData = (updates) => Object.assign(other.data, updates);
  other.triggerEvent = () => {};
  other.lifetimes.attached.call(other);
  const first = page.updateContext(context());
  const otherLoad = other.updateContext(context({ childId: "second" }));
  const second = page.chooseDate({ detail: { value: "2026-12-21" } });
  const third = page.chooseDate({ detail: { value: "2027-01-04" } });
  for (let i = 0; i < 30; i += 1) { pending.splice(0).forEach((resolve) => resolve()); await settle(); }
  await Promise.all([first, otherLoad, second, third]);
  assert.ok(peak <= 3);
  assert.equal(page.data.selectedDay, "2027-01-04");
  assert.match(page.data.items[0].id, /day=2027-01-04$/);
  assert.ok(Object.keys(page.cache).length <= 7);
});

test("midnight retains editor input and revalidates its date before write", async () => {
  let writes = 0;
  const { page } = panel(async (path, options) => { if (options) writes += 1; return { items: [] }; });
  await page.updateContext(context()); page.openCreate(); page.data.eventName = "阅读";
  await page.updateContext(context({ revision: 2, today: "2026-12-13" }));
  assert.equal(page.data.showEditor, true); assert.equal(page.data.eventDate, "2026-12-12");
  assert.match(page.data.editorNotice, /日期/);
  page.data.eventDate = "2026-02-30";
  await page.saveEvent(); assert.equal(writes, 0);
});

test("stale delete confirmation cannot delete another child draft", async () => {
  let modal; const writes = [];
  const { page } = panel(async (path, options) => { if (options) writes.push(path); return { items: [] }; },
    { wx: { showModal(value) { modal = value; } } });
  await page.updateContext(context());
  page.data.items = [{ id: "a", source: "calendar", name: "阅读", event_date: "2026-12-12", start_time: "18:00", end_time: "19:00" }];
  page.openEvent(tap({ id: "a" })); const deletion = page.deleteEvent();
  await page.updateContext(context({ childId: "other", revision: 2 }));
  modal.success({ confirm: true }); await deletion;
  assert.equal(writes.length, 0);
});

test("same IDs from different sources keep separate occurrences and completed state", async () => {
  const activity = { id: "same", source: "activity_schedule", subject_id: "music", name: "同名安排", day: "2026-12-12", start_time: "18:00", end_time: "19:00" };
  const calendar = { ...activity, source: "calendar_event", subject_id: null, start_time: "17:00" };
  const { page } = panel(async () => ({ items: [activity, calendar, activity] }));
  await page.updateContext(context({ completed: [{ id: "same", source: "activity_schedule", day: "2026-12-12", completed: true }],
    suggestions: [{ subject_id: "music", subject_name: "音乐", message: "本周可以练习" }, { subject_id: "art", subject_name: "美术", message: "本周还没有记录" }] }));
  assert.equal(page.data.items.length, 2);
  assert.equal(page.data.items[0].source, "calendar_event");
  assert.notEqual(page.data.items[0].occurrence_key, page.data.items[1].occurrence_key);
  assert.equal(page.data.items[0].completed, false);
  assert.equal(page.data.items[1].action_text, "查看或补充记录");
  assert.equal(page.data.suggestions.length, 1);
  await page.chooseDay(tap({ day: "2026-12-11" }));
  assert.equal(page.data.suggestions.length, 0);
});

test("changing the selected day cancels a pending deep link editor", async () => {
  let resolveFirst;
  const { page } = panel((path) => path.endsWith("day=2026-12-12")
    ? new Promise((resolve) => { resolveFirst = resolve; }) : Promise.resolve({ items: [] }));
  const initial = page.updateContext(context({ intent: { day: "2026-12-12", create: true } }));
  await settle();
  await page.chooseDay(tap({ day: "2026-12-13" }));
  resolveFirst({ items: [] }); await initial; await settle();
  assert.equal(page.data.selectedDay, "2026-12-13");
  assert.equal(page.data.showEditor, false);
});

test("save success cannot be submitted again when its refresh fails", async () => {
  let committed = false, writes = 0;
  const { page } = panel(async (path, options) => {
    if (options) { writes += 1; committed = true; return {}; }
    if (committed) throw new Error("刷新离线");
    return { items: [] };
  });
  await page.updateContext(context()); await settle();
  page.openCreate(); page.data.eventName = "阅读";
  await page.saveEvent(); await page.saveEvent();
  assert.equal(writes, 1);
  assert.equal(page.data.showEditor, false);
  assert.equal(page.data.saving, false);
  assert.match(page.data.error, /刷新离线/);
  assert.equal(page.events.filter((event) => event.name === "changed").length, 1);
});

test("cancel leaves zero writes and changing family invalidates an in-flight write response", async () => {
  let resolveWrite, writes = 0;
  const { page, app } = panel(async (path, options) => {
    if (!options) return { items: [] };
    writes += 1; return new Promise((resolve) => { resolveWrite = resolve; });
  }, { globalData: { familyId: "first" } });
  await page.updateContext(context()); page.openCreate(); page.data.eventName = "阅读"; page.closeEditor();
  assert.equal(writes, 0);
  page.openCreate(); page.data.eventName = "阅读"; const saving = page.saveEvent();
  app.globalData.familyId = "second";
  await page.updateContext(context({ revision: 2 }));
  resolveWrite({}); await saving;
  assert.equal(page.data.eventName, "");
  assert.equal(page.data.showEditor, false);
  assert.equal(page.events.filter((event) => event.name === "changed").length, 0);
});

test("calendar preserves an initial day link for Today to resolve the active child", async () => {
  let reads = 0;
  const { page, app } = loadPage("pages/calendar/index.js", async () => {
    reads++;
    return [{ id: "first", active: true }];
  }, { globalData: { selectedChildId: "", currentMember: { role: "unknown" } } });
  page.onLoad({ day: "2026-11-30" });
  await page.onShow();
  await settle();
  assert.equal(reads, 0);
  assert.equal(app.globalData.scheduleIntent.day, "2026-11-30");
  assert.equal(app.globalData.scheduleIntent.childId, "");
  page.onUnload();
});

test("calendar compatibility consumes legacy create once without bypassing Today permissions", async () => {
  const { page, app, timers } = loadPage("pages/calendar/index.js", async () => [{ id: "child", name: "孩子", active: true }, { id: "archived", active: false }],
    { globalData: { useCloud: true, currentMember: null, openCalendarCreate: true } });
  page.onLoad(); await page.onShow();
  assert.equal(page.data.children, undefined);
  assert.equal(app.globalData.scheduleIntent.create, true);
  assert.equal(app.globalData.openCalendarCreate, false);
  page.onHide(); assert.equal(timers.size, 0);
  delete app.globalData.scheduleIntent;
  app.globalData.currentMember = { id: "member", role: "editor" };
  await page.onShow();
  assert.equal(app.globalData.scheduleIntent, undefined);
  assert.equal(timers.size, 0); page.onUnload();
});
