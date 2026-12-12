const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");

const event = (id = "math") => ({ currentTarget: { dataset: { id } } });
const plain = (value) => JSON.parse(JSON.stringify(value));
function fixture(request, options = {}) {
  const loaded = loadPage("pages/settings/index.js", request, options);
  Object.assign(loaded.page.data, { loading: false, childId: "child", canWrite: true,
    children: [{ id: "child", name: "孩子", grade: "一年级" }],
    subjects: [{ id: "math", name: "数学", kind: "learning", active: true }] });
  return loaded;
}

test("curriculum cancel/read-only never writes and unverified values are not catalog claims", async () => {
  const calls = [];
  const { page } = fixture(async (path, options = {}) => {
    calls.push({ path, options });
    return { revision: 0, items: [], total_count: 0 };
  });
  await page.openCurriculum(event());
  assert.equal(page.data.curriculumOpen, true);
  assert.equal(page.data.curriculumRevision, 0);
  assert.equal(page.data.curriculumFields.find((field) => field.key === "volume").value, "");
  page.closeCurriculum();
  assert.equal(page.data.curriculumOpen, false);
  page.data.canWrite = false;
  await page.openCurriculum(event());
  await page.saveCurriculum();
  assert.equal(calls.length, 2);
  assert.ok(calls.every(({ options }) => !options.method));
});

test("curriculum saves versioned subject fields and retains a retry key after network failure", async () => {
  const calls = [];
  let fail = true;
  const { page } = fixture(async (path, options = {}) => {
    calls.push({ path, options });
    if (!options.method) return { revision: 3, items: [{ subject_id: "math", publisher: "已有教材", edition: "2024" }] };
    if (fail) { fail = false; throw new Error("连接失败"); }
    return { revision: 4, items: [] };
  });
  await page.openCurriculum(event());
  page.setCurriculumField({ currentTarget: { dataset: { key: "publisher" } }, detail: { value: " 其他教材 " } });
  page.setCurriculumField({ currentTarget: { dataset: { key: "edition" } }, detail: { value: "" } });
  await page.saveCurriculum();
  assert.equal(page.data.curriculumOpen, true);
  assert.match(page.data.curriculumError, /连接失败/);
  await page.saveCurriculum();
  const writes = calls.filter(({ options }) => options.method);
  assert.equal(writes.length, 2);
  assert.equal(writes[0].options.idempotencyKey, writes[1].options.idempotencyKey);
  assert.equal(writes[0].options.data.subject_id, "math");
  assert.equal(writes[0].options.data.expected_revision, 3);
  assert.equal(writes[0].options.data.publisher, "其他教材");
  assert.equal(writes[0].options.data.edition, null);
  assert.equal(page.data.curriculumOpen, false);
});

test("curriculum conflict preserves edits and requires reading the current revision before retry", async () => {
  const calls = [];
  let revision = 1;
  let failed = false;
  const { page } = fixture(async (path, options = {}) => {
    calls.push(options);
    if (!options.method) return { revision, items: [{ subject_id: "math", publisher: "家人更新的教材" }] };
    if (!failed) { failed = true; revision = 2; throw Object.assign(new Error("配置已更新"), { statusCode: 409 }); }
    return { revision: 3, items: [] };
  });
  await page.openCurriculum(event());
  page.setCurriculumField({ currentTarget: { dataset: { key: "publisher" } }, detail: { value: "我的草稿" } });
  await page.saveCurriculum();
  assert.equal(page.data.curriculumConflict, true);
  await page.saveCurriculum();
  assert.equal(calls.filter((options) => options.method).length, 1);
  await page.reloadCurriculum();
  assert.equal(page.data.curriculumRevision, 2);
  assert.equal(page.data.curriculumFields.find((field) => field.key === "publisher").value, "我的草稿");
  assert.match(page.data.curriculumLatest, /家人更新的教材/);
  await page.saveCurriculum();
  assert.equal(calls.at(-1).data.expected_revision, 2);
});

test("curriculum ignores responses after family or child changes and unload", async () => {
  for (const invalidate of [({ page }) => { page.data.childId = "other"; },
    ({ app }) => { app.globalData.familyId = "other"; }, ({ page }) => page.onHide()]) {
    let resolve;
    const loaded = fixture(() => new Promise((done) => { resolve = done; }));
    const before = plain(loaded.page.data.curriculumFields || []);
    const opened = loaded.page.openCurriculum(event());
    invalidate(loaded);
    resolve({ revision: 8, items: [{ subject_id: "math", publisher: "迟到资料" }] });
    await opened;
    assert.equal(loaded.page.data.curriculumRevision, 0);
    assert.ok(!loaded.page.data.curriculumFields.some((field) => field.value === "迟到资料"));
    assert.ok(before.length === 0 || before.length === loaded.page.data.curriculumFields.length);
  }
});
