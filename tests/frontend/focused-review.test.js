const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");

const event = (reviewId = "r", action = "expand") => ({ detail: { reviewId, knowledgeId: "k", action } });
const points = (start, count) => Array.from({ length: count }, (_, index) => ({ id: `p${start + index}`, name: `考点${start + index}`, rule: "10以内", source_count: 1 }));
const item = () => ({ review_id: "r", knowledge_id: "k", knowledge_name: "数的分与合", observed_points_preview: points(1, 5), observed_point_count: 125, point_cursor: "preview", material_status: "failed" });
const group = () => ({ id: "g", subject_name: "数学", items: [item()] });
const deferred = () => { let resolve, reject; const promise = new Promise((yes, no) => { resolve = yes; reject = no; }); return { promise, resolve, reject }; };
function today(request, extra = {}) {
  const harness = loadPage("pages/today/index.js", request, { globalData: { familyId: "f", currentMember: { id: "m", role: "editor" } }, ...extra });
  harness.page.loadGeneration = 1;
  harness.page.setData({ loading: false, childId: "child", canWrite: true, dashboard: { day: "2026-12-12", todo_groups: [group()], must_todo_groups: [group()], optional_todo_groups: [] }, todoCards: [group()] });
  return harness;
}

test("review card shows at most three observed points and preserves unknown versus zero", () => {
  const { page } = loadPage("components/todo-card/index.js", async () => {});
  page.methods.buildView.call(page, group());
  const row = page.data.view.items[0];
  assert.equal(row.observedPoints.length, 3);
  assert.equal(row.pointCount, 125);
  assert.equal(row.materialStatusText, "练习题暂未备好");
  page.methods.buildView.call(page, { items: [{ review_id: "old", knowledge_name: "旧知识", review_material: { exam_points: ["未经规范映射的旧考点"] } }] });
  assert.equal(page.data.view.items[0].pointCount, null);
  assert.equal(page.data.view.items[0].observedPoints.length, 0);
  page.methods.buildView.call(page, { items: [{ ...item(), observed_point_count: 0, observed_points_preview: [] }] });
  assert.equal(page.data.view.items[0].pointCount, 0);
});

test("expanded observed points use bounded GET windows, deduplicate, and collapse to preview", async () => {
  const calls = [];
  const { page } = today(async (path, options) => {
    calls.push([path, options]);
    const index = calls.length;
    return { knowledge_id: "k", revision: 3, items: points((index - 1) * 20 + 1, 20), exact_total: 125, next_cursor: `c${index}` };
  });
  await page.observedPoints(event());
  assert.equal(page.data.pointStates.k.rows.length, 20);
  assert.match(calls[0][0], /\/children\/child\/knowledge\/k\/observed-points\?limit=20$/);
  for (let index = 0; index < 5; index += 1) await page.observedPoints(event("r", "more"));
  assert.equal(page.data.pointStates.k.rows.length, 20, "the sixth page replaces the 100-row window");
  assert.equal(page.data.pointStates.k.offset, 100);
  assert.equal(page.data.pointStates.k.total, 125);
  assert.ok(calls.every(([, options]) => !options?.method));
  await page.observedPoints(event("r", "collapse"));
  assert.equal(page.data.pointStates.k.expanded, false);
});

test("point pagination retains rows on failure, restarts invalid cursor, and rejects stale scope", async () => {
  let mode = "ok";
  const pending = deferred();
  const { page, app } = today(async () => {
    if (mode === "late") return pending.promise;
    if (mode === "fail") throw new Error("offline");
    if (mode === "conflict") throw Object.assign(new Error("changed"), { statusCode: 409 });
    return { knowledge_id: "k", revision: 3, items: points(1, 20), exact_total: 45, next_cursor: "next" };
  });
  await page.observedPoints(event());
  mode = "fail";
  await page.observedPoints(event("r", "more"));
  assert.equal(page.data.pointStates.k.rows.length, 20);
  assert.ok(page.data.pointStates.k.error);
  mode = "conflict";
  await page.observedPoints(event("r", "more"));
  assert.equal(page.data.pointStates.k.restart, true);
  mode = "late";
  const read = page.observedPoints(event("r", "retry"));
  app.globalData.selectedChildId = "other";
  pending.resolve({ knowledge_id: "k", revision: 4, items: points(40, 20), exact_total: 45 });
  await read;
  assert.notEqual(page.data.pointStates.k.rows[0]?.id, "p40");
});

test("feedback stays visible until acknowledged, blocks duplicates, retains retry key and error", async () => {
  const pending = deferred();
  const calls = [];
  let fail = true;
  const { page } = today(async (path, options) => {
    calls.push([path, options]);
    await pending.promise;
    if (fail) throw new Error("offline");
  });
  let loads = 0;
  page.load = async () => { loads += 1; };
  const first = page.feedback({ detail: { reviewId: "r", action: "complete" } });
  const duplicate = page.feedback({ detail: { reviewId: "r", action: "complete" } });
  const visibleBeforeAck = page.data.todoCards[0]?.items.length || 0;
  const pendingCalls = calls.length;
  pending.resolve();
  await Promise.all([first, duplicate]);
  assert.equal(visibleBeforeAck, 1);
  assert.equal(pendingCalls, 1);
  assert.equal(page.data.todoCards[0].items[0].review_id, "r");
  assert.ok(page.data.feedbackError);
  assert.equal(loads, 0);
  fail = false;
  await page.feedback({ detail: { reviewId: "r", action: "complete" } });
  assert.equal(calls[0][1].idempotencyKey, calls[1][1].idempotencyKey);
  assert.equal(loads, 1);
});

test("late feedback failure after a child switch never restores the former child", async () => {
  const pending = deferred();
  const { page, app } = today(() => pending.promise);
  const write = page.feedback({ detail: { reviewId: "r", action: "complete" } });
  app.globalData.selectedChildId = "other";
  page.setData({ childId: "other", dashboard: { day: "2026-12-12", todo_groups: [] }, todoCards: [] });
  pending.reject(new Error("offline"));
  await write;
  assert.equal(page.data.childId, "other");
  assert.equal(page.data.todoCards.length, 0);
});

test("feedback cannot write after role loss or allow a stale success to refresh another family", async () => {
  const pending = deferred();
  let requests = 0, loads = 0;
  const { page, app } = today(() => { requests += 1; return pending.promise; });
  page.load = async () => { loads += 1; };
  app.globalData.currentMember.role = "viewer";
  await page.feedback({ detail: { reviewId: "r", action: "complete" } });
  assert.equal(requests, 0);
  app.globalData.currentMember.role = "editor";
  const write = page.feedback({ detail: { reviewId: "r", action: "complete" } });
  app.globalData.familyId = "different";
  pending.resolve();
  await write;
  assert.equal(loads, 0);
});

test("a confirmed feedback cannot be sent again while the authoritative plan refreshes", async () => {
  let requests = 0;
  const { page } = today(async () => { requests += 1; });
  page.load = async () => { page.setData({ loading: true }); };
  await page.feedback({ detail: { reviewId: "r", action: "complete" } });
  await page.feedback({ detail: { reviewId: "r", action: "complete" } });
  assert.equal(requests, 1);
});

test("duplicate expand does not fetch twice and collapse rejects late rows", async () => {
  const pending = deferred();
  let requests = 0;
  const { page } = today(() => { requests += 1; return pending.promise; });
  const read = page.observedPoints(event());
  await page.observedPoints(event());
  assert.equal(requests, 1);
  await page.observedPoints(event("r", "collapse"));
  pending.resolve({ knowledge_id: "k", revision: 3, items: points(1, 20), exact_total: 40 });
  await read;
  assert.equal(page.data.pointStates.k.expanded, false);
  assert.equal(page.data.pointStates.k.rows.length, 0);
});

test("same-page duplicate points are removed and forbidden reads offer no write retry", async () => {
  let failed = false;
  const { page } = today(async () => {
    if (failed) throw Object.assign(new Error("forbidden"), { statusCode: 403 });
    return { knowledge_id: "k", revision: 3, items: [points(1, 1)[0], points(1, 1)[0]], exact_total: 40, next_cursor: "more" };
  });
  await page.observedPoints(event());
  assert.equal(page.data.pointStates.k.rows.length, 1);
  failed = true;
  await page.observedPoints(event("r", "more"));
  assert.equal(page.data.pointStates.k.forbidden, true);
  assert.equal(page.data.pointStates.k.rows.length, 1);
});

test("opening another knowledge discards the former expanded window and its late request", async () => {
  const old = deferred();
  const { page } = today(async (path) => path.includes("/knowledge/k/" ) ? old.promise : { knowledge_id: "second", revision: 1, items: points(80, 20), exact_total: 20 });
  page.data.todoCards[0].items.push({ ...item(), review_id: "second-review", knowledge_id: "second" });
  const reading = page.observedPoints(event());
  await page.observedPoints({ detail: { reviewId: "second-review", knowledgeId: "second", action: "expand" } });
  old.resolve({ knowledge_id: "k", revision: 1, items: points(1, 20), exact_total: 20 });
  await reading;
  assert.deepEqual(Object.keys(page.data.pointStates), ["second"]);
});

test("a Shanghai midnight rejects pending feedback and clears yesterday's view before refresh", async () => {
  let now = Date.parse("2026-12-12T15:59:59Z");
  class Clock extends Date { static now() { return now; } }
  const pending = deferred();
  const { page } = today(() => pending.promise, { Date: Clock });
  page.reviewClockDay = "2026-12-12";
  let refreshed = 0;
  const originalLoad = page.load;
  page.load = async () => { refreshed += 1; };
  const write = page.feedback({ detail: { reviewId: "r", action: "complete" } });
  now = Date.parse("2026-12-12T16:00:01Z");
  pending.resolve();
  await write;
  assert.equal(refreshed, 0);
  page.load = originalLoad;
  const refresh = page.load();
  assert.equal(page.data.dashboard, null);
  assert.equal(page.data.todoCards.length, 0);
  await refresh;
});
