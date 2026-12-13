const test = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { runInNewContext } = require("node:vm");
const { createRequire } = require("node:module");
const { resolve } = require("node:path");

const fixtures = require("../../specs/evidence/education-20261212/EDU-00/examples-02.json");
assert.equal(fixtures.revision, "EDU-CONTRACTS-02");
const examples = schema => fixtures.pass.filter(c => c.schema === schema).map(c => c.data);
const contents = Object.fromEntries(examples("Content").map(c => [c.kind, c]));
const [, first, , second, text] = examples("SourceRef");

function mount(name) {
  const file = resolve("apps/miniprogram/components", name, "index.js");
  let definition;
  runInNewContext(readFileSync(file, "utf8"), {
    Component(c) { definition = c; }, require: createRequire(file)
  });
  const events = [];
  const instance = {
    ...definition.methods, data: { ...definition.data },
    setData(update) { Object.assign(this.data, update); },
    triggerEvent(event, payload) { events.push([event, { ...payload }]); }
  };
  return {
    events,
    render(frame) {
      instance.data.frame = frame;
      definition.observers.frame.call(instance, frame);
      const projection = { ...instance.data };
      delete projection.theme;
      delete projection.frame;
      return JSON.parse(JSON.stringify(projection));
    },
    tap(stamp, action) {
      instance.intent({ currentTarget: { dataset: { stamp, action } } });
    }
  };
}

function item(content, extra = {}) {
  return { stamp: "scope1", expanded: true, hasSource: true,
    view: { content, content_id: "id", content_revision: 1, observed_points: [],
      unknown_fields: [], unasked_fields: [], issue: null, read_only: false,
      part: 1, part_count: 1, ...extra } };
}

test("six frozen content samples retain their own knowledge and observation roles", () => {
  const c = mount("knowledge-content");
  for (const [kind, expected] of Object.entries({
    hanzi: ["清", "qīng", "氵", "书写"], word: ["bank", "river edge", "noun", "河岸"],
    poem: ["春日小诗"], sentence: ["请求许可", "Can I + 动作?"],
    math: ["线段计数", "共线", "两端可辨"], general: ["按时间排序", "按先后连句成段", "指定句段"]
  })) {
    const rendered = c.render(item(contents[kind]));
    const visible = JSON.stringify(rendered.rows);
    for (const value of expected) assert.ok(visible.includes(value), kind + " omitted " + value);
    assert.doesNotMatch(visible, /undefined|null|掌握|评分/);
  }
});

test("poem preserves line breaks, excerpt, and observed focus without exposing source IDs", () => {
  const poem = { ...contents.poem, excerpt: true, lines: ["小雨落山前", "轻舟过浅滩"].map(
    (text, index) => ({ line_no: index + 1, text, source_ids: ["hidden-id"] })) };
  const c = mount("knowledge-content");
  const view = c.render(item(poem, { observed_points: [
    { name: "默写", rule: "只写节选", code: "recall", support_group: "g", source_ids: ["hidden-id"] }
  ] }));
  const values = view.rows.flat().join(" ");
  assert.match(values, /小雨落山前\n轻舟过浅滩/);
  assert.match(values, /默写/);
  assert.match(values, /节选/);
  assert.doesNotMatch(values, /hidden-id/);
});

test("sentence segments retain spaces and punctuation, mismatch never supplies a guessed sentence", () => {
  const c = mount("knowledge-content");
  const view = c.render(item(contents.sentence));
  assert.equal(view.segments.map(s => s.text).join(""), "Can I go?");
  const bad = c.render(item({ ...contents.sentence, sentence: "Different." }));
  assert.deepEqual(bad.segments, []);
  assert.doesNotMatch(JSON.stringify(bad), /Different|Can I go/);
});

test("unknown, unasked and unsupported versions stay distinct and read-only", () => {
  const c = mount("knowledge-content");
  const word = c.render(item(contents.word, { unknown_fields: ["pronunciation"], unasked_fields: ["example"] }));
  assert.match(JSON.stringify(word.rows), /未知/);
  assert.doesNotMatch(JSON.stringify(word.rows), /例句/);
  const fallback = examples("SummaryFallback")[0];
  assert.match(JSON.stringify(c.render(item(fallback, { read_only: true })).rows), /原有摘要/);
  for (const bad of [fallback, { ...contents.hanzi, template_version: 7 },
    { kind: "constructor", template_version: 1, title: "隐私" }]) {
    const out = c.render(item(bad));
    assert.doesNotMatch(JSON.stringify(out), /原有摘要|隐私|qīng/);
    assert.deepEqual(out.actions, []);
  }
});

test("a content refresh only emits current presentation intents with no child content", () => {
  const c = mount("knowledge-content");
  const input = item(contents.hanzi);
  c.render(input);
  c.tap("scope1", "source");
  c.tap("scope1", "save");
  c.render({ ...input, stamp: "scope2", expanded: false });
  c.tap("scope1", "source");
  c.tap("scope2", "toggle");
  assert.deepEqual(c.events, [["intent", { stamp: "scope1", action: "source" }],
    ["intent", { stamp: "scope2", action: "toggle" }]]);
  const cleared = c.render(null);
  assert.doesNotMatch(JSON.stringify(cleared), /清|qīng/);
});

function frame(ref, props = {}) {
  return { ref, stamp: "r1", mediaStamp: "r1", locator: "第一题", state: "ready", ...props };
}

test("two pages of one question use uploaded coordinates, never the displayed number or a URL", () => {
  const c = mount("question-source");
  const a = c.render(frame(first, { next: true }));
  assert.match(a.label, /第 1 页/);
  assert.equal(a.box, "left:30%;top:45%;width:30%;height:15%");
  c.tap("r1", "next");
  const b = c.render(frame(second, { stamp: "r2", mediaStamp: "r2", previous: true }));
  assert.match(b.label, /第 2 页/);
  assert.equal(b.box, "left:0%;top:0.2%;width:30%;height:43.8%");
  c.tap("r1", "next");
  c.tap("r2", "next");
  c.tap("r2", "previous");
  c.tap("r2", "close");
  assert.deepEqual(c.events.map(e => e[1]), [
    { stamp: "r1", action: "next" }, { stamp: "r2", action: "previous" },
    { stamp: "r2", action: "close" }
  ]);
});

test("text uses its exact quote, no image, and a stale media slot cannot follow the new frame", () => {
  const c = mount("question-source");
  const out = c.render(frame(text, { mediaStamp: "" }));
  assert.equal(out.quote, "认读");
  assert.ok(!out.box);
  assert.doesNotMatch(out.label, /页/);
  const late = c.render(frame(first, { stamp: "r2", url: "https://example.invalid/secret" }));
  assert.ok(!late.box);
  assert.doesNotMatch(JSON.stringify(late), /认读|secret/);
});

test("loading, missing, expired and forbidden replace the old quote and restrict retries", () => {
  const c = mount("question-source");
  c.render(frame(first));
  const messages = new Set();
  for (const state of ["loading", "missing", "expired", "failed", "forbidden"]) {
    const out = c.render(frame(first, { stamp: state, state }));
    messages.add(out.label);
    assert.ok(!out.box && !out.quote);
    c.tap(state, "retry");
  }
  assert.equal(messages.size, 5);
  assert.deepEqual(c.events.map(e => e[1].stamp), ["expired", "failed"]);
  const closed = c.render(frame(first, { state: "closed" }));
  assert.ok(!closed.box && !closed.quote);
  c.tap("r1", "open");
  assert.equal(c.events.at(-1)[1].action, "open");
});

test("reject inverted, noninteger, oversized and unknown coordinate spaces", () => {
  const c = mount("question-source");
  for (const invalid of [{ region: [8,0,2,10] }, { region: [0,0,1.5,10] },
    { region: [0,0,1001,10] }, { coordinate_space: "selected" }]) {
    const out = c.render(frame({ ...first, ...invalid }));
    assert.ok(!out.box && !out.quote);
  }
});

test("invalid page and region metadata cannot anchor even a current downloaded image", () => {
  const c = mount("question-source");
  for (const invalid of [{ page_ordinal: 10 }, { page_ordinal: null },
    { region: [0, 0, 200, 400, 800] }, { region: null }, { page_ordinal: "1" }]) {
    const out = c.render(frame({ ...first, ...invalid }));
    assert.ok(!out.box && !out.quote);
  }
});

test("late callbacks and null payloads cannot restore previous state or emit an intent", () => {
  const c = mount("question-source");
  c.render(frame(first, { next: true }));
  assert.equal(c.render(null).quote, "");
  c.tap("r1", "next");
  c.tap("", "open");
  assert.deepEqual(c.events, []);
  const k = mount("knowledge-content");
  k.render(item(contents.sentence));
  const folded = k.render({ ...item(contents.sentence), expanded: false });
  assert.deepEqual(folded.segments, []);
  assert.equal(folded.rows.length, 1);
  k.tap("scope1", "source");
  assert.deepEqual(k.events, []);
});

test("long math conditions, poem parts and Chinese sentence roles retain order and boundaries", () => {
  const c = mount("knowledge-content");
  const conditions = Array.from({length:20}, (_, i) => String(i) + "甲乙".repeat(55));
  const result = c.render(item({ ...contents.math, conditions, unknown_edges: ["AB"] }));
  assert.ok(result.rows.some(([,value]) => value === conditions.join("、")));
  assert.ok(result.rows.some(([label,value]) => label === "待核边" && value === "AB"));
  const lines = Array.from({ length: 80 }, (_, i) => ({
    line_no: i + 81, text: "合成诗行" + (81 + i), source_ids: ["s2"]
  }));
  const poem = c.render(item({ ...contents.poem, lines }, {part:2,part_count:2}));
  assert.ok(poem.rows.some(([,value]) => value === lines.map(l => l.text).join("\n")));
  const segments = [{text:"我们",role:"fixed"}, {text:"唱歌",role:"slot"}, {text:"。",role:"punctuation"}];
  const sentence = c.render(item({ ...contents.sentence, language:"zh", function:"扩句",
    canonical_pattern:"主语加动作", sentence:"我们唱歌。", segments }));
  assert.deepEqual(sentence.segments, segments);
});

test("parent text keeps its provenance without an image or an inferred original", () => {
  const c = mount("question-source");
  const edit = { role: "parent_edit", source_id: "e1", question_id: "q1",
    coordinate_space: "parent_text", quote: "家长改写的题干", region: [],
    media_id: null, page_ordinal: null, transform_version: null };
  const out = c.render(frame(edit, { mediaStamp: null }));
  assert.match(out.label, /家长/);
  assert.equal(out.quote, edit.quote);
  assert.equal(out.box, "");
  assert.equal(c.render(frame(edit, { state: "forbidden" })).quote, "");
});

test("proper name and excerpt distinguish false, unknown and unasked", () => {
  const c = mount("knowledge-content");
  for (const [content, field, label] of [[contents.word, "proper_name", "专名"], [contents.poem, "excerpt", "节选"]]) {
    for (const [value, expected] of [[true, "是"], [false, "否"], [null, "未知"]]) {
      const out = c.render(item({ ...content, [field]: value }, { unknown_fields: value === null ? [field] : [] }));
      assert.deepEqual(out.rows.find(row => row[0] === label), [label, expected]);
    }
    const out = c.render(item({ ...content, [field]: null }, { unasked_fields: [field] }));
    assert.ok(out.rows.every(row => row[0] !== label));
  }
});

const delta = require("../../specs/evidence/education-20261212/EDU-00/examples-03.json");
const { learningView, selectBackfill, confirmBackfill, autoSaveAllowed, openLearning } =
  require("../../apps/miniprogram/pages/submission/intake.education");
const [cancel, allExcept, chapterExcept, roots, empty] = delta.pass.map(([, value]) => value);
const caps = { contract_revision: "EDU-CONTRACTS-03", learning: true, writable: true,
  auto_save: true, progress: true, mistake: false, assisted: false, content_versions: [] };
const batch = { batch_id: "batch-a", intake_kind: "learning", phase:"ready", revision: 1, proposal_revision: 2,
  decision_revision: 0, cancel_revision: 3 };
const progress = { revision: 4, complete: true, status: "confirmed", coverage_revision: 7 };
const candidates = { snapshot: allExcept.snapshot, coverage_revision: 7, complete: true, eligible_count: 124 };
const current = () => true;
const ids = n => Array.from({ length: n }, (_, i) => "c" + String(i + 1).padStart(3, "0"));

test("03 C01 cancel captures the four displayed clocks once and never follows a refreshed batch", () => {
  for (const field of Object.keys(cancel)) {
    const shown = { ...batch };
    const view = learningView(caps, shown, current);
    assert.ok(view);
    shown[field.slice(9)]++;
    assert.deepEqual(view.cancel(), cancel);
    assert.ok(Object.isFrozen(view.cancel()));
  }
  const zeros = learningView(caps, { ...batch, proposal_revision: 0, cancel_revision: 0 }, current);
  assert.equal(zeros.cancel().expected_cancel_revision, 0);
});

test("03 C01 disallow 02, missing or invalid clocks, wrong kind and stale write authority", () => {
  for (const key of Object.keys(cancel)) {
    for (const value of [undefined, true, -1, 2147483648, "0", 0.1]) {
      assert.equal(learningView(caps, { ...batch, [key.slice(9)]: value }, current), null);
    }
  }
  assert.equal(learningView(caps, { ...batch, revision: 0 }, current), null);
  assert.equal(learningView(caps, { ...batch, intake_kind: "mistake" }, current), null);
  for (const change of [{contract_revision: undefined}, {learning: false}])
    assert.equal(learningView({ ...caps, ...change }, batch, current), null);
  let active = true;
  const view = learningView(caps, batch, () => active);
  assert.ok(view);
  active = false;
  assert.equal(view.cancel(), null);
  assert.equal(learningView({ ...caps, writable: false }, batch, current).cancel(), null);
});

test("03 C02 whole and chapter exclusions keep the approved wire shape, including zero exclusions", () => {
  const select = (...args) => selectBackfill(caps, progress, candidates, ...args);
  assert.deepEqual(select("all", ["c062"]), allExcept);
  assert.deepEqual(select("chapter", ["c062"], "ch1"), chapterExcept);
  assert.deepEqual(select("all", []).scope, { mode: "all" });
  assert.deepEqual(select("chapter", [], "ch1").scope, { mode: "chapter", chapter_id: "ch1" });
  assert.deepEqual(select("items", ["c002"]).scope, { mode: "items", candidate_ids: ["c002"] });
  const excluded = ["c124", "c001"];
  const request = select("all", excluded);
  excluded.pop();
  assert.deepEqual(request.scope.excluded_candidate_ids, ["c001", "c124"]);
  assert.ok(Buffer.byteLength(JSON.stringify(select("all", ids(100)))) < 65536);
  assert.equal(select("all", ids(100)).scope.excluded_candidate_ids.length, 100);
});

test("03 C02 invalid choices never truncate, fall back to all, or change the edit", () => {
  const select = (...args) => selectBackfill(caps, progress, candidates, ...args);
  for (const args of [["items", []], ["items", ids(123)], ["all", ids(101)], ["all", ["x","x"]],
    ["chapter", ["a"]], ["all", ["a"], "unexpected"], ["all", ["bad id"]], ["unknown", []]]) {
    const before = JSON.stringify(args);
    assert.equal(select(...args), null);
    assert.equal(JSON.stringify(args), before);
  }
  for (const change of [{complete:false}, {eligible_count:null}, {eligible_count:1}, {coverage_revision:8}])
    assert.equal(selectBackfill(caps, progress, {...candidates, ...change}, "all", ["a"]), null);
  for (const change of [{contract_revision: undefined}, {writable:false}, {progress:false}])
    assert.equal(selectBackfill({...caps, ...change}, progress, candidates, "all", ["a"]), null);
});

test("03 C02 synthetic 124 minus first, middle or last uses 100 then 23 and only the signed remainder", () => {
  const signed = examples("SaveReceipt")[0].next_selection;
  const consent = { confirmed_learned: true, occurred_at: examples("BackfillConfirm")[0].occurred_at };
  for (const omitted of ["c001", "c062", "c124"]) {
    const request = selectBackfill(caps, progress, candidates, "all", [omitted]);
    assert.ok(request);
    const chosen = ids(124).filter(id => !request.scope.excluded_candidate_ids.includes(id));
    const first = { ...signed, count: chosen.length, next_count: 100, progress_revision: 4 };
    const rest = { ...first, revision: 4, count: 23, next_count: 23, selection_token: "z".repeat(43),
      range_digest: "b".repeat(64) };
    assert.equal(confirmBackfill(caps, first, { ...consent, selection:first, count: 123 }), null);
    assert.equal(confirmBackfill(caps, rest, { ...consent, selection:rest, count: 100 }), null);
    const a = confirmBackfill(caps, first, { ...consent, selection:first, count: 100 });
    const b = confirmBackfill(caps, rest, { ...consent, selection:rest, count: 23 });
    assert.equal(a.review_opt_in, false);
    assert.deepEqual(b, { ...consent, expected_revision: 4, expected_progress_revision: 4,
      selection_token: rest.selection_token, range_digest: rest.range_digest, review_opt_in: false });
    assert.notEqual(a.selection_token, b.selection_token);
    assert.equal(chosen.slice(first.next_count).length, 23);
    assert.equal(confirmBackfill(caps, rest, { ...consent, selection:rest, count: 23, confirmed_learned:false }), null);
    assert.equal(confirmBackfill(caps, rest, { selection:rest, count: 23, confirmed_learned:true }), null);
  }
});

test("03 C03 reopening without stored keys reads current batch, then rechecks only listed roots", async () => {
  const view = learningView({ ...caps, auto_save: false, writable: false }, batch, current);
  assert.ok(view);
  const calls = [];
  const second = { ...roots.items[0], operation_id: "auto-B002", state: "committed" };
  const response = { items: [second, ...roots.items], next_cursor: "opaque-1" };
  const read = async (...args) => { calls.push(args); return calls.length === 1 ? response : empty; };
  assert.deepEqual(await view.page(read), response);
  const receipt = { ...examples("SaveReceipt")[0], ...roots.items[0], next_selection:null };
  delete receipt.created_at;
  const detail = async key => { assert.equal(key, receipt.operation_id); return receipt; };
  assert.equal(await view.receipt("not-listed", detail), null);
  assert.deepEqual(await view.receipt(receipt.operation_id, detail), receipt);
  assert.deepEqual(await view.page(read), empty);
  assert.equal(await view.page(read), null);
  assert.equal(await view.receipt(receipt.operation_id, detail), null);
  assert.deepEqual(calls, [["batch-a",{ revision:1, limit:50 }], ["batch-a",{ revision:1, limit:50, cursor:"opaque-1" }]]);
});

test("03 C03 50/51, changed receipts and invalid pages never become save confirmations", async () => {
  const page = n => ({ items: ids(n).map(id => ({...roots.items[0], operation_id:"root-" + id})), next_cursor:null });
  const view = learningView(caps, batch, current);
  assert.ok(view);
  assert.equal((await view.page(async () => page(50))).items.length, 50);
  const key = "root-c001";
  for (const change of [{operation_id:"root-c002"}, {revision:3}, {state:"committed"}]) {
    const v = learningView(caps, batch, current);
    await v.page(async () => page(1));
    assert.equal(await v.receipt(key, async () => ({...examples("SaveReceipt")[0], ...page(1).items[0], ...change})), null);
  }
  for (const bad of [page(51), {...roots, items: [...roots.items, ...roots.items]}]) {
    const v = learningView(caps, batch, current);
    assert.equal(await v.page(async () => bad), null);
  }
});

test("03 C03 superseded list, stale cursor and lost scope cannot restore a receipt or its authority", async () => {
  let active = true, release;
  const view = learningView(caps, batch, () => active);
  assert.ok(view);
  const late = view.page(() => new Promise(resolve => { release = resolve; }));
  assert.deepEqual(await view.page(async () => ({...roots, next_cursor:"cursor"})), {...roots, next_cursor:"cursor"});
  release(empty);
  assert.equal(await late, null);
  await assert.rejects(view.page(async () => { throw Error("invalid_cursor"); }), /invalid_cursor/);
  assert.equal(view.cancel(), null);
  assert.equal(await view.page(async () => empty), null);
  const v = learningView(caps, batch, () => active);
  await v.page(async () => roots);
  const ref = roots.items[0];
  const result = await v.receipt(ref.operation_id, async () => {
    active = false;
    return { ...examples("SaveReceipt")[0], ...ref };
  });
  assert.equal(result, null);
  assert.equal(await v.receipt(ref.operation_id, () => assert.fail("inactive")), null);
  assert.equal(v.cancel(), null);
});

test("03 C02 keep the three 02 branches while refusing to discard exclusions", () => {
  const old = { ...caps };
  delete old.contract_revision;
  for (const args of [["items", ["c003"]], ["chapter", [], "ch1"], ["all", []]]) {
    assert.deepEqual(selectBackfill(old, progress, candidates, ...args),
      selectBackfill(caps, progress, candidates, ...args));
  }
  assert.equal(selectBackfill(old, progress, candidates, "chapter", ["c001"], "ch1"), null);
});

test("03 C02 equal counts never transfer consent to another frozen selection", () => {
  const selection = examples("SaveReceipt")[0].next_selection;
  const consent = { selection, count:1, confirmed_learned:true, review_opt_in:true,
    occurred_at:examples("BackfillConfirm")[0].occurred_at };
  const other = { ...selection, selection_token: "y".repeat(43), range_digest:"a".repeat(64) };
  assert.equal(confirmBackfill(caps, other, consent), null);
  const body = confirmBackfill(caps, selection, consent);
  assert.equal(body.review_opt_in, true);
  assert.equal("selection" in body, false);
});

test("03 C03 stale detail rejection cannot replace current view and denied detail invalidates old authority", async () => {
  const v = learningView(caps, batch, current);
  const ref = roots.items[0];
  await v.page(async () => ({ ...roots, next_cursor:"next" }));
  let fail;
  const stale = v.receipt(ref.operation_id, () => new Promise((resolve, reject) => { fail = reject; }));
  await v.page(async () => roots);
  fail(Error("not_found"));
  assert.equal(await stale, null);
  assert.deepEqual(v.cancel(), cancel);
  await assert.rejects(v.receipt(ref.operation_id, async () => { throw Error("forbidden"); }), /forbidden/);
  assert.equal(v.cancel(), null);
  assert.equal(await v.receipt(ref.operation_id, async () => ref), null);
});

test("03 C01 the route stays tied to the original batch even if the host object changes", () => {
  const shown = { ...batch };
  const v = learningView(caps, shown, current);
  shown.batch_id = "other";
  assert.equal(v.batchId, batch.batch_id);
});

test("03 C03 a refresh between transport and projection cannot reinstate obsolete roots", async () => {
  const v = learningView(caps, batch, current);
  const first = v.page(async () => roots);
  const second = Promise.resolve().then(() => v.page(async () => empty));
  assert.equal(await first, null);
  assert.deepEqual(await second, empty);
  assert.equal(await v.receipt(roots.items[0].operation_id, () => assert.fail("obsolete root")), null);
});

test("03 C03 automatic intake requires discovery support and this batch's explicit consent", () => {
  assert.equal(autoSaveAllowed(caps, true), true);
  for (const field of ["learning", "writable", "auto_save", "contract_revision"]) {
    assert.equal(autoSaveAllowed({ ...caps, [field]: undefined }, true), false);
  }
  for (const consent of [undefined, 1, false, "true"]) assert.equal(autoSaveAllowed(caps, consent), false);
});

for (const [page, inherited] of [["records/index", ["grade-confirmation", "primary-nav"]],
  ["submission/confirm", ["submission-materials"]]]) {
  test(page + " registers only shared components used in this host alongside UI05 controls", () => {
    const root = resolve("apps/miniprogram");
    const { usingComponents: components } = JSON.parse(readFileSync(root + "/pages/" + page + ".json", "utf8"));
    for (const name of inherited) assert.ok(components[name]);
    for (const name of ["knowledge-content", "question-source"]) {
      if (page==="records/index") {
        assert.equal(components[name],undefined);
        continue;
      }
      const path = components[name];
      assert.equal(path, "/components/" + name + "/index");
      assert.equal(JSON.parse(readFileSync(root + path + ".json", "utf8")).component, true);
      assert.match(readFileSync(root + path + ".wxml", "utf8"), /bindtap="intent"/);
      const component = mount(name);
      assert.deepEqual(component.render(null).actions, []);
    }
  });
}

function transport(t, responses) {
  const requests = [];
  const { wx, getApp } = global;
  t.after(() => {
    if (wx === undefined) delete global.wx;
    else global.wx = wx;
    if (getApp === undefined) delete global.getApp;
    else global.getApp = getApp;
  });
  global.getApp = () => ({ globalData: { familyId:"family", apiBaseUrl:"/api/v1" } });
  global.wx = { request(req) {
    requests.push(req);
    const data = responses.shift();
    if (data instanceof Error) req.success({ statusCode:403, data:{error:{code:"forbidden",message:"无权查看"}} });
    else req.success({ statusCode:200, data:{schema_version:"edu.2",data} });
  } };
  return requests;
}

test("03 host reads only the scoped batch, pages roots with opaque cursor and checks selected receipt", async t => {
  const { operation_id, revision, state } = roots.items[0];
  const receipt = { ...examples("SaveReceipt")[0], operation_id, revision, state, next_selection:null };
  const calls = transport(t, [caps, batch, {...roots, next_cursor:"p+/=&?"}, receipt, empty]);
  const view = await openLearning("child", batch.batch_id, current);
  assert.ok(view);
  assert.deepEqual((await view.page()).items, roots.items);
  assert.equal(await view.receipt("unlisted"), null);
  assert.deepEqual(await view.receipt(operation_id), receipt);
  assert.deepEqual(await view.page(), empty);
  assert.equal(await view.page(), null);
  assert.deepEqual(calls.map(c => c.url), [
    "/capabilities", "/batches/batch-a", "/batches/batch-a/receipts?revision=1&limit=50",
    "/receipts/auto-A001", "/batches/batch-a/receipts?revision=1&limit=50&cursor=p%2B%2F%3D%26%3F"
  ].map(p => "/api/v1/children/child/education" + p));
  for (const req of calls) {
    assert.equal(req.method, "GET");
    assert.equal(req.header["X-Client-Capabilities"], "education-2, education-2.1");
  }
});

test("03 host does not retry through legacy API on disabled, stale, mismatched or denied reads", async t => {
  const calls = transport(t, [{...caps, learning:false}, {...caps, contract_revision:undefined},
    caps, {...batch, batch_id:"different"}, caps, batch, Error("denied")]);
  for (const invalid of ["bad?x", "../b", "z".repeat(37)])
    assert.equal(await openLearning("child", invalid, current), null);
  assert.equal(await openLearning("child", batch.batch_id, () => false), null);
  assert.equal(calls.length, 0);
  for (let i=0; i<3; i++) assert.equal(await openLearning("child", batch.batch_id, current), null);
  assert.equal(calls.length, 4);
  const view = await openLearning("child", batch.batch_id, current);
  await assert.rejects(view.page(), {code:"forbidden", statusCode:403});
  assert.equal(view.cancel(), null);
  assert.equal(calls.length, 7);
});

test("03 terminal views and exhausted clocks preserve read access without new cancellation authority", () => {
  for (const change of [{ phase:"cancelled" }, { phase:"committed" }, { phase:"stale" }, { phase:"failed" },
    { phase:undefined }, { cancel_revision:2147483647 }]) {
    const view = learningView(caps, { ...batch, ...change }, current);
    assert.ok(view);
    assert.equal(view.cancel(), null);
  }
  assert.equal(learningView({ ...caps, writable:"false" }, batch, current).cancel(), null);
});

test("03 incomplete root or detail payloads cannot grant actions or expose private data", async () => {
  const view = learningView(caps, batch, current);
  assert.equal(await view.page(async () => ({ items:[], next_cursor:"loop" })), null);
  assert.equal(view.cancel(), null);
  const broken = learningView(caps, batch, current);
  await broken.page(async () => roots);
  const ref = roots.items[0];
  assert.equal(await broken.receipt(ref.operation_id, async () => ref), null);
  assert.equal(broken.cancel(), null);
});

const { loadPage: hostPage } = require("./harness");
const card = { aggregate_id:"a", subject_id:"s", name:"练习", goal:"认读", boundary:"本课", state:"proposed",
  origin:"ai_personal", resolution:"needs_definition_confirmation", candidates:[], content_id:"id",
  content_revision:1, member_count:1,focus_count:0,source_count:1, draft_revision:0, kind:"hanzi", editable_fields:["goal"] };
const root = "/batches/batch-a";
const accepted = { item_id:"a", state:"accepted", record_id:"r", commit_id:"c", knowledge_id:"k", occurrence_id:"o" };
const saved = { ...roots.items[0], payload_digest:"d".repeat(64), items:[accepted,{item_id:"b",state:"pending"}], remaining:1, next_selection:null };
const list = (...items) => ({ items, next_cursor:null, snapshot:candidates.snapshot });
function learningHost(extra = {}, options = {}) {
  const calls = [];
  const routes = {
    "/capabilities":caps, [root]:{...batch,pages:[{media_id:"m1",page_ordinal:1,transform_version:1}],question_count:1, processed_units:1, remaining:1},
    [root+"/receipts?revision=1&limit=50"]:roots, "/receipts/auto-A001":saved,
    [root+"/aggregates?revision=1"]:list(card), [root+"/aggregates/a?revision=1"]:card,
    "/content/id?part=1":item(contents.hanzi).view,
    [root+"/aggregates/a/members?revision=1"]:list({ ...text, revision:1, reading_order:1 }),
    [root+"/questions/q4/sources?revision=1"]:list(text), ...extra
  };
  const host = hostPage("pages/submission/confirm.js", path => {
    if (path === "/children/child/subjects") return [{id:"s",name:"语文"}];
    throw Error("unexpected legacy request");
  }, { ...options, api:{...options.api, education:async (child,path,request) => {
    calls.push({child,path,request});
    if (!routes[path]) throw Error("unexpected path");
    return typeof routes[path] === "function" ? routes[path](request) : routes[path];
  }} });
  const { page } = host;
  return { ...host, calls, routes, start:(education="learning") => page.onLoad({education,child:"child",id:"batch-a"}),
    tap:(action,id,value) => page.educate({currentTarget:{dataset:{action,id,stamp:page.data.edu?.stamp}},detail:{value}}) };
}

test("records opens only the matched child learning batch and leaves disabled capability on legacy flow", async () => {
  const urls = [];
  let enabled = true;
  const {page} = hostPage("pages/records/index.js", path => path.endsWith("/learning-intake") ?
    {latest_submission_id:batch.batch_id} : {id:batch.batch_id, child_id:"child"}, {
    wx:{navigateTo:({url})=>urls.push(url)}, api:{education:async (_,path) => path === "/capabilities" ? {...caps,learning:enabled} : batch}
  });
  page.setData({childId:"child", text:"草稿"});
  page.loadId=0;
  await page.loadIntake(1);
  assert.equal(page.data.submittedId, "");
  await page.loadIntake(0);
  assert.equal(page.data.educationId, batch.batch_id);
  page.openResult();
  assert.match(urls[0], /submission\/confirm\?.*education=learning/);
  enabled=false;
  await page.loadIntake(0);
  page.openResult();
  assert.match(urls[1], /record-detail/);
  assert.equal(page.data.text,"草稿");
});

test("learning page separates definition from explicit learning, binds content and exact source, then checks receipt", async () => {
  const {start,page,tap,calls} = learningHost({[root+"/confirm"]:{...saved,operation_id:"fixture-key",state:"committed",items:[accepted],remaining:0}});
  await start();
  assert.equal(page.data.edu?.phase,"待家长核对");
  await tap("detail","a");
  const frame = page.data.edu.content;
  assert.equal(frame.view.content.kind, "hanzi");
  await page.educate({detail:{action:"source",stamp:frame.stamp}});
  assert.equal(page.data.edu.source.ref.quote,"认读");
  await tap("close");
  await tap("confirm");
  assert.equal(calls.filter(c=>c.request).length,0);
  await tap("define");
  assert.equal(calls.filter(c=>c.request).length,0);
  await tap("confirm");
  const writes = calls.filter(c=>c.request);
  assert.equal(writes.length,1);
  assert.equal(writes[0].path, root+"/confirm");
  assert.equal(writes[0].request.data.selections[0].definition_decision.confirmed,true);
  assert.equal(writes[0].request.data.confirmed_learned,true);
  assert.equal(page.data.edu.saved,1);
  assert.equal(page.data.edu.left,0);
  assert.equal(page.data.edu.remaining,1);
});

test("actual receipt lookup and cancellation pin the four clocks; hidden page removes prior data", async () => {
  const {start,page,tap,calls} = learningHost({[root+"/cancel"]:{...batch,phase:"cancelled"}});
  await start();
  assert.ok(page.data.edu);
  await tap("receipts");
  await tap("receipt","auto-A001");
  assert.equal(page.data.edu.saved,1);
  await tap("cancel");
  const write = calls.find(c=>c.request);
  assert.deepEqual(JSON.parse(JSON.stringify(write.request.data)),{expected_revision:1,expected_decision_revision:0,expected_proposal_revision:2,expected_cancel_revision:3});
  page.onHide();
  assert.equal(page.data.edu,null);
});

test("progress page excludes one across pages, no default opt in, requires a fresh second confirmation",async () => {
  const p = {...progress,progress_id:"p",book:{book:{subject:"语文"}}};
  const pick = {selection_token:"x".repeat(43),range_digest:candidates.snapshot,revision:2,progress_revision:4,
    coverage_revision:7,count:123,next_count:100,expires_at:"2099-01-01T00:00:00Z"};
  const {start,page,tap,calls} = learningHost({
    "/progress":list(p),"/progress/p/candidates?revision=4":{...candidates,...list({candidate_id:"a",coverage:"missing"})},
    "/progress/p/selections":pick, "/progress/p/confirm":{...saved,state:"committed",operation_id:"fixture-key",items:ids(100).map(item_id=>({...accepted,item_id})),remaining:23,
      next_selection:{...pick,revision:3,count:23,next_count:23,selection_token:"z".repeat(43)}}});
  await start("progress");
  assert.ok(page.data.edu);
  await tap("candidates","p");
  await tap("all");
  await tap("pick","a");
  await tap("select");
  assert.equal(calls.at(-1).request.data.scope.mode,"all_except");
  assert.equal(page.data.edu.count,100);
  await tap("backfill");
  assert.equal(calls.filter(c=>c.request).length,1);
  await tap("date",null,"2026-01-01");
  await tap("backfill");
  assert.equal(calls.filter(c=>c.request).length,2);
  assert.equal(calls.at(-1).request.data.review_opt_in,false);
  assert.equal(page.data.edu.count,23);
  assert.ok(!JSON.stringify(page.data).includes(pick.selection_token));
});

test("learning template mounts both frame consumers and forwards events in the actual confirmation branch",()=>{
  const page = readFileSync("apps/miniprogram/pages/submission/confirm.wxml","utf8");
  const markup = readFileSync("apps/miniprogram/pages/submission/intake.education.wxml","utf8");
  assert.match(page, /<import src="intake.education.wxml"/);
  assert.match(page, /is="edu-learning"/);
  assert.match(page, /!edu && !newIntake/);
  for (const name of ["question-source","knowledge-content"])
    assert.match(markup,new RegExp("<"+name+" frame=.+bind:intent=\"educate\""));
  assert.doesNotMatch(markup, /<rich-text|<web-view|<navigator/);
});

test("receipt partial action reuses its issued root revision and reports only complete record references",async()=>{
  const {start,tap,page,calls} = learningHost({"/receipts/auto-A001/actions":{...saved,items:[accepted,{...accepted,item_id:"b"}],revision:3,state:"committed",remaining:0}});
  await start();
  await tap("receipts");
  await tap("receipt","auto-A001");
  await tap("resume");
  assert.equal(calls.at(-2).path,"/receipts/auto-A001/actions");
  assert.equal(calls.at(-2).request.data.expected_revision,2);
  assert.equal(calls.at(-1).path,root);
  assert.equal(page.data.edu.left,0);
});

test("an unconfirmed or mismatched receipt never becomes a successful save", async()=>{
  const {start,page,tap} = learningHost({[root+"/confirm"]:{...saved,operation_id:"other-key"}});
  await start();
  await tap("detail","a");
  await tap("define");
  await tap("confirm");
  assert.equal(page.data.edu.saved,undefined);
  assert.ok(page.data.edu.message);
});

test("same command retry pins the payload, even on timeout, and permits no second tap", async()=>{
  let count=0;
  const {start,page,calls,tap} = learningHost({[root+"/cancel"]:()=>{
    if (!count++) throw new Error("synthetic timeout");
    return {...batch,phase:"cancelled"};
  }},{api:{newIdempotencyKey:()=> "key-test"+count}});
  await start();
  await Promise.all([tap("cancel"),tap("cancel")]);
  assert.ok(page.data.edu.retry);
  await tap("replay");
  const attempts = calls.filter(c=>c.request);
  assert.equal(attempts.length,2);
  assert.equal(attempts[0].request,attempts[1].request);
  assert.equal(attempts[1].request.idempotencyKey,"key-test0");
});

test("official candidate reuse, access revoked and delayed response across children",async()=>{
  const reuse = {...card,resolution:"existing_equivalent",candidates:[{candidate_id:"c",name:"例",difference:"同义"}]};
  const {start,page,tap,calls} = learningHost({[root+"/aggregates/a?revision=1"]:reuse,
    [root+"/confirm"]:()=>{ throw Object.assign(Error("private"),{statusCode:403}); }});
  await start();
  await tap("detail","a");
  await tap("define");
  await tap("confirm");
  assert.equal(calls.at(-1).request.data.selections[0].definition_decision.candidate_id,"c");
  assert.equal(page.data.edu,null);
  assert.doesNotMatch(page.data.error,/private/);
  const delayed = learningHost({"/content/id?part=1":()=>{
    delayed.app.selectChild("other");
    return item(contents.hanzi).view;
  }});
  await delayed.start();
  await delayed.tap("detail","a");
  assert.equal(delayed.page.data.edu,null);
});

test("an editor's unsubmitted goal survives hiding for the same scope but a viewer cannot submit",async()=>{
  const h = learningHost();
  await h.start();
  await h.tap("detail","a");
  await h.tap("write");
  await h.tap("goal",null,"改过的目标");
  h.page.onHide();
  assert.equal(h.page.data.edu,null);
  await h.page.onShow();
  assert.equal(h.page.data.edu.goal,"改过的目标");
  const viewer = learningHost({}, {globalData:{currentMember:{role:"viewer"}}});
  await viewer.start();
  await viewer.tap("detail","a");
  for (const key of ["define","confirm","cancel","exclude"]) await viewer.tap(key);
  assert.equal(viewer.calls.filter(c=>c.request).length,0);
  assert.equal(viewer.page.data.readOnly,true);
});

test("occurrence keeps distinct point edges and uses server cursor even for repeated projections",async()=>{
  const members = [1,2,3].map(i=>({question_id:"q4",source_id:"s5",revision:1,batch_id:batch.batch_id,
    occurrence_id:"o",point_id:i===3?"p":"a",support_group:"g"}));
  const {start,page,tap,calls} = learningHost({
    "/occurrences/o/sources":{...list(...members),next_cursor:"ab+"},
    "/occurrences/o/sources?cursor=ab%2B":list(members[0])});
  await start();
  await tap("receipts");
  await tap("receipt","auto-A001");
  await tap("evidence",0);
  assert.ok(page.data.edu.source?.next);
  await tap("next");
  assert.equal(page.eduHost.members[page.eduHost.index].point_id,"p");
  await tap("next");
  assert.ok(calls.some(c=>c.path.endsWith("cursor=ab%2B")));
});

test("preview expires, cleans up, and retries only against the same question and version",async()=>{
  const released=[];
  const {start,page,tap,timers,calls} = learningHost({
    [root+"/questions?revision=1"]:list({question_id:first.question_id,reading_order:2}),
    [root+"/questions/q2?revision=1"]:{batch_id:batch.batch_id,question_id:"q2",revision:1,proposal_revision:2,reading_order:2},
    [root+"/questions/q2/sources?revision=1"]:list(first),
    [root+"/questions/q2/sources/s2/preview?revision=1"]:{location:{download_path:"/submissions/test"},expires_in:15}
  }, {api:{downloadPreview:async ()=>"tmp/test",removePreview:f=>released.push(f)}});
  await start();
  await tap("questions");
  await tap("detail","q2");
  const original=page.data.edu.source.stamp;
  assert.equal(page.data.edu.source.mediaStamp,original);
  for (const expire of Array.from(timers)) expire();
  assert.equal(page.data.edu.source.state,"expired");
  assert.deepEqual(released,["tmp/test"]);
  await tap("retry");
  assert.notEqual(page.data.edu.source.stamp,original);
  await page.educate({detail:{stamp:original,action:"close"}});
  assert.equal(page.data.edu.source.state,"ready");
  await tap("imageError");
  assert.equal(page.data.edu.source.state,"failed");
  assert.equal(calls.filter(c=>c.path.endsWith("/preview?revision=1")).length,2);
});

test("draft goal edit uses actual page PUT and the original proposal and content revisions",async()=>{
  const {start,tap,calls} = learningHost({[root+"/aggregates/a/draft"]:{...card,draft_revision:1}});
  await start();
  await tap("detail","a");
  await tap("write");
  await tap("goal",null,"区分形近字");
  await tap("edit");
  const [call] = calls.filter(c=>c.request);
  assert.equal(call.request.method,"PUT");
  assert.equal(call.request.data.expected_content_revision,1);
  assert.equal(call.request.data.expected_draft_revision,0);
  assert.equal(call.request.data.expected_proposal_revision,2);
  assert.equal(call.request.data.edit.goal,"区分形近字");
});

test("question page reveals statement and original source without assuming question summary is the statement",async()=>{
  const {start,tap,page} = learningHost({
    [root+"/questions?revision=1"]:list({question_id:"q4",reading_order:1,summary:"摘要"}),
    [root+"/questions/q4?revision=1"]:{question_id:"q4",reading_order:1,revision:1,batch_id:batch.batch_id,
      proposal_revision:2,statement:"2<3 与 5>4"}});
  await start();
  await tap("questions");
  await tap("detail","q4");
  assert.equal(page.data.edu.statement,"2<3 与 5>4");
  assert.equal(page.data.edu.source.ref.quote,text.quote);
});

test("stale and unversioned controls cannot act on a later card or selection",async()=>{
  const {start,page,tap,calls} = learningHost();
  await start();
  const original = page.data.edu.stamp;
  await tap("detail","a");
  for (const stamp of [original,undefined]) await page.educate({currentTarget:{dataset:{action:"exclude",stamp}},detail:{}});
  assert.equal(calls.filter(c=>c.request).length,0);
});

function imageHost(exit) {
  const removed = [];
  const h = learningHost({
    [root+"/questions?revision=1"]:list({question_id:"q2",reading_order:2}),
    [root+"/questions/q2?revision=1"]:{batch_id:batch.batch_id,question_id:"q2",revision:1,proposal_revision:2,reading_order:2},
    [root+"/questions/q2/sources?revision=1"]:list(first),
    [root+"/questions/q2/sources/s2/preview?revision=1"]:{location:{download_path:"/submissions/test"},expires_in:15}
  },{api:{downloadPreview:async()=>"tmp/synthetic",removePreview:f=>removed.push(f)}});
  return async()=>{
    await h.start();
    await h.tap("detail","a");
    await h.tap("write");
    await h.tap("back");
    await h.tap("questions");
    await h.tap("detail","q2");
    const owner = h.page.eduHost;
    assert.equal(h.page.data.edu.image,"tmp/synthetic");
    assert.doesNotThrow(()=>h.page[exit]());
    assert.equal(h.page.data.edu,null);
    assert.equal(owner.media,"");
    assert.deepEqual(removed,["tmp/synthetic"]);
    assert.equal(h.timers.size,0);
    h.page.onUnload();
    assert.equal(removed.length,1);
  };
}
for (const exit of ["onHide","onUnload"]) test("R1-01 leaving edit then question image cleans exactly once on "+exit,imageHost(exit));

const http = statusCode => { throw Object.assign(new Error("synthetic"),{statusCode}); };
for (const status of [409,422]) test("R1-02 failed draft PUT "+status+" preserves comparison, different actor cannot recover",async()=>{
  const h = learningHost({[root+"/aggregates/a/draft"]:()=>http(status)});
  await h.start();
  await h.tap("detail","a");
  await h.tap("write");
  await h.tap("goal",null,"原本修改");
  await h.tap("edit");
  h.routes[root+"/aggregates/a?revision=1"]={...card,draft_revision:2};
  h.routes[root+"/aggregates?revision=1"]=list({...card,draft_revision:2});
  await h.page.load();
  assert.equal(h.page.data.edu.previousGoal,"原本修改");
  assert.ok(!h.page.data.edu.defined);
  h.page.onHide();
  h.app.globalData.localActorId="changed";
  await h.page.onShow();
  assert.ok(!h.page.educationEdit);
  assert.equal(h.page.data.edu,null);
});

test("R1-02 independent definition reason stays separate and permission loss purges it",async()=>{
  const h = learningHost({[root+"/aggregates/a?revision=1"]:{...card,candidates:[{candidate_id:"c"}]},
    [root+"/confirm"]:()=>http(409)});
  await h.start();
  await h.tap("detail","a");
  await h.tap("reason",null,"不同义项");
  await h.tap("define");
  await h.tap("confirm");
  await h.page.load();
  assert.equal(h.page.data.edu.reason,"不同义项");
  assert.equal(h.page.data.edu.defined,false);
  h.page.onHide();
  h.routes["/capabilities"]=()=>http(403);
  await h.page.onShow();
  assert.ok(!h.page.educationEdit);
  assert.equal(h.page.data.edu,null);
});

const onePick={selection_token:"k".repeat(43),range_digest:candidates.snapshot,revision:1,progress_revision:4,
  coverage_revision:7,count:1,next_count:1,expires_at:"2099-01-01T00:00:00Z"};
const oneReceipt={...saved,operation_id:"fixture-key",state:"committed",remaining:0,items:[{...accepted,item_id:"x"}]};
async function backfillHost(extra={}) {
  const h=learningHost({
    "/progress":list({...progress,progress_id:"p",book:{book:{subject:"语文"}}}),
    "/progress/p/candidates?revision=4":{...candidates,eligible_count:1,...list({candidate_id:"x",coverage:"missing"})},
    "/progress/p/selections":onePick, "/progress/p/confirm":oneReceipt,...extra});
  await h.start("progress");
  await h.tap("candidates","p");
  await h.tap("pick","x");
  await h.tap("select");
  await h.tap("date",null,"2026-01-01");
  await h.tap("review",null,true);
  return h;
}
test("R1-03 backfill hidden on timeout first reads receipt then offers exact private replay only for 404",async()=>{
  const path="/progress/p/confirm";
  const h=await backfillHost({[path]:()=>http(503),"/receipts/fixture-key":()=>http(404)});
  await h.tap("backfill");
  const command=h.calls.at(-1).request;
  h.page.onHide();
  assert.equal(h.page.data.edu,null);
  h.routes[path]=oneReceipt;
  await h.page.onShow();
  assert.ok(h.calls.some(c=>c.path==="/receipts/fixture-key"));
  assert.equal(h.calls.filter(c=>c.path===path).length,1);
  assert.equal(h.page.data.edu.retry,true);
  assert.equal(h.page.data.edu.review,true);
  assert.equal(h.page.data.edu.day,"2026-01-01");
  assert.ok(!JSON.stringify(h.page.data).includes(onePick.selection_token));
  await h.tap("replay");
  assert.equal(h.calls.filter(c=>c.path===path)[1].request,command);
  assert.equal(h.page.data.edu.saved,1);
});
test("R1-03 delayed backfill can recover accepted receipt without a new write",async()=>{
  const h=await backfillHost({"/progress/p/confirm":()=>http(503),"/receipts/fixture-key":oneReceipt});
  await h.tap("backfill");
  h.page.onHide();
  await h.page.onShow();
  assert.equal(h.page.data.edu.saved,1);
  assert.equal(h.calls.filter(c=>c.path==="/progress/p/confirm").length,1);
});
test("R1-04 selection for x cannot accept receipt for a even with same operation key",async()=>{
  const h=await backfillHost({"/progress/p/confirm":{...oneReceipt,items:[accepted]}});
  await h.tap("backfill");
  assert.equal(h.page.data.edu.saved,undefined);
  assert.ok(h.page.data.edu.message);
});
test("R1-04 cancelled result keeps rejection cause and unknown count remains unknown",async()=>{
  const h=learningHost({"/receipts/auto-A001":{...saved,state:"cancelled",remaining:0,
    items:[{item_id:"a",state:"rejected",issue:"selection_conflict"}]},
    [root+"/receipts?revision=1&limit=50"]:list({...roots.items[0],state:"cancelled"}),
    [root]:{...batch,remaining:0,continuation:{remaining_unknown:true}}});
  await h.start();
  assert.notEqual(h.page.data.edu.remaining,0);
  await h.tap("receipts");
  await h.tap("receipt","auto-A001");
  assert.equal(h.page.data.edu.saved,0);
  assert.match(h.page.data.edu.issues[0],/选择|冲突/);
});
test("R1-04 successful learning refreshes authoritative batch phase and remainder",async()=>{
  const h=learningHost({[root+"/confirm"]:()=>{h.routes[root]={...batch,phase:"committed",remaining:0};return {...oneReceipt,items:[accepted]};}});
  await h.start();
  await h.tap("detail","a");
  await h.tap("define");
  await h.tap("confirm");
  assert.equal(h.page.data.edu.remaining,0);
  assert.notEqual(h.page.data.edu.phase,"待家长核对");
});
test("R1-05 aggregate points are independent of first member content, one bounded page at a time",async()=>{
  const merged={...card,focus_count:21,member_count:2};
  const point=(code)=>({code,name:"考点"+code,rule:"规则"+code,source_ids:["s5"],support_group:"g"});
  const path=root+"/aggregates/a/points?revision=1";
  const h=learningHost({[root+"/aggregates/a?revision=1"]:merged,
    [path]:{...list(...ids(20).map(point)),next_cursor:"b+"},[path+"&cursor=b%2B"]:list(point("21"))});
  await h.start();
  await h.tap("detail","a");
  assert.equal(h.page.data.edu.points?.length,20);
  assert.equal(h.calls.filter(c=>c.path.startsWith(path)).length,1);
  await h.tap("morePoints");
  assert.equal(h.page.data.edu.points.length,1);
  assert.equal(h.page.data.edu.points[0].name,"考点21");
});
test("R1-06 historical evidence on a different revision never asks current material for a preview",async()=>{
  const h=learningHost({"/occurrences/o/sources":list({batch_id:"batch-a",revision:2,question_id:"q2",source_id:"s2",occurrence_id:"o"})});
  await h.start();
  await h.tap("receipts");
  await h.tap("receipt","auto-A001");
  await h.tap("evidence",0);
  assert.equal(h.page.data.edu.source.state,"missing");
  assert.ok(!h.calls.some(c=>c.path.includes("/questions/")));
});
test("R1-07 viewer can open authorized learning result without an editor path",async()=>{
  const urls=[];
  const {page}=hostPage("pages/records/index.js",()=>({latest_submission_id:batch.batch_id}),
    {globalData:{currentMember:{id:"v",role:"viewer"}},wx:{navigateTo:({url})=>urls.push(url)},
      api:{education:async(_,path)=>path==="/capabilities"?{...caps,writable:false}:batch}});
  page.setData({canWrite:false,childId:"child"});
  await page.loadIntake(page.loadId);
  assert.equal(page.data.educationId,batch.batch_id);
  page.openResult();
  assert.match(urls[0],/education=learning/);
  assert.equal(page.data.autoEnabled,false);
});
test("R1-08 Shanghai dates separate occurrence from creation at the year boundary",async()=>{
  const h=learningHost({[root]:{...batch,occurred_at:"2025-12-31T15:59:00Z",created_at:"2025-12-31T16:00:00Z"}});
  await h.start();
  assert.equal(h.page.data.edu.time,"2025-12-31 23:59");
  assert.equal(h.page.data.edu.created,"2026-01-01 00:00");
});

test("R1-01 cancel discard stays in edit, approve discard resets all fields and text source is also cleared",async()=>{
  let discard=false;
  const h=learningHost({}, {wx:{showModal:({success})=>success({confirm:discard})}});
  await h.start();
  await h.tap("detail","a");
  await h.tap("write");
  await h.tap("goal",null,"临时修改");
  await h.tap("back");
  assert.equal(h.page.data.edu.goal,"临时修改");
  discard=true;
  await h.tap("back");
  assert.equal(h.page.data.edu.writing,false);
  assert.equal(h.page.data.edu.goal,"");
  await h.tap("detail","a");
  await h.tap("source");
  assert.equal(h.page.data.edu.source.ref.quote,"认读");
  h.app.selectChild("other");
  h.page.onHide();
  assert.equal(h.page.data.edu,null);
  assert.ok(!h.page.educationEdit);
});

test("R1-02 interrupted content continuation cannot lose reason or automatically consent when reloaded",async()=>{
  const h=learningHost({[root+"/aggregates/a?revision=1"]:{...card,candidates:[{candidate_id:"c"}]},
    "/content/id?part=1":item(contents.hanzi,{part_count:2}).view,
    "/content/id?part=2":()=>http(503)});
  await h.start();
  await h.tap("detail","a");
  await h.tap("reason",null,"另一种含义");
  await h.tap("part");
  h.routes["/content/id?part=1"]=()=>http(503);
  await h.page.load();
  h.routes["/content/id?part=1"]=item(contents.hanzi,{part_count:2}).view;
  await h.page.load();
  assert.equal(h.page.data.edu.reason,"另一种含义");
  assert.equal(h.page.data.edu.defined,false);
  assert.ok(!h.calls.some(c=>c.request));
});

async function multiPickHost(count, extra) {
  const h=learningHost({
    "/progress":list({...progress,progress_id:"p",book:{book:{subject:"数学"}}}),
    "/progress/p/candidates?revision=4":{...candidates,eligible_count:count,...list({candidate_id:"x",coverage:"missing"})},
    "/progress/p/selections":{...onePick,count,next_count:Math.min(count,100)},
    "/progress/p/confirm":()=>http(503),...extra});
  await h.start("progress");
  await h.tap("candidates","p");
  await h.tap("all");
  await h.tap("select");
  await h.tap("date",null,"2026-01-01");
  return h;
}
const acceptedRows = n=>ids(n).map(item_id=>({...accepted,item_id}));
test("R1-03 partial first 20 verify before same-key continuation; remaining 23 still need separate consent", async()=>{
  const path="/progress/p/confirm";
  const h=await multiPickHost(123,{"/receipts/fixture-key":{...oneReceipt,state:"partial",items:acceptedRows(20),remaining:80}});
  await h.tap("backfill");
  const original=h.calls.at(-1).request;
  h.page.onHide();
  await h.page.onShow();
  assert.equal(h.page.data.edu.saved,20);
  assert.equal(h.page.data.edu.retry,true);
  assert.equal(h.calls.filter(c=>c.path===path).length,1);
  h.routes[path]={...oneReceipt,revision:6,items:acceptedRows(100),remaining:23,
    next_selection:{...onePick,selection_token:"n".repeat(43),revision:2,count:23,next_count:23}};
  await h.tap("replay");
  assert.equal(h.calls.at(-1).request,original);
  assert.equal(h.page.data.edu.count,23);
  h.page.onHide();
  await h.page.onShow();
  assert.equal(h.page.data.edu.count,23);
  assert.equal(h.page.data.edu.retry,false);
  assert.equal(h.calls.filter(c=>c.path===path).length,2);
  assert.ok(!JSON.stringify(h.page.data).includes("n".repeat(43)));
});

test("R1-03 expired choice can restart without a stuck selection; viewer and changed actor cannot recover",async()=>{
  const h=await backfillHost({"/progress/p/selections":{...onePick,expires_at:"2020-01-01T00:00:00Z"}});
  await h.tap("backfill");
  assert.equal(h.calls.filter(c=>c.path==="/progress/p/confirm").length,0);
  await h.page.load();
  assert.ok(!h.page.data.edu.count && !h.page.data.edu.locked);
  for (const change of [x=>{x.app.globalData.localActorId="new";},x=>{x.routes["/capabilities"]={...caps,writable:false};}]) {
    const old=await backfillHost({"/progress/p/confirm":()=>http(503)});
    await old.tap("backfill");
    old.page.onHide();
    change(old);
    await old.page.onShow();
    assert.ok(!old.page.backfillDraft);
    assert.ok(!old.page.eduHost?.selection);
    assert.ok(!old.calls.some(c=>c.path==="/receipts/fixture-key"));
  }
});

test("R1-04 impossible partial chunks and explicitly excluded items are never reported as saved",async()=>{
  for (const response of [{...oneReceipt,state:"partial",items:acceptedRows(19),remaining:81},
    {...oneReceipt,items:acceptedRows(99),remaining:1}]) {
    const h=await multiPickHost(100,{"/progress/p/confirm":response});
    await h.tap("backfill");
    assert.equal(h.page.data.edu.saved,undefined);
    await h.page.load();
    assert.ok(!h.page.data.edu.count);
  }
});
test("R1-05 stale point cursor blocks confirmation until review, preserving duplicate support groups",async()=>{
  const path=root+"/aggregates/a/points?revision=1";
  const point = {code:"p",support_group:"group",name:"例",rule:"规则",source_ids:["s5"]};
  const h=learningHost({[root+"/aggregates/a?revision=1"]:{...card,member_count:2,focus_count:21},
    [path]:{...list(...Array(20).fill(point)),next_cursor:"more"},
    [path+"&cursor=more"]:{...list(point),snapshot:"other"}});
  await h.start();
  await h.tap("detail","a");
  assert.equal(h.page.data.edu.points.length,20);
  assert.equal(h.page.data.edu.pointsLeft,1);
  await h.tap("define");
  await h.tap("confirm");
  await h.tap("morePoints");
  assert.equal(h.page.data.edu.locked,true);
  assert.ok(!h.calls.some(c=>c.request));
});

test("R1-04 all-except refuses any returned excluded candidate, even for a valid-sized receipt",async()=>{
  const h=learningHost({
    "/progress":list({...progress,progress_id:"p",book:{book:{subject:"语文"}}}),
    "/progress/p/candidates?revision=4":{...candidates,eligible_count:2,...list({candidate_id:"x",coverage:"missing"},{candidate_id:"y",coverage:"missing"})},
    "/progress/p/selections":onePick, "/progress/p/confirm":oneReceipt});
  await h.start("progress");
  await h.tap("candidates","p");
  await h.tap("all");
  await h.tap("pick","x");
  await h.tap("select");
  await h.tap("date",null,"2026-01-01");
  await h.tap("backfill");
  assert.equal(h.page.data.edu.saved,undefined);
  assert.ok(h.page.data.edu.locked);
});

test("R1-04 resumed lines must preserve original item identities before displaying their result",async()=>{
  const h=learningHost({"/receipts/auto-A001/actions":{...oneReceipt,operation_id:"auto-A001",revision:3}});
  await h.start();
  await h.tap("receipts");
  await h.tap("receipt","auto-A001");
  await h.tap("resume");
  assert.equal(h.page.data.edu.locked,true);
  assert.notEqual(h.page.data.edu.result,"保存完成");
});

test("R1-05 exact 20 points keep original bindings for goal PUT, no duplicated first-member points",async()=>{
  const points = ids(20).map(code=>({code,name:code,rule:"规则",source_ids:["s5"],support_group:"g"}));
  const h=learningHost({[root+"/aggregates/a?revision=1"]:{...card,focus_count:20},
    "/content/id?part=1":item(contents.hanzi,{observed_points:points}).view,
    [root+"/aggregates/a/points?revision=1"]:list(...points),[root+"/aggregates/a/draft"]:batch});
  await h.start();
  await h.tap("detail","a");
  assert.equal(h.page.data.edu.points.length,20);
  assert.equal(h.page.data.edu.pointsLeft,0);
  assert.equal(h.page.data.edu.content.view.observed_points.length,0);
  assert.equal(h.page.data.edu.points[0].source_ids,undefined);
  await h.tap("write");
  await h.tap("goal",null,"学习目标");
  await h.tap("edit");
  assert.deepEqual(h.calls.find(c=>c.request).request.data.edit.focus,points);
});
test("R1-01 a late private preview is released when child changes while it downloads",async()=>{
  const removed=[];
  let release,started;
  const waiting=new Promise(resolve=>{started=resolve;});
  const h=learningHost({
    [root+"/questions?revision=1"]:list({question_id:"q2",reading_order:2}),
    [root+"/questions/q2?revision=1"]:{batch_id:batch.batch_id,question_id:"q2",revision:1,proposal_revision:2,reading_order:2},
    [root+"/questions/q2/sources?revision=1"]:list(first),
    [root+"/questions/q2/sources/s2/preview?revision=1"]:{location:{download_path:"/submissions/test"},expires_in:15}
  },{api:{downloadPreview:()=>new Promise(resolve=>{release=resolve;started();}),removePreview:f=>removed.push(f)}});
  await h.start();
  await h.tap("questions");
  const request=h.tap("detail","q2");
  await waiting;
  h.app.selectChild("other");
  release("tmp/delayed");
  await request;
  assert.deepEqual(removed,["tmp/delayed"]);
  assert.equal(h.page.data.edu,null);
});

const agg = root+"/aggregates", rowsURL=agg+"?revision=1";
const cardB = {...card,aggregate_id:"b",name:"B"};
async function conflictHost(field,across=false) {
  const h=learningHost({
    [rowsURL]:list(card,cardB),[agg+"/b?revision=1"]:cardB,
    [agg+"/a?revision=1"]:{...card,candidates:[{candidate_id:"c"}]},
    [agg+"/a/draft"]:()=>http(409), [root+"/confirm"]:()=>http(409)});
  await h.start();
  await h.tap("detail","a");
  if (field==="goal") await h.tap("write");
  await h.tap(field,null,"A的原修改");
  if (field==="reason") await h.tap("define");
  await h.tap(field==="goal"?"edit":"confirm");
  assert.equal(h.page.data.edu.locked,true);
  const changed={...card,draft_revision:1,candidates:[{candidate_id:"c"}]};
  h.routes[agg+"/a?revision=1"]=changed;
  h.routes[rowsURL]=across?{...list(cardB),next_cursor:"more"}:list(changed,cardB);
  h.routes[rowsURL+"&cursor=more"]=list(changed);
  await h.page.load();
  return h;
}
for (const field of ["goal","reason"]) test("R2-02 "+field+" comparison never appears on a different aggregate or after saving the replacement",async()=>{
  const h=await conflictHost(field,true);
  await h.tap("detail","b");
  assert.ok(!JSON.stringify(h.page.data.edu).includes("A的原修改"));
  await h.tap("back");
  await h.tap("more");
  await h.tap("detail","a");
  assert.equal(h.page.data.edu[field==="goal"?"previousGoal":"previousReason"],"A的原修改");
  h.routes[agg+"/a/draft"]={...batch,decision_revision:1};
  h.routes[agg+"/a?revision=1"]={...card,draft_revision:2};
  h.routes[rowsURL]=list({...card,draft_revision:2},cardB);
  h.routes[root+"/confirm"]={...oneReceipt,items:[accepted]};
  if (field==="goal") await h.tap("write");
  await h.tap(field,null,"本次决定");
  if (field==="reason") await h.tap("define");
  await h.tap(field==="goal"?"edit":"confirm");
  await h.page.load();
  await h.tap("detail","a");
  assert.ok(!JSON.stringify(h.page.data.edu).includes("A的原修改"));
  assert.ok(!h.page.educationEdit);
});
test("R2-02 discard only the current comparison, then do not revive it after hiding",async()=>{
  const h=await conflictHost("goal");
  if (!h.page.data.edu.detail) await h.tap("detail","a");
  assert.equal(h.page.data.edu.previousGoal,"A的原修改");
  await h.tap("discard");
  assert.ok(!h.page.data.edu.previousGoal);
  h.page.onHide();await h.page.onShow();
  assert.ok(!h.page.educationEdit && !JSON.stringify(h.page.data.edu).includes("A的原修改"));
});
for (const status of [404,422]) test("R2-02 member denial or invalid cursor clears prior edit and cached pages "+status,async()=>{
  const h=await conflictHost("goal");
  if (!h.page.data.edu.detail) await h.tap("detail","a");
  const members=agg+"/a/members?revision=1";
  h.routes[members]=status===404?()=>http(404):{...list({...text,revision:1,reading_order:1}),next_cursor:"old"};
  h.routes[members+"&cursor=old"]=()=>http(422);
  await h.tap("source");
  if (status===422) await h.tap("next");
  assert.equal(h.page.eduHost,null);
  assert.equal(h.page.data.edu,null);
  assert.ok(!h.page.educationEdit);
});
test("R2-02 old aggregate cursor 422 cannot retain the prior list",async()=>{
  const h=learningHost({[rowsURL]:{...list(card),next_cursor:"old"},[rowsURL+"&cursor=old"]:()=>http(422)});
  await h.start();
  await h.tap("more");
  assert.equal(h.page.eduHost,null);
  assert.equal(h.page.data.edu,null);
});
test("R2-02 clear edits on lost capabilities before a failed second read",async()=>{
  const h=learningHost();
  await h.start();
  await h.tap("detail","a");
  await h.tap("write");
  await h.tap("goal",null,"修改");
  h.page.onHide();
  h.routes["/capabilities"]={...caps,writable:false};
  h.routes[root]=()=>http(503);
  await h.page.onShow();
  assert.ok(!h.page.educationEdit && !h.page.data.edu);
});
const completed100={...oneReceipt,items:acceptedRows(100),remaining:23,revision:6};
const partial20={...oneReceipt,state:"partial",items:acceptedRows(20),remaining:80,revision:2};
const progressConfirm="/progress/p/confirm";
test("R2-03 signed tail absent after a checked replay preserves history and offers a fresh unselected difference",async()=>{
  const h=await multiPickHost(123,{"/receipts/fixture-key":completed100});
  await h.tap("backfill");
  h.page.onHide();await h.page.onShow();
  assert.equal(h.page.data.edu.retry,true);
  h.routes[progressConfirm]=completed100;
  await h.tap("replay");
  assert.equal(h.page.data.edu.saved,100);
  assert.equal(h.page.data.edu.left,23);
  assert.equal(h.page.data.edu.retry,false);
  assert.ok(!h.page.eduHost.pending && !h.page.eduHost.selection);
  h.page.onHide();await h.page.onShow();
  assert.equal(h.page.data.edu.saved,100);
  assert.equal(h.page.data.edu.restart,true);
  await h.tap("restart");
  await h.tap("candidates","p");
  assert.equal(h.page.data.edu.chosen,0);
  assert.equal(h.page.data.edu.review,false);
  assert.equal(h.page.data.edu.day,"");
  assert.equal(h.calls.filter(c=>c.path===progressConfirm).length,2);
  assert.equal(h.calls.filter(c=>c.path==="/progress").length,2);
});
test("R2-03 lost cancellation reply can only replay cancellation with original command",async()=>{
  const path="/progress/p/selections/cancel";
  const h=await backfillHost({[path]:()=>http(503)});
  await h.tap("undo");
  const original=h.calls.at(-1).request;
  h.page.onHide();await h.page.onShow();
  assert.equal(h.page.data.edu.retry,true);
  await h.tap("backfill");
  await h.tap("undo");
  assert.ok(!h.calls.some(c=>c.path===progressConfirm || c.path.startsWith("/receipts/")));
  h.routes[path]={cancelled:true,revision:1};
  await h.tap("replay");
  const cancels=h.calls.filter(c=>c.path===path);
  assert.equal(cancels.length,2);
  assert.equal(cancels[1].request,original);
  assert.ok(!h.page.data.edu.count && !h.page.backfillDraft);
});
for (const key of ["item_id","commit_id","record_id","knowledge_id","occurrence_id","review_id","digest","order","short"]) {
  test("R2-04 partial rows pin "+key+" through hidden recovery and full replay",async()=>{
    const h=await multiPickHost(123,{"/receipts/fixture-key":partial20});
    await h.tap("backfill");
    h.page.onHide();await h.page.onShow();
    assert.equal(h.page.data.edu.saved,20);
    const rows=acceptedRows(100);
    const response={...completed100,items:rows};
    if (key==="digest") response.payload_digest="e".repeat(64);
    else if (key==="order") [rows[0],rows[1]]=[rows[1],rows[0]];
    else if (key==="short") response.items=rows.slice(0,19);
    else rows[0][key]="changed";
    h.routes[progressConfirm]=response;
    await h.tap("replay");
    assert.equal(h.page.data.edu.saved,20);
    assert.equal(h.page.data.edu.locked,true);
  });
}
for (const key of ["commit_id","record_id","knowledge_id","review_id","digest"]) {
  test("R2-04 learning resume cannot rewrite "+key,async()=>{
    const v={...saved,revision:3,state:"committed",remaining:0,items:[{...accepted},{...accepted,item_id:"b"}]};
    if (key==="digest") v.payload_digest="e".repeat(64);
    else v.items[0][key]="changed";
    const h=learningHost({"/receipts/auto-A001/actions":v});
    await h.start();await h.tap("receipts");await h.tap("receipt","auto-A001");await h.tap("resume");
    assert.equal(h.page.data.edu.locked,true);
    assert.equal(h.page.data.edu.saved,1);
  });
}

test("R2-02 previous comparison survives a second unsaved attempt and reload on the same aggregate",async()=>{
  const h=await conflictHost("goal");
  await h.tap("write");
  await h.tap("goal",null,"下一次修改");
  h.page.onHide();
  await h.page.onShow();
  assert.equal(h.page.data.edu.goal,"下一次修改");
  assert.equal(h.page.data.edu.previousGoal,"A的原修改");
  h.routes["/capabilities"]={...caps,writable:false};
  h.routes[rowsURL]=list(cardB);
  await h.page.load();
  assert.equal(h.page.eduHost.edits.size,0);
  assert.ok(!h.page.educationEdit);
  assert.ok(!JSON.stringify(h.page.data.edu).includes("修改"));
});

test("R2-03 valid fresh operation after checked expiry keeps prior history separate",async()=>{
  const h=await multiPickHost(123,{"/receipts/fixture-key":completed100});
  await h.tap("backfill");
  h.page.onHide();await h.page.onShow();
  h.routes[progressConfirm]=completed100;
  await h.tap("replay");
  assert.equal(h.page.data.edu.restart,true);
  await h.tap("restart");
  h.routes["/progress/p/candidates?revision=4"]={...candidates,eligible_count:1,...list({candidate_id:"x",coverage:"missing"})};
  await h.tap("candidates","p");
  assert.equal(h.page.data.edu.saved,100);
  await h.tap("pick","x");
  h.routes["/progress/p/selections"]={...onePick,selection_token:"r".repeat(43)};
  await h.tap("select");
  assert.equal(h.page.data.edu.count,1);
  assert.equal(h.page.data.edu.day,"");
  assert.equal(h.page.data.edu.review,false);
  assert.ok(!JSON.stringify(h.page.data).includes("r".repeat(43)));
});
test("R2-03 timeout while replaying does not allow a shorter next GET to replace already known rows",async()=>{
  const h=await multiPickHost(123,{"/receipts/fixture-key":{...partial20,revision:3,items:acceptedRows(40),remaining:60}});
  await h.tap("backfill");
  h.page.onHide();await h.page.onShow();
  assert.equal(h.page.data.edu.saved,40);
  await h.tap("replay");
  h.page.onHide();
  h.routes["/receipts/fixture-key"]=partial20;
  await h.page.onShow();
  assert.equal(h.page.data.edu.saved,40);
  assert.equal(h.page.data.edu.locked,true);
});
test("R2-04 rereading the same root cannot silently change the payload digest",async()=>{
  const h=learningHost();
  await h.start();await h.tap("receipts");await h.tap("receipt","auto-A001");
  h.routes["/receipts/auto-A001"]={...saved,payload_digest:"e".repeat(64)};
  await h.tap("receipt","auto-A001");
  assert.equal(h.page.data.edu.locked,true);
  assert.equal(h.page.eduHost.receipt.payload_digest,saved.payload_digest);
});
test("R2-04 valid next 23 use a new operation and no prefix from the completed 100",async()=>{
  const keys=["select-original","first-key","second-key"];
  const h=learningHost({
    "/progress":list({...progress,progress_id:"p",book:{book:{subject:"数学"}}}),
    "/progress/p/candidates?revision=4":{...candidates,eligible_count:123,...list({candidate_id:"x",coverage:"missing"})},
    "/progress/p/selections":{...onePick,count:123,next_count:100},
    [progressConfirm]:{...completed100,operation_id:"first-key",next_selection:{...onePick,revision:2,
      next_count:23,count:23,selection_token:"y".repeat(43)}}
  },{api:{newIdempotencyKey:()=>keys.shift()}});
  await h.start("progress");
  await h.tap("candidates","p");await h.tap("all");await h.tap("select");
  await h.tap("date",null,"2026-01-01");await h.tap("backfill");
  assert.equal(h.page.data.edu.count,23);
  h.routes[progressConfirm]={...oneReceipt,operation_id:"second-key",payload_digest:"f".repeat(64),
    items:acceptedRows(123).slice(100)};
  await h.tap("backfill");
  assert.equal(h.page.data.edu.saved,23);
  assert.equal(h.page.data.edu.left,0);
  assert.equal(h.calls.at(-1).request.idempotencyKey,"second-key");
  assert.equal(h.calls.at(-1).request.data.selection_token,"y".repeat(43));
});
