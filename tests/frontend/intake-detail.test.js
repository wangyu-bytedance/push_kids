const test = require("node:test");
const assert = require("node:assert/strict");
const intake = require("../../apps/miniprogram/pages/submission/intake");
const fs = require("node:fs");
const vm = require("node:vm");

function controller(api) {
  const module = { exports: {} };
  vm.runInNewContext(fs.readFileSync("apps/miniprogram/pages/submission/intake.js", "utf8"), {
    require: path => path.endsWith("/date") ? { friendlyTime: value => value || "" } : api,
    module, wx: {}, getApp: () => ({ globalData: {} }), setTimeout, clearTimeout
  });
  const page = { ...module.exports.methods, data: { ...JSON.parse(JSON.stringify(module.exports.data)),
    canWrite: true, id: "sid" }, loadRequest: 1 };
  page.setData = updates => {
    for (const [path, value] of Object.entries(updates)) {
      const parts = path.split(".");
      let target = page.data;
      for (const part of parts.slice(0, -1)) target = target[part];
      target[parts.at(-1)] = value;
    }
  };
  return page;
}

test("partial receipts retain saved items and unresolved identities without inventing success", () => {
  const view = intake.intakeView({ input_revision: 2, processing_phase: "needs_input", save_state: "partial",
    saved_count: 1, unresolved_count: 1, remaining_count: 0, cancelled_count: 0,
    resolutions: [{ slot_id: "slot", name: "待核对", evidence: "直接来源", candidates: [{ id: "cn:a", name: "分与合", description: "整体与部分" }] }],
    commit_receipts: [{ commit_id: "commit", new_count: 1, reused_count: 0, items: [{ name: "数的分与合", points: ["拆分"] }] }] });
  assert.equal(view.label, "部分已保存");
  assert.equal(view.receipts[0].items[0].points[0], "拆分");
  assert.equal(view.resolutions.length, 1);
  assert.equal(intake.intakeView({ save_state: "saved", saved_count: 0, resolutions: [] }).label, "未保存学习内容");
});

test("private supplement identities use concrete objects and boundaries without generated public claims", () => {
  assert.deepEqual(intake.privateIdentity("hanzi", "清", "", ""), { character: "清" });
  assert.deepEqual(intake.privateIdentity("word", "Apple", "公司", ""), { lemma: "Apple", sense: "公司" });
  assert.deepEqual(intake.privateIdentity("math", "天平关系", "", "等量关系"), { method_code: "parent-math", boundary: "天平关系：等量关系" });
});

test("manual entry creates only the manual endpoint and requires an explicit single-character type", async () => {
  const calls = [];
  const page = controller({ newIdempotencyKey: () => "manual-key", async request(path, options) {
    calls.push({ path, options });
    if (!options) return [{ id: "chinese", name: "语文", kind: "learning" }];
    return { id: "new-sid", input_revision: 1, save_state: "needs_input", processing_phase: "needs_input",
      unresolved_count: 1, resolutions: [{ slot_id: "slot" }], commit_receipts: [] };
  } });
  await page.initManualIntake({ child: "kid", date: "2026-12-12" });
  page.data.intakeText = "清";
  page.data.intakeTextKind = 1;
  page.data.id = "";
  await page.intakeSaveManual();
  assert.equal(calls.length, 2);
  assert.equal(calls[1].path, "/submissions/manual-learning");
  assert.equal(calls[1].options.data.kind, "hanzi");
  assert.equal(calls[1].options.data.occurred_at, "2026-12-12T12:00:00+08:00");
  assert.equal(page.data.intakeView.label, "需要补充归属");
  assert.equal(page.data.intakeView.saved, 0);
  assert.equal(page.data.intakeManual, false);
});

test("recoverable save failure preserves the form and reuses its idempotency key", async () => {
  const calls = [];
  let counter = 0;
  const page = controller({ newIdempotencyKey: () => `key-${++counter}`, async request(path, options) {
    calls.push({ path, options }); throw new Error("网络断开");
  } });
  Object.assign(page.data, { intakeManual: true, intakeChild: "kid", intakeDate: "2026-12-12",
    intakeText: "学习了6的分与合", intakeSubjects: [{ id: "math", name: "数学" }], intakeSubjectIndex: 0 });
  await page.intakeSaveManual();
  await page.intakeSaveManual();
  assert.equal(calls[0].options.idempotencyKey, calls[1].options.idempotencyKey);
  assert.equal(page.data.intakeText, "学习了6的分与合");
  assert.equal(page.data.intakeError, "网络断开");
  page.data.intakeText = "学习了7的分与合";
  await page.intakeSaveManual();
  assert.notEqual(calls[2].options.idempotencyKey, calls[0].options.idempotencyKey);
});

test("double taps are blocked and a completed save resumes truthfully after hiding", async () => {
  let finish, calls = 0;
  const page = controller({ newIdempotencyKey: () => "key", request() {
    calls++; return new Promise(resolve => { finish = resolve; });
  } });
  const first = page.intakePost("/submissions/manual-learning", { input_text: "学习内容" });
  assert.equal(await page.intakePost("/submissions/manual-learning", {}), null);
  page.hidden = true; page.loadRequest++;
  finish({ id: "new", input_revision: 1, save_state: "saved", saved_count: 1, processing_phase: "saved" });
  assert.equal(await first, null);
  page.hidden = false;
  assert.equal(page.resumeIntake(), true);
  assert.equal(calls, 1);
  assert.equal(page.data.id, "new");
  assert.equal(page.data.intakeBusy, false);
  assert.equal(page.data.intakeView.label, "学习已保存");
});

test("a family permission failure clears private results and blocks further writes", async () => {
  let calls = 0;
  const page = controller({ newIdempotencyKey: () => "key", async request() {
    calls++; throw Object.assign(new Error("没有权限"), { statusCode: 403 });
  } });
  Object.assign(page.data, { submission: { input_text: "私有内容" }, intakeText: "私有内容", intakeView: {} });
  await page.intakePost("/submissions/sid/save-retry", {});
  assert.equal(page.data.submission, null);
  assert.equal(page.data.intakeText, "");
  assert.equal(page.data.intakeView, null);
  await page.intakePost("/submissions/sid/save-retry", {});
  assert.equal(calls, 1);
});
