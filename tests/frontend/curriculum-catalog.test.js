const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");

const tap = id => ({ currentTarget: { dataset: { id } } });
const option = { option_id: "a".repeat(64), label: "人教版", subject: "数学",
  edition_name: "人教版", explicit_revision: null, starting_grade: null,
  available_volumes: ["上册", "下册"], source_edition_ids: ["book-upper", "book-lower"] };
const prefs = { revision: 4, items: [], total_count: 0,
  academic_context: { school_year: 2026, term: "上学期", default_volume: "上册", as_of: "2026-12-12" },
  effective_items: [] };
const catalog = { source: "kebiao", source_revision: "catalog-2025", status: "ok", total_count: 1, items: [option] };
function fixture(request) {
  const loaded = loadPage("pages/settings/index.js", request);
  loaded.page.setData({ loading: false, childId: "child", canWrite: true,
    children: [{ id: "child", name: "孩子", grade: "一年级" }],
    subjects: [{ id: "math", name: "数学", kind: "learning", active: true }] });
  return loaded;
}

test("textbook picker reads kebiao options for just the selected active subject", async () => {
  const reads = [];
  const { page } = fixture(async path => {
    reads.push(path);
    return path.includes("curriculum-options?") ? catalog : prefs;
  });
  await page.openCurriculum(tap("math"));
  assert.deepEqual(reads.sort(), ["/children/child/curriculum-options?subject_id=math", "/children/child/curriculum-preferences"].sort());
  assert.equal(page.data.curriculumOptions.length, 1);
  assert.equal(page.data.curriculumOptions[0].option_id, option.option_id);
  assert.equal(page.data.curriculumAcademic.term, "上学期");
  page.closeCurriculum();
  await page.openCurriculum(tap("not-active"));
  assert.equal(reads.length, 2);
});

test("catalog save sends the server option identity and keeps its retry key", async () => {
  const writes = [];
  const { page } = fixture(async (path, options = {}) => {
    if (!options.method) return path.includes("curriculum-options?") ? catalog : prefs;
    writes.push(options);
    if (writes.length === 1) throw new Error("连接失败");
    return { ...prefs, revision: 5, items: [{ subject_id: "math", publisher: "人教版" }] };
  });
  await page.openCurriculum(tap("math"));
  page.chooseCurriculum({ detail: { value: "0" } });
  await page.saveCurriculum();
  assert.match(page.data.curriculumError, /连接失败/);
  await page.saveCurriculum();
  assert.equal(writes.length, 2);
  assert.equal(writes[0].idempotencyKey, writes[1].idempotencyKey);
  assert.deepEqual(JSON.parse(JSON.stringify(writes[0].data)), {
    subject_id: "math", expected_revision: 4,
    catalog_option_id: option.option_id, catalog_revision: "catalog-2025"
  });
  assert.equal(page.data.curriculumOpen, false);
});

test("unavailable catalog never manufactures a version or enables a save", async () => {
  let writes = 0;
  const { page } = fixture(async (path, options = {}) => {
    if (options.method) { writes++; return prefs; }
    if (path.includes("curriculum-options?")) throw new Error("教材目录暂时不可用");
    return prefs;
  });
  await page.openCurriculum(tap("math"));
  assert.match(page.data.curriculumError, /不可用/);
  await page.saveCurriculum();
  assert.equal(writes, 0);
  assert.equal(page.data.curriculumOptions.length, 0);
});

test("late catalog data cannot enter another family's textbook sheet", async () => {
  let resolveCatalog;
  const { page, app } = fixture(path => path.includes("curriculum-options?")
    ? new Promise(resolve => { resolveCatalog = resolve; }) : Promise.resolve(prefs));
  const opening = page.openCurriculum(tap("math"));
  await Promise.resolve();
  app.globalData.familyId = "other";
  if (resolveCatalog) resolveCatalog(catalog);
  await opening;
  assert.ok(!page.data.curriculumOptions?.length);
});
