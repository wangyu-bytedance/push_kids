const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");

const event = (id = "math") => ({ currentTarget: { dataset: { id } } });
const pick = index => ({ detail: { value: String(index) } });
const option = { option_id: "a".repeat(64), label: "人教版", edition_name: "人教版",
  explicit_revision: null, starting_grade: null };
const catalog = { source: "kebiao", source_revision: "books-1", status: "ok", items: [option] };
const academic = { school_year: 2026, term: "上学期", default_volume: "上册" };
const prefs = { revision: 3, items: [], academic_context: academic, effective_items: [] };
const plain = value => JSON.parse(JSON.stringify(value));
function fixture(request, options = {}) {
  const loaded = loadPage("pages/settings/index.js", request, options);
  Object.assign(loaded.page.data, { loading: false, childId: "child", canWrite: true,
    children: [{ id: "child", name: "孩子", grade: "一年级" }],
    baseLearning: [{ name: "数学", selected: true, subject: { id: "math" } }],
    subjects: [{ id: "math", name: "数学", kind: "learning", active: true }] });
  return loaded;
}
const read = (path, result = prefs, options = catalog) => path.includes("curriculum-options?") ? options : result;

test("cancel and viewer paths never write; an unconfigured subject has no default selection", async () => {
  const calls = [];
  const { page, app } = fixture(async (path, options = {}) => {
    calls.push(options); return read(path);
  });
  await page.openCurriculum(event());
  assert.equal(page.data.curriculumSelected, -1);
  await page.saveCurriculum();
  page.chooseCurriculum(pick(0));
  page.closeCurriculum();
  assert.equal(page.data.curriculumOpen, false);
  app.globalData.currentMember = { role: "viewer" };
  page.data.canWrite = false;
  await page.openCurriculum(event());
  page.chooseCurriculum(pick(0));
  await page.saveCurriculum();
  assert.equal(calls.length, 4);
  assert.ok(calls.every(item => !item.method));
});

test("saved exact version is selected; different revision or English starting grade remains distinct", async () => {
  const options = { ...catalog, items: [option,
    { ...option, option_id: "b", label: "人教版 · 2024 · 三年级起点", explicit_revision: "2024", starting_grade: "三年级" },
    { ...option, option_id: "c", label: "人教版 · 2024 · 一年级起点", explicit_revision: "2024", starting_grade: "一年级" }] };
  const saved = { ...prefs, items: [{ subject_id: "math", publisher: "人教版", edition: "2024", starting_grade: "一年级" }] };
  const { page } = fixture(async path => read(path, saved, options));
  await page.openCurriculum(event());
  assert.equal(page.data.curriculumSelected, 2);
  assert.equal(page.data.curriculumLegacy, false);
  assert.equal(page.data.curriculumOptions.length, 3);
});

test("source failure keeps every saved legacy field and cannot save or manufacture an option", async () => {
  let writes = 0;
  const saved = { ...prefs, items: [{ subject_id: "math", publisher: "自编教材", edition: "旧版",
    starting_grade: "三年级", grade: "四年级", volume: "旧册", term: "旧学期" }] };
  const { page } = fixture(async (path, options = {}) => {
    if (options.method) writes++;
    if (path.includes("curriculum-options?")) throw new Error("目录暂时不可用");
    return saved;
  });
  await page.openCurriculum(event());
  assert.equal(page.data.curriculumSaved, "自编教材 · 旧版 · 三年级 · 四年级 · 旧册 · 旧学期");
  assert.equal(page.data.curriculumLegacy, true);
  assert.equal(page.data.curriculumCatalogReady, false);
  assert.equal(page.data.curriculumSelected, -1);
  page.chooseCurriculum(pick(0));
  await page.saveCurriculum();
  assert.equal(writes, 0);
  assert.match(page.data.curriculumError, /不可用/);
});

test("network retry keeps identical credentials and key; changing the draft gets a new key", async () => {
  const writes = [];
  let key = 0;
  const { page } = fixture(async (path, options = {}) => {
    if (!options.method) return read(path);
    writes.push(options); throw new Error("连接失败");
  }, { api: { newIdempotencyKey: () => `key-${++key}` } });
  await page.openCurriculum(event());
  page.chooseCurriculum(pick(0));
  await page.saveCurriculum();
  await page.saveCurriculum();
  assert.equal(writes[0].idempotencyKey, writes[1].idempotencyKey);
  assert.deepEqual(plain(writes[0].data), { subject_id: "math", expected_revision: 3,
    catalog_option_id: option.option_id, catalog_revision: "books-1" });
  page.chooseCurriculum(pick(0));
  await page.saveCurriculum();
  assert.notEqual(writes[1].idempotencyKey, writes[2].idempotencyKey);
});

test("conflict retains the draft, blocks writes, then requires refreshed revision before retry", async () => {
  const writes = [];
  let revision = 1;
  const { page } = fixture(async (path, options = {}) => {
    if (!options.method) return read(path, { ...prefs, revision, items: [{ subject_id: "math", publisher: "家人更新的教材" }] });
    writes.push(options);
    if (writes.length === 1) { revision = 2; throw Object.assign(new Error("配置已更新"), { statusCode: 409 }); }
    return { ...prefs, revision: 3 };
  });
  await page.openCurriculum(event());
  page.chooseCurriculum(pick(0));
  await page.saveCurriculum();
  assert.equal(page.data.curriculumConflict, true);
  assert.equal(page.data.curriculumDraftLabel, "人教版");
  await page.saveCurriculum();
  assert.equal(writes.length, 1);
  await page.reloadCurriculum();
  assert.equal(page.data.curriculumRevision, 2);
  assert.equal(page.data.curriculumSelected, 0);
  assert.match(page.data.curriculumSaved, /家人更新/);
  await page.saveCurriculum();
  assert.equal(writes[1].data.expected_revision, 2);
  assert.equal(page.data.curriculumOpen, false);
});

test("an expired option remains visible as draft but must be selected again from the new source", async () => {
  let options = catalog, writes = 0;
  const { page } = fixture(async (path, request = {}) => {
    if (request.method) { writes++; throw Object.assign(new Error("目录已更新"), { statusCode: 409 }); }
    return read(path, prefs, options);
  });
  await page.openCurriculum(event()); page.chooseCurriculum(pick(0)); await page.saveCurriculum();
  options = { ...catalog, source_revision: "books-2", items: [{ ...option, option_id: "new" }] };
  await page.reloadCurriculum();
  assert.equal(page.data.curriculumSelected, -1);
  assert.equal(page.data.curriculumDraftLabel, "人教版");
  assert.match(page.data.curriculumNotice, /失效/);
  await page.saveCurriculum();
  assert.equal(writes, 1);
});

test("empty, unsupported, pending grade and malformed catalogues do not permit writes", async () => {
  for (const options of [{ ...catalog, items: [] }, { ...catalog, status: "unsupported", items: [] },
    { ...catalog, status: "grade_pending", items: [] }, { ...catalog, items: Array(101).fill(option) },
    { ...catalog, items: null }, { ...catalog, source_revision: null }]) {
    let writes = 0;
    const { page } = fixture(async (path, request = {}) => {
      if (request.method) writes++;
      return read(path, prefs, options);
    });
    await page.openCurriculum(event()); page.chooseCurriculum(pick(0)); await page.saveCurriculum();
    assert.equal(writes, 0);
  }
});

test("late catalogue and preference reads are ignored after family, member, child, subject or hide changes", async () => {
  const invalidations = [({ page }) => { page.data.childId = "other"; },
    ({ app }) => { app.globalData.familyId = "other"; },
    ({ app }) => { app.globalData.currentMember = { id: "other", role: "manager" }; },
    ({ page }) => page.resetCurriculum(), ({ page }) => page.onHide()];
  for (const pending of ["curriculum-options?", "curriculum-preferences"]) {
    for (const invalidate of invalidations) {
      let resolve;
      const loaded = fixture(path => path.includes(pending)
        ? new Promise(done => { resolve = done; }) : Promise.resolve(read(path)));
      const opening = loaded.page.openCurriculum(event());
      await new Promise(setImmediate);
      invalidate(loaded);
      resolve(pending.includes("options") ? catalog : { ...prefs, revision: 99 });
      await opening;
      assert.equal(loaded.page.data.curriculumRevision, 0);
      assert.equal(loaded.page.data.curriculumOptions.length, 0);
    }
  }
});

test("a loaded sheet cannot send its draft after identity or child changes", async () => {
  for (const invalidate of [({ page }) => { page.data.childId = "other"; },
    ({ app }) => { app.globalData.familyId = "other"; },
    ({ app }) => { app.globalData.currentMember = { id: "other" }; }]) {
    let writes = 0;
    const loaded = fixture(async (path, request = {}) => { if (request.method) writes++; return read(path); });
    await loaded.page.openCurriculum(event()); loaded.page.chooseCurriculum(pick(0));
    invalidate(loaded); await loaded.page.saveCurriculum();
    assert.equal(writes, 0);
  }
});

test("saving blocks duplicate submission and closing; a late success never updates another child", async () => {
  let resolve, writes = 0, toasts = 0;
  const { page } = fixture((path, options = {}) => {
    if (!options.method) return Promise.resolve(read(path));
    writes++; return new Promise(done => { resolve = done; });
  }, { wx: { showToast() { toasts++; } } });
  await page.openCurriculum(event()); page.chooseCurriculum(pick(0));
  const saving = page.saveCurriculum();
  page.closeCurriculum(); await page.saveCurriculum();
  assert.equal(page.data.curriculumOpen, true); assert.equal(writes, 1);
  page.data.childId = "other";
  resolve({ ...prefs, revision: 99 }); await saving;
  assert.equal(page.data.curriculumRevision, 3); assert.equal(toasts, 0);
});

test("summary consumes server term and reliable volume, never the old stored term or default-volume candidate", async () => {
  const { page } = fixture(async path => {
    assert.equal(path, "/children/child/curriculum-preferences");
    return { ...prefs, items: [{ subject_id: "math", publisher: "长教材版本", term: "旧学期", volume: "旧册" }],
      academic_context: { ...academic, term: "下学期", default_volume: "下册" },
      effective_items: [{ subject_id: "math", volume: "全一册", status: "ready" }] };
  });
  await page.loadCurriculumSummary();
  assert.equal(page.data.baseLearning[0].curriculumSummary, "长教材版本 · 下学期 · 全一册");
  page.applyCurriculum({ ...prefs, items: [{ subject_id: "math", publisher: "长教材版本" }],
    effective_items: [{ subject_id: "math", volume: null, status: "needs_review" }] });
  assert.match(page.data.baseLearning[0].curriculumSummary, /当前册待核对/);
  assert.ok(!page.data.baseLearning[0].curriculumSummary.includes("上册"));
});

test("summary read failure retains the saved row and retry recovers without catalogue requests", async () => {
  let fail = true;
  const { page } = fixture(async path => {
    assert.ok(!path.includes("curriculum-options"));
    if (fail) throw new Error("配置读取失败");
    return prefs;
  });
  page.data.baseLearning[0].curriculumSummary = "人教版 · 上学期 · 当前册待核对";
  await page.loadCurriculumSummary();
  assert.match(page.data.curriculumSummaryError, /失败/);
  assert.match(page.data.baseLearning[0].curriculumSummary, /人教版/);
  fail = false; await page.loadCurriculumSummary();
  assert.equal(page.data.curriculumSummaryError, "");
  assert.equal(page.data.baseLearning[0].curriculumSummary, "未设置教材 · 上学期");
});

test("new summary wins over an older same-scope response and ignores a family switch", async () => {
  const responses = [];
  const { page, app } = fixture(() => new Promise(resolve => responses.push(resolve)));
  const older = page.loadCurriculumSummary(), newer = page.loadCurriculumSummary();
  responses[1]({ ...prefs, academic_context: { ...academic, term: "下学期" } }); await newer;
  responses[0](prefs); await older;
  assert.equal(page.data.curriculumAcademic.term, "下学期");
  const stale = page.loadCurriculumSummary(); app.globalData.familyId = "other";
  responses[2](prefs); await stale;
  assert.equal(page.data.curriculumAcademic.term, "下学期");
});

test("Shanghai midnight and foreground refresh read server context; hide removes the timer", async () => {
  let now = Date.parse("2027-01-31T15:59:59Z"), reads = 0;
  class Clock extends Date { static now() { return now; } }
  const { page, timers } = fixture(async () => { reads++; return prefs; }, { Date: Clock });
  page.watchCurriculumDay();
  assert.equal(timers.size, 1);
  now = Date.parse("2027-01-31T16:00:01Z");
  const timer = [...timers][0]; timers.delete(timer); timer();
  await new Promise(setImmediate);
  assert.equal(reads, 1);
  // The fixture deliberately disagrees with the clock: frontend must display server policy.
  assert.equal(page.data.curriculumAcademic.term, "上学期");
  page.onHide(); assert.equal(timers.size, 0);
  page.load = async () => { await page.loadCurriculumSummary(); };
  await page.onShow();
  assert.equal(reads, 2); assert.equal(timers.size, 1);
  page.onUnload(); assert.equal(timers.size, 0);
});

test("sheet visibility hides the settings Tab and closing restores the originating row", async () => {
  const bar = [], scroll = [];
  const { page } = fixture(async path => read(path), { wx: { pageScrollTo(value) { scroll.push(value); } } });
  page.getTabBar = () => ({ setData(value) { bar.push(value); } });
  await page.openCurriculum(event());
  assert.equal(bar.at(-1).themePickerVisible, true);
  page.openSubjectManager({ currentTarget: { dataset: { kind: "base", index: 0 } } });
  assert.equal(page.data.showSubjectManager, false);
  page.closeCurriculum(); assert.equal(bar.at(-1).themePickerVisible, false);
  assert.equal(scroll.at(-1).selector, "#curriculum-entry-math");
  page.openSubjectManager({ currentTarget: { dataset: { kind: "base", index: 0 } } });
  assert.equal(bar.at(-1).themePickerVisible, true);
  page.closeSubjectManager(); assert.equal(bar.at(-1).themePickerVisible, false);
  assert.equal(scroll.at(-1).selector, "#subject-base-0");
});

test("the settings load survives preference failure and restores its known saved row on later reloads", async () => {
  let fail = false;
  const paths = [];
  const { page } = fixture(async path => {
    paths.push(path);
    if (path.startsWith("/children?")) return [{ id: "child", name: "孩子", grade: "一年级" }];
    if (path.endsWith("/subjects")) return [{ id: "math", name: "数学", kind: "learning", active: true }];
    if (path.endsWith("/curriculum-preferences")) {
      if (fail) throw new Error("教材读取失败");
      return { ...prefs, items: [{ subject_id: "math", publisher: "已保存版本" }] };
    }
    return { items: [] };
  });
  await page.load(); assert.match(page.data.baseLearning[0].curriculumSummary, /已保存版本/);
  fail = true; await page.load();
  assert.equal(page.data.loading, false); assert.equal(page.data.error, "");
  assert.equal(page.data.subjects.length, 1);
  assert.match(page.data.curriculumSummaryError, /读取失败/);
  assert.match(page.data.baseLearning[0].curriculumSummary, /已保存版本/);
  assert.equal(paths.filter(path => path.includes("curriculum-preferences")).length, 2);
  assert.ok(paths.every(path => !path.includes("curriculum-options")));
  await page.openCurriculum(event());
  assert.equal(page.data.curriculumLoaded, false);
  assert.match(page.data.curriculumSaved, /已保存版本/);
});

test("cached saved values and term never cross family or member scope", async () => {
  for (const invalidate of [app => { app.globalData.familyId = "other"; },
    app => { app.globalData.currentMember = { id: "other" }; }]) {
    const { page, app } = fixture(async () => { throw new Error("读取失败"); });
    page.applyCurriculum({ ...prefs, items: [{ subject_id: "math", publisher: "原家庭版本" }] });
    invalidate(app); await page.openCurriculum(event());
    assert.equal(page.data.curriculumSaved, "");
    assert.equal(page.data.curriculumAcademic, null);
  }
});

test("subject confirmation and late write response cannot mutate another family or downgraded membership", async () => {
  for (const invalidate of [app => { app.globalData.familyId = "other"; },
    app => { app.globalData.currentMember = { role: "viewer" }; },
    app => { app.globalData.currentMember = { id: "other", role: "manager" }; }]) {
    let modal, writes = 0, loads = 0;
    const { page, app } = fixture(async () => { writes++; return {}; },
      { wx: { showModal(value) { modal = value; } } });
    page.load = async () => { loads++; };
    page.openSubjectManager({ currentTarget: { dataset: { kind: "base", index: 0 } } });
    page.changeManagedSubject(); invalidate(app);
    await modal.success({ confirm: true });
    assert.equal(writes, 0); assert.equal(loads, 0);
  }
  let resolve, loads = 0;
  const { page, app } = fixture(() => new Promise(done => { resolve = done; }));
  page.load = async () => { loads++; };
  page.openSubjectManager({ currentTarget: { dataset: { kind: "base", index: 0 } } });
  const saving = page.saveManagedSubject(page.subjectGeneration, page.data.managedSubject);
  app.globalData.familyId = "other"; resolve({}); await saving;
  assert.equal(loads, 0);
});
