const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const { loadPage } = require("./harness");

const plain = (value) => JSON.parse(JSON.stringify(value));
const event = (dataset, value) => ({ currentTarget: { dataset }, detail: { value } });
const deferred = () => {
  let resolve;
  const promise = new Promise((done) => { resolve = done; });
  return { promise, resolve };
};
const summary = (state = "succeeded", overrides = {}) => ({ day: "2026-11-14", plan_id: "plan-1", state,
  question_count: state === "succeeded" ? 1 : 0, eligible_count: 1, available_retry: false,
  failed_attempt: null, search_status: "not_requested", questions: [], ...overrides });
const question = (overrides = {}) => ({ id: "q-1", subject_name: "数学", knowledge_name: "同分母分数",
  kind: "short_answer", prompt: "比较 2/5 与 3/5。", answer: "3/5 更大。", explanation: "分母相同，比较分子。",
  source: { title: "分数练习", domain: "example.org", url: "https://example.org/fractions" }, ...overrides });
const dashboard = (overrides = {}) => ({ day: "2026-11-14", review_worksheet_enabled: true,
  review_selection: { plan_id: "plan-1", day: "2026-11-14", sessions: [{ id: "g", items: [{ review_id: "r" }] }],
    selected_count: 1, selected_minutes: 5, planned_count: 1, today_feedback_count: 0 },
  todo_count: 1, required_todo_count: 1, estimated_minutes: 5, todo_groups: [], schedule_items: [],
  activity_suggestions: [], activity_remaining_count: 0, pending_confirmation_count: 0, analyzing_count: 0,
  failed_count: 0, daily_summary: { record_count: 0, subjects: [] }, ...overrides });

function today(request, role = "editor", todayDashboard = dashboard()) {
  return loadPage("pages/today/index.js", (path, options) => {
    if (path === "/children") return Promise.resolve([{ id: "child", name: "小禾" }]);
    if (path === "/children/child/subjects") return Promise.resolve([]);
    if (path === "/children/child/dashboard") return Promise.resolve(todayDashboard);
    return Promise.resolve(request(path, options));
  }, { globalData: { familyId: "family", selectedChildId: "child", currentMember: { id: "parent", role } } });
}

function detail(request, role = "editor", wx = {}) {
  let now = Date.parse("2026-11-14T08:00:00Z");
  class WorksheetDate extends Date { static now() { return now; } }
  const harness = loadPage("pages/review-worksheet/index.js", request,
    { globalData: { familyId: "family", selectedChildId: "child", currentMember: { id: "parent", role } },
      wx, Date: WorksheetDate });
  harness.page.onLoad({ childId: "child", day: "2026-11-14", planId: "plan-1" });
  harness.setClock = (iso) => { now = Date.parse(iso); };
  return harness;
}

test("today paints the review plan before automatic worksheet reservation finishes", async () => {
  const pending = deferred();
  const calls = [];
  const { page } = today((path, options) => { calls.push({ path, options }); return pending.promise; });
  await page.load();
  assert.equal(page.data.loading, false);
  assert.equal(page.data.worksheetEntryVisible, true);
  assert.match(page.data.worksheetEntryStatus, /准备/);
  const worksheets = calls.filter((call) => call.path.includes("review-worksheets"));
  assert.equal(worksheets.length, 1);
  assert.equal(worksheets[0].path, "/children/child/review-worksheets/today");
  assert.equal(worksheets[0].options.method, "POST");
  assert.deepEqual(plain(worksheets[0].options.data), { day: "2026-11-14", plan_id: "plan-1" });
  pending.resolve(summary());
  await Promise.resolve();
  assert.equal(page.data.worksheetEntryStatus, "1 道题");
});

test("viewer only reads existing worksheet; disabled backend hides entry and does not write", async () => {
  const calls = [];
  const { page } = today((path, options) => { calls.push({ path, options }); return summary(); }, "viewer");
  await page.load(); await Promise.resolve();
  assert.equal(calls.length, 1);
  assert.match(calls[0].path, /include_questions=false/);
  assert.equal(calls[0].options, undefined);
  assert.equal(page.data.worksheetEntryVisible, true);
  page.onHide();
  assert.equal(page.data.worksheetEntryVisible, false);
  const disabledCalls = [];
  const disabled = today((path) => { disabledCalls.push(path); return summary(); }, "editor",
    dashboard({ review_worksheet_enabled: false }));
  await disabled.page.load();
  assert.equal(disabled.page.data.worksheetEntryVisible, false);
  assert.equal(disabledCalls.some((path) => path.includes("review-worksheets")), false);
});

test("no selected or previously planned review never triggers generation", async () => {
  const calls = [];
  const { page } = today((path, options) => { calls.push([path, options]); return summary("empty"); }, "editor",
    dashboard({ review_selection: { plan_id: "plan-1", day: "2026-11-14", sessions: [], selected_count: 0,
      selected_minutes: 0, planned_count: 0, today_feedback_count: 0 } }));
  await page.load();
  assert.equal(calls.some(([path]) => path.includes("review-worksheets")), false);
  assert.equal(page.data.worksheetEntryVisible, false);
});

test("completed plan keeps an existing worksheet inside the manually expanded review section", async () => {
  const calls = [];
  const { page } = today((path, options) => { calls.push([path, options]); return summary(); }, "editor",
    dashboard({ todo_count: 0, review_selection: { plan_id: "plan-1", day: "2026-11-14", sessions: [],
      selected_count: 0, selected_minutes: 0, planned_count: 1, today_feedback_count: 1 } }));
  await page.load(); await Promise.resolve();
  assert.equal(page.data.sections.review, false);
  assert.equal(page.data.worksheetEntryVisible, true);
  assert.equal(calls.filter(([path, options]) => path.includes("review-worksheets") && options && options.method === "POST").length, 0);
  page.toggleSection(event({ section: "review" }));
  assert.equal(page.data.sections.review, true);
});

test("today discards late worksheet results after family changes", async () => {
  const pending = deferred();
  const { page, app } = today(() => pending.promise);
  await page.load();
  app.globalData.familyId = "different";
  pending.resolve(summary("failed", { available_retry: true, failed_attempt: 2 }));
  await Promise.resolve();
  assert.notEqual(page.data.worksheetEntryStatus, "待重试");
});

test("terminal failure uses an honest status instead of promising retry", async () => {
  const { page } = today(() => summary("failed", { available_retry: false, failed_attempt: 2 }));
  await page.load(); await Promise.resolve();
  assert.equal(page.data.worksheetEntryStatus, "暂不可用");
});

test("detail reads bounded questions and answers remain folded until tapped", async () => {
  const calls = [];
  const { page } = detail((path, options) => { calls.push([path, options]); return summary("succeeded", { questions: [question()] }); });
  await page.onShow();
  assert.equal(page.data.dateLabel, "11 月 14 日 星期六");
  assert.match(calls[0][0], /include_questions=true/);
  assert.equal(page.data.questions.length, 1);
  assert.equal(page.data.questions[0].expanded, false);
  page.toggleAnswer(event({ id: "q-1" }));
  assert.equal(page.data.questions[0].expanded, true);
  page.toggleAnswer(event({ id: "q-1" }));
  assert.equal(page.data.questions[0].expanded, false);
});

test("temporary edits validate all fields, hide stale source and never write", async () => {
  const calls = [];
  const { page } = detail((path, options) => { calls.push([path, options]); return summary("succeeded", { questions: [question()] }); });
  await page.onShow();
  page.toggleAnswer(event({ id: "q-1" }));
  page.startEdit(event({ id: "q-1" }));
  page.editField(event({ field: "answer" }, "   "));
  page.applyEdit();
  assert.match(page.data.editErrors.answer, /参考答案/);
  assert.equal(page.data.editingId, "q-1");
  page.editField(event({ field: "answer" }, "2/5 比 3/5 小"));
  page.applyEdit();
  assert.equal(page.data.questions[0].answer, "2/5 比 3/5 小");
  assert.equal(page.data.questions[0].source, null);
  assert.equal(page.data.editingId, "");
  assert.equal(calls.length, 1);
  await page.refreshProgress();
  assert.equal(page.data.questions[0].answer, "2/5 比 3/5 小");
  assert.equal(page.data.questions[0].source, null);
});

test("idle reservation and succeeded retry fetch detail after summary responses", async () => {
  let reads = 0;
  const { page } = detail((_path, options) => {
    if (options && options.method === "POST") return summary("succeeded");
    reads += 1;
    return reads === 1 ? summary("idle") : summary("succeeded", { questions: [question()] });
  });
  await page.onShow();
  assert.equal(reads, 2);
  assert.equal(page.data.questions.length, 1);

  let retryReads = 0;
  const retryDetail = detail((_path, options) => {
    if (options && options.method === "POST") return summary("succeeded");
    retryReads += 1;
    return retryReads === 1 ? summary("failed", { available_retry: true, failed_attempt: 2 })
      : summary("succeeded", { questions: [question()] });
  });
  await retryDetail.page.onShow();
  await retryDetail.page.retry();
  assert.equal(retryReads, 2);
  assert.equal(retryDetail.page.data.questions.length, 1);
});

test("overtaken detail read cannot replace newer questions", async () => {
  const first = deferred(), second = deferred(); let calls = 0;
  const { page } = detail(() => { calls += 1; return calls === 1 ? first.promise : second.promise; });
  const oldRead = page.onShow();
  const currentRead = page.refreshProgress();
  second.resolve(summary("succeeded", { questions: [question({ prompt: "较新的题干" })] }));
  await currentRead;
  first.resolve(summary("succeeded", { questions: [question({ prompt: "旧题干" })] }));
  await oldRead;
  assert.equal(page.data.questions[0].prompt, "较新的题干");
});

test("refresh during initial reservation eventually reads the accepted worksheet", async () => {
  const reservation = deferred(); let reads = 0;
  const { page } = detail((_path, options) => {
    if (options && options.method === "POST") return reservation.promise;
    reads += 1;
    if (reads < 3) return summary("idle");
    return summary("succeeded", { questions: [question()] });
  });
  const initial = page.onShow();
  await Promise.resolve(); await Promise.resolve();
  await page.refreshProgress();
  reservation.resolve(summary("queued"));
  await initial;
  assert.equal(reads, 3);
  assert.equal(page.data.questions.length, 1);
});

test("viewer cannot edit or retry, but can copy only a safe source", async () => {
  const copied = [];
  const { page } = detail(() => summary("succeeded", { questions: [question()] }), "viewer",
    { setClipboardData({ data, success }) { copied.push(data); success(); } });
  await page.onShow();
  page.toggleAnswer(event({ id: "q-1" }));
  page.startEdit(event({ id: "q-1" }));
  assert.equal(page.data.editingId, "");
  page.copySource(event({ id: "q-1" }));
  assert.deepEqual(copied, ["https://example.org/fractions"]);
});

test("unsafe citation is omitted and cannot reach clipboard", async () => {
  const copied = [];
  const { page } = detail(() => summary("succeeded", { questions: [question({ source: {
    title: "bad", domain: "example.org", url: "https://example.org@evil.test/track" } })] }), "viewer",
  { setClipboardData({ data }) { copied.push(data); } });
  await page.onShow();
  page.toggleAnswer(event({ id: "q-1" }));
  assert.equal(page.data.questions[0].source, null);
  page.copySource(event({ id: "q-1" }));
  assert.deepEqual(copied, []);
});

test("clipboard completion after hide cannot mutate page state", async () => {
  let complete;
  const { page } = detail(() => summary("succeeded", { questions: [question()] }), "viewer",
    { setClipboardData({ success }) { complete = success; } });
  await page.onShow();
  page.toggleAnswer(event({ id: "q-1" }));
  page.copySource(event({ id: "q-1" }));
  page.onHide(); complete();
  assert.equal(page.data.copiedId, "");
});

for (const [status, errorKind] of [[403, "unavailable"], [404, "unavailable"], [409, "expired"], [200, "expired"]]) {
  test(`previously shown questions, answers and local edits disappear when scope is invalid (${status})`, async () => {
    let invalid = false;
    const copied = [];
    const { page } = detail(() => {
      if (!invalid) return summary("succeeded", { questions: [question()] });
      if (status === 200) return summary("succeeded", { plan_id: "other-plan", questions: [question()] });
      throw Object.assign(Error("private"), { statusCode: status });
    }, "editor", { setClipboardData({ data }) { copied.push(data); } });
    await page.onShow();
    page.toggleAnswer(event({ id: "q-1" }));
    page.startEdit(event({ id: "q-1" }));
    assert.equal(page.data.editingId, "q-1");
    invalid = true;
    await page.refreshProgress();
    assert.equal(page.data.errorKind, errorKind);
    page.copySource(event({ id: "q-1" }));
    assert.deepEqual(copied, []);
    assert.equal(page.data.questions.length, 0);
    assert.equal(page.data.questionCount, 0);
    assert.equal(page.data.eligibleCount, 0);
    assert.equal(page.data.editingId, "");
    assert.equal(page.data.editPrompt, "");
  });
}

test("a family change immediately prevents interacting with the previously read worksheet", async () => {
  let copied = 0;
  const { page, app } = detail(() => summary("succeeded", { questions: [question()] }), "editor",
    { setClipboardData() { copied += 1; } });
  await page.onShow();
  page.toggleAnswer(event({ id: "q-1" }));
  app.globalData.familyId = "elsewhere";
  page.copySource(event({ id: "q-1" }));
  assert.equal(copied, 0);
  assert.equal(page.data.questions.length, 0);
});

test("changed role blocks new reads and edits before a server round trip", async () => {
  let reads = 0;
  const { page, app } = detail(() => { reads += 1; return summary("succeeded", { questions: [question()] }); });
  await page.onShow();
  page.toggleAnswer(event({ id: "q-1" }));
  app.globalData.currentMember.role = "viewer";
  page.startEdit(event({ id: "q-1" }));
  await page.refreshProgress();
  assert.equal(reads, 1);
  assert.equal(page.data.errorKind, "unavailable");
  assert.equal(page.data.questions.length, 0);
  assert.equal(page.data.editingId, "");
});

test("idle POST with a mismatched scope never requests or reveals that sheet", async () => {
  let reads = 0;
  const { page } = detail((_path, options) => {
    if (options && options.method === "POST") return summary("succeeded", { plan_id: "other-plan", questions: [question()] });
    reads += 1;
    return summary("idle");
  });
  await page.onShow();
  assert.equal(reads, 1);
  assert.equal(page.data.errorKind, "expired");
  assert.equal(page.data.questions.length, 0);
});

test("overtaken idle POST still rejects a mismatched scope", async () => {
  const reservation = deferred(); let reads = 0;
  const { page } = detail((_path, options) => {
    if (options && options.method === "POST") return reservation.promise;
    reads += 1;
    return summary("idle");
  });
  const first = page.onShow();
  await Promise.resolve(); await Promise.resolve();
  await page.refreshProgress();
  reservation.resolve(summary("succeeded", { plan_id: "other-plan", questions: [question()] }));
  await first;
  assert.equal(reads, 2);
  assert.equal(page.data.errorKind, "expired");
  assert.equal(page.data.questions.length, 0);
});

test("lost initial reservation retries only after explicit refresh still reads idle", async () => {
  let posts = 0, reads = 0;
  const { page } = detail((_path, options) => {
    if (options && options.method === "POST") {
      posts += 1;
      if (posts === 1) throw Object.assign(Error("transport"), { statusCode: 503 });
      return summary("queued");
    }
    reads += 1;
    return summary("idle");
  });
  await page.onShow();
  assert.equal(posts, 1);
  assert.equal(page.data.errorKind, "read-error");
  await page.refreshProgress();
  assert.equal(reads, 2);
  assert.equal(posts, 2);
  assert.equal(page.data.state, "queued");
});

test("accepted reservation with lost response remains one POST when refresh reads queued", async () => {
  let posts = 0, accepted = false;
  const { page } = detail((_path, options) => {
    if (options && options.method === "POST") {
      posts += 1;
      accepted = true;
      throw Object.assign(Error("transport"), { statusCode: 503 });
    }
    return summary(accepted ? "queued" : "idle");
  });
  await page.onShow();
  await page.refreshProgress();
  assert.equal(posts, 1);
  assert.equal(page.data.state, "queued");
});

test("retry authorization loss clears the failed attempt and conflict reads the latest status", async () => {
  let status = 403, reads = 0;
  const { page } = detail((_path, options) => {
    if (options && options.method === "POST") return Promise.reject(Object.assign(Error("private"), { statusCode: status }));
    reads += 1;
    return reads === 1 ? summary("failed", { available_retry: true, failed_attempt: 2 })
      : summary("succeeded", { questions: [question()] });
  });
  await page.onShow();
  await page.retry();
  assert.equal(page.data.errorKind, "unavailable");
  assert.equal(page.data.availableRetry, false);
  assert.equal(page.data.failedAttempt, null);
  assert.equal(reads, 1);

  let conflictReads = 0;
  const conflict = detail((_path, options) => {
    if (options && options.method === "POST") return Promise.reject(Object.assign(Error("conflict"), { statusCode: 409 }));
    conflictReads += 1;
    return conflictReads === 1 ? summary("failed", { available_retry: true, failed_attempt: 2 })
      : summary("succeeded", { questions: [question()] });
  });
  await conflict.page.onShow();
  await conflict.page.retry();
  assert.equal(conflictReads, 2);
  assert.equal(conflict.page.data.errorKind, "");
  assert.equal(conflict.page.data.state, "succeeded");
  assert.equal(conflict.page.data.questions.length, 1);
});

test("retry response for another plan cannot reveal questions or start another read", async () => {
  let reads = 0;
  const { page } = detail((_path, options) => {
    if (options && options.method === "POST") return summary("succeeded", { plan_id: "other-plan", questions: [question()] });
    reads += 1;
    return summary("failed", { available_retry: true, failed_attempt: 2 });
  });
  await page.onShow();
  await page.retry();
  assert.equal(reads, 1);
  assert.equal(page.data.errorKind, "expired");
  assert.equal(page.data.questions.length, 0);
  assert.equal(page.data.availableRetry, false);
});

test("late read after a role change clears previously shown answers", async () => {
  const pending = deferred(); let reads = 0;
  const { page, app } = detail(() => {
    reads += 1;
    return reads === 1 ? summary("succeeded", { questions: [question()] }) : pending.promise;
  });
  await page.onShow();
  page.toggleAnswer(event({ id: "q-1" }));
  const refreshing = page.refreshProgress();
  app.globalData.currentMember.role = "viewer";
  pending.resolve(summary("succeeded", { questions: [question()] }));
  await refreshing;
  assert.equal(page.data.errorKind, "unavailable");
  assert.equal(page.data.questions.length, 0);
});

test("same-context transient read error keeps the existing question and unsaved edit", async () => {
  let fail = false;
  const { page } = detail(() => {
    if (fail) throw Object.assign(Error("temporary"), { statusCode: 503 });
    return summary("succeeded", { questions: [question()] });
  });
  await page.onShow();
  page.toggleAnswer(event({ id: "q-1" }));
  page.startEdit(event({ id: "q-1" }));
  page.editField(event({ field: "prompt" }, "本次修改中的题干"));
  fail = true;
  await page.refreshProgress();
  assert.equal(page.data.errorKind, "read-error");
  assert.equal(page.data.questions.length, 1);
  assert.equal(page.data.editingId, "q-1");
  assert.equal(page.data.editPrompt, "本次修改中的题干");
});

for (const statusCode of [401, 410]) {
  test(`HTTP ${statusCode} withdraws previously rendered answers and source actions`, async () => {
    let reads = 0, copyCalls = 0;
    const { page, wx } = detail(() => {
      if (reads++) throw Object.assign(Error("scope loss"), { statusCode });
      return summary("succeeded", { questions: [question()] });
    });
    wx.setClipboardData = () => { copyCalls += 1; };
    await page.onShow();
    page.toggleAnswer(event({ id: "q-1" }));
    page.startEdit(event({ id: "q-1" }));
    await page.refreshProgress();
    assert.equal(page.data.errorKind, statusCode === 410 ? "expired" : "unavailable");
    assert.equal(page.data.questions.length, 0);
    assert.equal(page.data.editingId, "");
    assert.equal(page.data.editAnswer, "");
    page.copySource(event({ id: "q-1" }));
    assert.equal(copyCalls, 0);
  });
}

test("real bootstrap role change clears a visible ready sheet without a page action", async () => {
  const { page, app, wx } = detail(() => summary("succeeded", { questions: [question()] }));
  await page.onShow();
  page.toggleAnswer(event({ id: "q-1" }));
  page.startEdit(event({ id: "q-1" }));
  page.route = "pages/review-worksheet/index";

  let definition, selectedChild = "child", role = "editor";
  vm.runInNewContext(fs.readFileSync("apps/miniprogram/app.js", "utf8"), {
    App(value) { definition = value; }, wx, getCurrentPages: () => [page],
    require(module) {
      if (module === "./utils/api") return { request: async () => ({
        state: "bound", member: { id: "parent", role }, family: { id: "family" }, children: [{ id: selectedChild }]
      }) };
      if (module === "./utils/child-context") return { syncSelection(instance) {
        if (selectedChild !== instance.globalData.selectedChildId) instance.selectChild(selectedChild);
      } };
      return {};
    }
  });
  Object.assign(app, { ...definition, globalData: app.globalData });
  await app.refreshBootstrap();
  assert.equal(page.data.questions[0].expanded, true);
  role = "viewer";
  await app.refreshBootstrap();
  assert.equal(page.data.errorKind, "unavailable");
  assert.equal(page.data.questions.length, 0);
  assert.equal(page.data.editingId, "");

  role = "editor";
  await app.refreshBootstrap();
  await page.onShow();
  page.toggleAnswer(event({ id: "q-1" }));
  selectedChild = "sibling";
  app.selectChild(selectedChild);
  assert.equal(page.data.errorKind, "unavailable");
  assert.equal(page.data.questions.length, 0);
});

test("polling caps at ten reads and refresh starts one new batch", async () => {
  let reads = 0;
  const { page, timers } = detail(() => { reads += 1; return summary("running"); });
  await page.onShow();
  for (let i = 0; i < 10; i += 1) {
    const timer = page.pollTimer;
    assert.ok(timer, `poll ${i + 1}`);
    timers.delete(timer);
    timer();
    await Promise.resolve();
    await Promise.resolve();
  }
  assert.equal(reads, 11);
  assert.equal(page.data.pollStopped, true);
  assert.deepEqual([...timers], [page.expiryTimer]);
  await page.refreshProgress();
  assert.equal(reads, 12);
  assert.equal(page.data.pollStopped, false);
  page.onHide();
  assert.equal(timers.size, 0);
});

test("failed worksheet retry carries failed attempt and is single flight", async () => {
  const pending = deferred(); const calls = [];
  const { page } = detail((path, options) => {
    calls.push([path, options]);
    return options && options.method === "POST" ? pending.promise : summary("failed", { available_retry: true, failed_attempt: 2 });
  });
  await page.onShow();
  const first = page.retry(); await page.retry();
  assert.equal(calls.length, 2);
  assert.deepEqual(plain(calls[1][1].data), { day: "2026-11-14", plan_id: "plan-1", failed_attempt: 2 });
  pending.resolve(summary("queued")); await first;
  assert.equal(page.data.state, "queued");
});

test("retry errors remain visible and conflict reloads current state", async () => {
  let retryStatus = 503, reads = 0;
  const { page } = detail((_path, options) => {
    if (options && options.method === "POST") return Promise.reject(Object.assign(Error("private"), { statusCode: retryStatus }));
    reads += 1;
    return summary("failed", { available_retry: true, failed_attempt: 2 });
  });
  await page.onShow();
  await page.retry();
  assert.match(page.data.error, /未能重试/);
  const wxml = fs.readFileSync("apps/miniprogram/pages/review-worksheet/index.wxml", "utf8");
  assert.match(wxml, /worksheet-field-error[^>]*wx:if="\{\{error\}\}"/);
  retryStatus = 409;
  await page.retry();
  assert.equal(reads, 2);
  assert.equal(page.data.error, "");
});

test("detail ignores late reads after hide and does not leave polling timers", async () => {
  const pending = deferred();
  const { page, timers } = detail(() => pending.promise);
  const loading = page.onShow();
  page.onHide(); pending.resolve(summary("succeeded", { questions: [question()] }));
  await loading;
  assert.equal(page.data.questions.length, 0);
  assert.equal(timers.size, 0);
});

test("a visible worksheet automatically clears its answers and local edit at Shanghai midnight", async () => {
  let reads = 0;
  const { page, setClock, timers } = detail(() => {
    reads += 1;
    return summary("succeeded", { questions: [question()] });
  });
  setClock("2026-11-14T15:59:59Z");
  await page.onShow();
  page.toggleAnswer(event({ id: "q-1" }));
  page.startEdit(event({ id: "q-1" }));
  assert.equal(page.data.editingId, "q-1");
  assert.equal(page.data.questions[0].expanded, true);
  assert.equal(timers.size, 1, "an open, complete sheet needs one local expiry callback");
  setClock("2026-11-14T16:00:00Z");
  const fire = [...timers][0];
  timers.delete(fire); fire();
  assert.equal(page.data.errorKind, "expired");
  assert.equal(page.data.questionCount, 0);
  assert.deepEqual(plain(page.data.questions), []);
  assert.equal(page.data.editingId, "");
  assert.equal(page.data.editAnswer, "");
  assert.equal(timers.size, 0);
  assert.equal(reads, 1, "expiry must not start background network calls");
});

test("midnight blocks copying immediately even when the platform defers its expiry callback", async () => {
  let copies = 0;
  const { page, setClock } = detail(() => summary("succeeded", { questions: [question()] }),
    "editor", { setClipboardData() { copies += 1; } });
  setClock("2026-11-14T15:59:59Z");
  await page.onShow();
  page.toggleAnswer(event({ id: "q-1" }));
  page.copySource(event({ id: "q-1" }));
  assert.equal(copies, 1);
  setClock("2026-11-14T16:00:01Z");
  page.copySource(event({ id: "q-1" }));
  page.toggleAnswer(event({ id: "q-1" }));
  assert.equal(copies, 1);
  assert.equal(page.data.errorKind, "expired");
  assert.equal(page.data.questions.length, 0);
});

test("a late successful response cannot restore a worksheet after Shanghai midnight", async () => {
  const response = deferred();
  let reads = 0;
  const { page, setClock } = detail(() => { reads += 1; return response.promise; });
  setClock("2026-11-14T15:59:59Z");
  const inFlight = page.onShow();
  setClock("2026-11-14T16:00:01Z");
  response.resolve(summary("succeeded", { questions: [question()] }));
  await inFlight;
  assert.equal(page.data.errorKind, "expired");
  assert.equal(page.data.questions.length, 0);
  page.onHide();
  await page.onShow();
  assert.equal(reads, 1);
});

test("worksheet route and native content selectors are wired", () => {
  const app = require("../../apps/miniprogram/app.json");
  const wxml = fs.readFileSync("apps/miniprogram/pages/review-worksheet/index.wxml", "utf8");
  assert.ok(app.pages.includes("pages/review-worksheet/index"));
  for (const name of ["toggleAnswer", "startEdit", "applyEdit", "copySource", "retry", "refreshProgress"]) {
    assert.match(wxml, new RegExp(`bindtap="${name}"`));
  }
});
