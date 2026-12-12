const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");

const profiles = [{ id: "child", name: "小满" }, { id: "other", name: "小禾" }];
const appScope = { familyId: "family", currentMember: { role: "editor" } };
const flush = () => new Promise(resolve => setImmediate(resolve));
function dashboard(day = "2026-12-12") {
  return { day, todo_count: 0, todo_groups: [], daily_summary: { record_count: 0, subjects: [] },
    schedule_items: [{ id: "1", source: "activity_schedule", subject_id: "p", name: "钢琴", completed: true },
      { id: "1", source: "calendar", name: "钢琴", completed: false }],
    activity_suggestions: [{ suggested: true, subject_id: "p" }, { suggested: true, subject_id: "q" }] };
}

test("the child can read schedules while the dashboard is still pending or has failed", async () => {
  let rejectDashboard;
  const { page } = loadPage("pages/today/index.js", async path => {
    if (path === "/children") return profiles;
    if (path.endsWith("/dashboard")) return new Promise((_, reject) => { rejectDashboard = reject; });
    return [];
  });
  const loading = page.load();
  await flush();
  const before = page.data.scheduleContext;
  rejectDashboard(Error("复习不可用")); await loading;
  assert.equal(before?.childId, "child");
  assert.equal(page.data.scheduleContext.childId, "child");
  assert.match(page.data.error, /复习不可用/);
  assert.equal(page.data.dashboard, null);
});

test("Today sends the server day and per-source completion, never an activity name match", async () => {
  const calls = [];
  const { page, app } = loadPage("pages/today/index.js", async path => {
    calls.push(path);
    if (path === "/children") return profiles;
    if (path.endsWith("/dashboard")) return dashboard();
    return [];
  }, { globalData: { ...appScope, scheduleIntent: { day: "2026-12-11", childId: "child" } } });
  await page.onShow(); await flush();
  const context = page.data.scheduleContext;
  assert.equal(context?.today, "2026-12-12");
  assert.equal(context.intent.day, "2026-12-11");
  assert.equal(app.globalData.scheduleIntent, undefined);
  assert.equal(context.completed.find(x => x.source === "activity_schedule").completed, true);
  assert.equal(context.completed.find(x => x.source === "calendar").completed, false);
  assert.deepEqual([...context.suggestions.map(x => x.subject_id)], ["q"]);
  assert.deepEqual(calls, ["/children", "/children/child/dashboard"]);
  page.onHide(); assert.equal(page.data.scheduleContext, null);
  await page.onShow(); await flush();
  assert.ok(!page.data.scheduleContext.intent);
  assert.equal(page.data.dashboard.daily_tasks.day, "2026-12-12");
  page.onUnload();
});

test("switching child or role invalidates the former schedule context and editor", async () => {
  const { page, app } = loadPage("pages/today/index.js", async path =>
    path === "/children" ? profiles : path.endsWith("/dashboard") ? dashboard() : [],
  { globalData: { ...appScope } });
  const bar = {};
  page.getTabBar = () => ({ setData(data) { Object.assign(bar, data); } });
  await page.load();
  page.scheduleVisibility({ detail: { open: true } });
  assert.ok(bar.scheduleOverlayVisible);
  page.scheduleVisibility({ detail: { open: false } });
  assert.equal(bar.scheduleOverlayVisible, false);
  await page.chooseChild({ currentTarget: { dataset: { index: 1 } } });
  assert.equal(page.data.scheduleContext.childId, "other");
  app.globalData.currentMember = { role: "viewer" };
  page.onFamilyScopeChanged();
  assert.ok(!page.data.scheduleContext?.canWrite);
  await flush();
  assert.equal(page.data.scheduleContext.canWrite, false);
});

test("external child selection cancels stale data and a background receipt cannot reactivate Today", async () => {
  const calls = [];
  const { page, app } = loadPage("pages/today/index.js", async path => {
    calls.push(path);
    return path === "/children" ? profiles : dashboard();
  }, { globalData: { ...appScope } });
  await page.onShow();
  app.globalData.selectedChildId = "other";
  const next = page.onFamilyScopeChanged();
  assert.equal(page.data.scheduleContext, null);
  await next;
  assert.equal(page.data.scheduleContext.childId, "other");
  page.onHide();
  const before = calls.length;
  await page.scheduleChanged();
  assert.equal(calls.length, before);
  assert.equal(page.data.scheduleContext, null);
});

test("synchronous archived-child fallback keeps the current load and does not reread children", async () => {
  let reads = 0;
  const { page, app } = loadPage("pages/today/index.js", async path => {
    if (path === "/children") return ++reads === 1 ? profiles : profiles.slice(1);
    return dashboard();
  }, { globalData: { ...appScope } });
  app.selectChild = id => { app.globalData.selectedChildId = id; page.onFamilyScopeChanged(); };
  await page.onShow();
  await page.load();
  assert.equal(reads, 2);
  assert.equal(page.data.scheduleContext.childId, "other");
  assert.equal(page.data.dashboard.day, "2026-12-12");
  page.onHide();
});

function activity(day) {
  const writes = [];
  const result = loadPage("pages/activity/edit.js", async (path, options) => {
    if (path === "/children") return profiles;
    if (path.endsWith("/subjects")) return [{ id: "p", name: "钢琴", kind: "activity" }];
    writes.push(options.data);
  }, { globalData: { ...appScope } });
  result.page.onLoad({ subjectId: "p", day, childId: "child" });
  return { ...result, writes };
}

test("historical practice preserves the Shanghai date and child from the selected occurrence", async () => {
  const { page, writes } = activity("2025-09-09");
  await flush();
  assert.equal(page.data.date, "2025-09-09");
  page.setData({ time: "07:30" });
  await page.save();
  assert.equal(writes.length, 1);
  assert.equal(writes[0].child_id, "child");
  assert.equal(new Date(writes[0].occurred_at).toISOString(), "2025-09-08T23:30:00.000Z");
});

test("future, invalid dates and stale practice targets cannot submit", async () => {
  for (const day of ["2099-01-01", "2025-02-29", "2025-12-10"]) {
    const { page, app, writes } = activity(day);
    await flush();
    if (day === "2025-12-10") app.globalData.selectedChildId = "other";
    await page.save();
    assert.equal(writes.length, 0);
  }
});

test("Shanghai midnight reschedules once while visible and a late timer cannot restart after hiding", async () => {
  let stamp = Date.parse("2026-12-12T15:59:59.800Z");
  class Clock extends Date {
    constructor(...args) { super(...(args.length ? args : [stamp])); }
    static now() { return stamp; }
  }
  const { exports: dates, timers } = loadPage("utils/schedule-date.js", null, { Date: Clock });
  assert.equal(dates.shanghaiDay(), "2026-12-12");
  let changes = 0;
  const stop = dates.watchMidnight(() => { changes++; });
  const [tick] = timers;
  stamp += 400;
  timers.delete(tick); tick();
  assert.equal(dates.shanghaiDay(), "2026-12-13");
  assert.equal(changes, 1);
  const [late] = timers;
  stop(); stamp += 86400000; late();
  assert.equal(changes, 1);
  assert.equal(timers.size, 0);
});
