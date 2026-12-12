const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");

const event = (dataset, value) => ({ currentTarget: { dataset }, detail: { value } });
const material = { id: "material", knowledge_index: 1, review_id: null, knowledge_id: "knowledge", name: "名词复数", subject_name: "英语", revision: 2, edit_version: 1, status: "ready",
  rules: [{ id: "rule", text: "辅音字母加 y 改为 -ies" }],
  exam_points: [{ id: "point", label: "判断何时改为 -ies", rule: "先找 y 前的字母", example: "", rule_ids: ["rule"] }] };
const question = { id: "q1", exam_point_id: "point", exam_point_label: "判断何时改为 -ies", prompt: "Write the plural of city.", answer: "cities", explanation: "y 前是辅音字母。" };

test("draft material follows its original point after removal and edits use a revisioned separate PATCH", async () => {
  const writes = [];
  const { page } = loadPage("pages/submission/confirm.js", async (path, options) => {
    if (path.endsWith("/subjects")) return [{ id: "en", name: "英语", kind: "learning" }, { id: "math", name: "数学", kind: "learning" }];
    if (path.endsWith("/review-materials")) return { items: [material] };
    if (options?.method === "PATCH") {
      writes.push({ path, body: JSON.parse(JSON.stringify(options.data)) });
      return { ...material, ...options.data, revision: writes.length + 2, edit_version: writes.length + 1, status: "queued" };
    }
    if (path.endsWith("/confirm")) { writes.push({ path, body: JSON.parse(JSON.stringify(options.data)) }); return; }
    return { id: "submission", child_id: "child", state: "pending_confirmation", review_materials_enabled: true,
      proposal: { summary: "今天练习名词复数", subject_name: "英语", knowledge_points: [{ name: "问候" }, { name: "名词复数" }] } };
  });
  page.data.id = "submission";
  await page.load();
  assert.equal(page.data.proposal.knowledge_points[1].reviewMaterial?.id, "material");
  page.removePoint(event({ index: 0 }));
  assert.equal(page.data.proposal.knowledge_points[0].reviewMaterial?.id, "material");
  page.openMaterialEditor(event({ id: "material", group: "rules" }));
  page.editMaterialText(event({ group: "rules", index: 0, field: "text" }, "辅音字母 + y：改为 -ies"));
  await page.saveMaterialEdit();
  assert.deepEqual(writes[0], { path: "/submissions/submission/review-materials/material", body: {
    revision: 2, rules: [{ id: "rule", text: "辅音字母 + y：改为 -ies" }], exam_points: material.exam_points } });
  assert.equal(page.data.proposal.knowledge_points[0].reviewMaterial.status, "queued");
  page.setPoint(event({ index: 0, field: "name" }, "名词变复数"));
  await page.movePointSubject(event({ index: 0 }, 1));
  assert.equal(page.data.proposal.knowledge_points[0].reviewMaterial?.id, "material");
  page.openMaterialEditor(event({ id: "material", group: "rules" }));
  page.removeMaterialRow(event({ group: "rules", index: 0 }));
  await page.saveMaterialEdit();
  assert.deepEqual(writes[1].body, { revision: 3, rules: [], exam_points: [] });
  page.addPoint();
  page.setPoint(event({ index: 1, field: "name" }, "家长补记的知识点"));
  await page.confirmDraft();
  assert.equal(writes[2].path, "/submissions/submission/confirm");
  assert.equal(writes[2].body.proposal.knowledge_points[0].name, "名词变复数");
  assert.equal(writes[2].body.proposal.knowledge_points[0].subject_name, "数学");
  assert.equal(writes[2].body.proposal.knowledge_points[0].review_material_id, "material");
  assert.equal(writes[2].body.proposal.knowledge_points[0].review_material_edit_version, 3);
  assert.equal("review_material_id" in writes[2].body.proposal.knowledge_points[1], false);
  assert.equal("reviewMaterial" in writes[2].body.proposal.knowledge_points[0], false);
});

test("a newer material edit on another device reloads material versions without losing local draft edits", async () => {
  const writes = [];
  let editVersion = 1;
  const { page } = loadPage("pages/submission/confirm.js", async (path, options) => {
    if (path.endsWith("/subjects")) return [{ id: "en", name: "英语", kind: "learning" }];
    if (path.endsWith("/review-materials")) return { items: [
      { ...material, knowledge_index: 0, edit_version: editVersion },
      { ...material, knowledge_index: null, id: "matched-material", review_id: "review", edit_version: editVersion }
    ] };
    if (path.endsWith("/confirm")) {
      writes.push(JSON.parse(JSON.stringify(options.data.proposal)));
      if (writes.length === 1) {
        editVersion = 2;
        throw Object.assign(new Error("要点或考点已更新，请核对"), { statusCode: 409 });
      }
      return;
    }
    return { id: "submission", child_id: "child", state: "pending_confirmation", review_materials_enabled: true,
      proposal: { summary: "学习摘要", subject_name: "英语", knowledge_points: [{ name: "名词复数" }],
        todo_matches: [{ review_id: "review", knowledge_id: "known", knowledge_name: "名词辨认", subject_name: "英语", match_kind: "today_review" }] } };
  });
  page.data.id = "submission";
  await page.load();
  page.setPoint(event({ index: 0, field: "name" }, "家长改过的名称"));
  page.setProposal(event({ field: "summary" }, "家长改过的摘要"));
  await page.confirmDraft();
  assert.equal(writes.length, 1);
  assert.equal(writes[0].knowledge_points[0].review_material_edit_version, 1);
  assert.equal(writes[0].todo_matches[0].review_material_edit_version, 1);
  assert.match(page.data.saveError, /已更新/);
  assert.equal(page.data.saving, false);
  await page.confirmDraft();
  assert.equal(writes[1].summary, "家长改过的摘要");
  assert.equal(writes[1].knowledge_points[0].name, "家长改过的名称");
  assert.equal(writes[1].knowledge_points[0].review_material_edit_version, 2);
  assert.equal(writes[1].todo_matches[0].review_material_edit_version, 2);
});

test("confirmation waits for draft edit versions while question generation can remain queued", async () => {
  let signalStarted, finishRead;
  const started = new Promise((resolve) => { signalStarted = resolve; });
  const requests = [];
  const { page } = loadPage("pages/submission/confirm.js", async (path, options) => {
    if (path.endsWith("/subjects")) return [{ id: "en", name: "英语", kind: "learning" }];
    if (path.endsWith("/review-materials")) {
      signalStarted();
      return new Promise((resolve) => { finishRead = resolve; });
    }
    if (path.endsWith("/confirm")) { requests.push(options.data.proposal); return; }
    return { id: "submission", child_id: "child", state: "pending_confirmation",
      review_materials_enabled: true, proposal: { summary: "复习名词复数", subject_name: "英语",
        knowledge_points: [], todo_matches: [{ review_id: null, knowledge_id: "known",
          knowledge_name: "名词复数", subject_name: "英语", match_kind: "history_item" }] } };
  });
  page.data.id = "submission";
  const loading = page.load();
  await started;
  await page.confirmDraft();
  assert.equal(requests.length, 0);
  finishRead({ items: [{ ...material, id: "matched", knowledge_index: null, review_id: null,
    review_key: "knowledge:known", edit_version: 3, status: "queued" }] });
  await loading;
  assert.equal(page.data.proposal.todo_matches[0].reviewMaterial.id, "matched");
  await page.confirmDraft();
  assert.equal(requests.length, 1);
  assert.equal(requests[0].todo_matches[0].review_material_edit_version, 3);
});

test("suggested questions paginate without writing feedback; permission loss discards cached questions", async () => {
  const urls = [];
  const { page, app } = loadPage("pages/knowledge-questions/index.js", async (path, options) => {
    urls.push([path, options?.method]);
    return { name: material.name, subject_name: material.subject_name, status: "ready", retry_material_id: null,
      questions: path.includes("cursor=next") ? [question, { ...question, id: "q2" }] : [question],
      next_cursor: path.includes("cursor=next") ? null : "next" };
  }, { globalData: { familyId: "family", currentMember: { role: "viewer" } } });
  page.onLoad({ knowledgeId: "knowledge" });
  await page.onShow();
  page.toggleAnswer(event({ id: "q1" }));
  await page.loadMore();
  assert.deepEqual(Array.from(page.data.questions, (item) => item.id), ["q1", "q2"]);
  assert.equal(page.data.questions[0].expanded, true);
  assert.equal(page.data.readOnly, true);
  assert.ok(urls.every(([path, method]) => path.startsWith("/knowledge/knowledge/review-materials/questions?") && !method));
  app.globalData.familyId = "different";
  page.onFamilyScopeChanged();
  assert.equal(page.data.questions.length, 0);
  assert.equal(page.data.errorKind, "unavailable");
});

test("Today exposes independent confirmed content and opens suggestions without changing review feedback", () => {
  const { page: component } = loadPage("components/todo-card/index.js", async () => {});
  const item = { review_id: "review", knowledge_id: "knowledge", knowledge_name: material.name,
    review_material: { rules: [material.rules[0].text], exam_points: [] } };
  component.data.canWrite = true;
  component.data.reviewMaterialsEnabled = true;
  const actions = [];
  component.triggerEvent = (...args) => actions.push(args);
  component.methods.buildView.call(component, { items: [item] });
  assert.equal(component.data.view.items[0].observedPoints.length, 0);
  assert.equal(component.data.view.items[0].pointCount, null, "legacy material is not confirmed observed evidence");
  component.methods.openQuestions.call(component, event({ reviewId: "review" }));
  component.methods.sendFeedback.call(component, "review", "complete");
  assert.deepEqual(JSON.parse(JSON.stringify(actions)), [["questions", JSON.parse(JSON.stringify(component.data.view.items[0]))],
    ["feedback", { reviewId: "review", action: "complete" }]], "checking a suggestion must not send feedback");
});

test("confirmed older record displays backfilled content and opens the canonical knowledge ID", async () => {
  const routes = [];
  const { page } = loadPage("pages/record-detail/index.js", async (path) => {
    if (path.endsWith("/review-materials") || path.endsWith("/reviews")) return { items: [] };
    if (path.includes("/history/")) return { record: { subject_name: "英语", subject_kind: "learning" }, knowledge: [{ id: "canonical",
      name: material.name, review_material: { rules: [material.rules[0].text], exam_points: [material.exam_points[0].label] } }] };
    return { id: "submission", child_id: "child", state: "confirmed", review_materials_enabled: true };
  }, { wx: { navigateTo: ({ url }) => routes.push(url) } });
  page.data.id = "submission";
  await page.load();
  const row = page.data.detailView.knowledge[0];
  assert.equal(row.reviewMaterial.rules[0].text, material.rules[0].text);
  assert.equal(row.reviewMaterial.exam_points[0].label, material.exam_points[0].label);
  page.openMaterialQuestions(event({ knowledgeId: row.reviewMaterial.knowledge_id }));
  assert.deepEqual(routes, ["/pages/knowledge-questions/index?knowledgeId=canonical"]);
});

test("bank-mode Today keeps a zero-question entry and reads the valid plan without requesting generation", async () => {
  const requests = [], navigations = [];
  const { page } = loadPage("pages/today/index.js", async (path, options) => {
    requests.push([path, options?.method]);
    return { day: "2026-11-15", plan_id: "plan", state: "empty", question_count: 0 };
  }, { wx: { navigateTo: ({ url }) => navigations.push(url) } });
  const dashboard = { day: "2026-11-15", review_worksheet_enabled: true, review_materials_enabled: true,
    review_selection: { plan_id: "plan", planned_count: 0, selected_count: 0 } };
  page.loadGeneration = 1;
  page.setData({ dashboard, childId: "child", canWrite: true });
  page.loadWorksheet(dashboard, "child", 1);
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(page.data.worksheetEntryVisible, true);
  assert.equal(page.data.worksheetEntryStatus, "0 道题");
  assert.deepEqual(requests, [["/children/child/review-worksheets/today?day=2026-11-15&plan_id=plan&include_questions=false", undefined]]);
  page.openWorksheet();
  assert.deepEqual(navigations, ["/pages/review-worksheet/index?childId=child&day=2026-11-15&planId=plan&bank=1"]);
});

test("suggested question retry is deduplicated, resumes bounded polling, and honors server read-only status", async () => {
  let retryDone, retries = 0;
  let jobStatus = "failed";
  let archived = false;
  const { page, timers } = loadPage("pages/knowledge-questions/index.js", async (path, options) => {
    if (options?.method === "POST") {
      assert.equal(path, "/review-materials/material/retry");
      retries += 1;
      await new Promise((resolve) => { retryDone = resolve; });
      jobStatus = "queued";
      return;
    }
    return { name: material.name, subject_name: "英语", status: jobStatus, read_only: archived,
      retry_material_id: "material", questions: [], next_cursor: null };
  }, { globalData: { currentMember: { role: "manager" } } });
  page.onLoad({ materialId: "material" });
  await page.onShow();
  const attempt = page.retryQuestions();
  await page.retryQuestions();
  assert.equal(retries, 1);
  retryDone();
  await attempt;
  assert.equal(page.data.status, "queued");
  assert.equal(timers.size, 1);
  page.onHide();
  assert.equal(timers.size, 0);
  archived = true;
  jobStatus = "failed";
  await page.onShow();
  await page.retryQuestions();
  assert.equal(page.data.readOnly, true);
  assert.equal(retries, 1);
});
