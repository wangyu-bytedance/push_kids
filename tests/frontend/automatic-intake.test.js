const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");

function fixture(options = {}) {
  let view = options.receipt;
  const writes = [];
  const toasts = [];
  const env = loadPage("pages/records/index.js", async (url, command) => {
    if (url === "/children") return [{ id: "child", name: "模拟档案", active: true }];
    if (url.endsWith("/learning-intake")) return options.legacy ? {} :
      { automatic_intake_enabled: true, manual_learning: true, latest_submission_id: view?.id };
    if (url === "/submissions") {
      writes.push(command);
      if (options.submit) return options.submit(command);
      view = { id: "entry", child_id: "child", input_revision: 1, save_state: "processing", state: "queued" };
      return view;
    }
    if (url === "/submissions/entry") return options.fetch ? options.fetch() : view;
    return {};
  }, { wx: { showToast({ title }) { toasts.push(title); } } });
  env.page.onLoad();
  return { ...env, writes, toasts };
}

test("only the explicit enabled CTA authorizes the batch and success requires evidence", async () => {
  const { page, writes, toasts } = fixture();
  await page.load();
  await page.save();
  assert.equal(writes.length, 0);
  page.setData({ text: "学习分与合", hasText: true });
  await page.save();
  assert.equal(writes.length, 1);
  assert.equal(writes[0].data.save_mode, "auto");
  assert.equal(writes[0].data.save_intent, true);
  assert.equal(writes[0].data.input_revision, 1);
  assert.ok(!toasts.some(text => text.includes("已保存")));
  assert.match(page.data.resultTitle, /识别/);
});

test("old servers still require confirmation and viewers cannot post", async () => {
  const { page, writes } = fixture({ legacy: true });
  await page.load();
  page.setData({ text: "未核对", hasText: true, canWrite: false });
  await page.save();
  assert.equal(writes.length, 0);
  page.setData({ canWrite: true });
  await page.save();
  assert.equal(writes[0].data.save_intent, undefined);
  assert.doesNotMatch(page.data.resultTitle || "", /已保存/);
});

test("restores scoped partial receipts and discards obsolete child responses", async () => {
  const receipt = { id: "entry", child_id: "child", save_state: "partial", input_revision: 1, saved_count: 2,
    commit_receipts: [{ commit_id: "commit" }], unresolved_count: 1, remaining_count: 0 };
  const { page } = fixture({ receipt });
  await page.load();
  assert.match(page.data.resultTitle, /已保存.*2.*1.*待补充/);
  let resolve;
  const late = fixture({ receipt, fetch: () => new Promise(done => { resolve = done; }) });
  const pending = late.page.load();
  await new Promise(done => setImmediate(done));
  late.app.globalData.selectedChildId = "other";
  if (resolve) resolve(receipt);
  await pending;
  assert.equal(late.page.data.submittedId, "");
});

test("timeout keeps the form and its idempotency key", async () => {
  const { page, writes } = fixture({ submit: async () => { throw new Error("超时"); } });
  await page.load();
  page.setData({ text: "6的分与合", hasText: true });
  await page.save();
  await page.save();
  assert.equal(writes.length, 2);
  assert.equal(page.data.text, "6的分与合");
  assert.equal(writes[0].idempotencyKey, writes[1].idempotencyKey);
});
