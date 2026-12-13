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
  }, { Date: options.Date, api: options.api, wx: { showToast({ title }) { toasts.push(title); } } });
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

test("a typed zero-acceptance rejection allows manual input without resubmitting", async () => {
  const env = fixture({ submit: async () => {
    throw Object.assign(new Error("当前未启用识别并保存，请使用手动确认"),
      { statusCode: 409, code: "automatic_intake_disabled" });
  } });
  const navigation = [];
  env.wx.navigateTo = ({ url }) => navigation.push(url);
  await env.page.load();
  env.page.setData({ text: "原批内容", hasText: true });
  await env.page.save();
  const instant = env.writes[0].data.occurred_at;
  assert.equal(env.page.data.autoEnabled, false);
  await env.page.manualEntry();
  assert.equal(env.writes.length, 1);
  assert.match(navigation[0], /manual=1.*current=1/);
  assert.equal(env.app.globalData.manualLearningIntent.occurredAt, instant);
  assert.equal(env.app.globalData.manualLearningIntent.text, "原批内容");
});

test("a definitively rejected automatic batch retries as confirmation-required with its original instant", async () => {
  let calls = 0;
  let keys = 0;
  const env = fixture({ api: { newIdempotencyKey: () => `retry-${++keys}` }, submit: async () => {
    if (++calls === 1) throw Object.assign(new Error("关闭"),
      { statusCode: 409, code: "automatic_intake_disabled" });
    return { id: "entry", child_id: "child", state: "queued" };
  } });
  await env.page.load();
  env.page.setData({ text: "原批内容", hasText: true });
  await env.page.save();
  await env.page.save();
  assert.equal(env.writes.length, 2);
  assert.equal(env.writes[1].data.save_intent, undefined);
  assert.equal(env.writes[1].data.occurred_at, env.writes[0].data.occurred_at);
  assert.notEqual(env.writes[1].idempotencyKey, env.writes[0].idempotencyKey);
});

test("a generic conflict cannot unlock an unknown submitted batch", async () => {
  const env = fixture({ submit: async () => {
    throw Object.assign(new Error("当前未启用识别并保存，请使用手动确认"),
      { statusCode: 409, code: "conflict" });
  } });
  const navigation = [];
  env.wx.navigateTo = ({ url }) => navigation.push(url);
  await env.page.load();
  env.page.setData({ text: "原批内容", hasText: true });
  await env.page.save();
  await env.page.manualEntry();
  assert.deepEqual(env.writes[1], env.writes[0]);
  assert.equal(navigation.length, 0);
  assert.equal(env.page.learningBatch.sent, true);
});

test("a newly entered batch takes its actual submission instant after a Shanghai midnight", async () => {
  let now = Date.parse("2026-12-12T15:58:18.000Z");
  class Clock extends Date {
    constructor(...args) { super(...(args.length ? args : [now])); }
    static now() { return now; }
  }
  const { page, writes } = fixture({ Date: Clock });
  await page.load();
  page.setData({ text: "今天认识分数", hasText: true });
  now = Date.parse("2026-12-12T16:01:23.000Z");
  await page.save();
  assert.equal(writes[0].data.occurred_at, "2026-12-12T16:01:23.000Z");
});

test("an ambiguous failed submission keeps its original instant and key across midnight", async () => {
  let now = Date.parse("2026-12-12T15:59:12.000Z");
  class Clock extends Date {
    constructor(...args) { super(...(args.length ? args : [now])); }
    static now() { return now; }
  }
  const { page, writes } = fixture({ Date: Clock, submit: async () => { throw new Error("提交响应丢失"); } });
  await page.load();
  page.setData({ text: "今天学习拼音", hasText: true });
  await page.save();
  now = Date.parse("2026-12-12T16:01:30.000Z");
  await page.save();
  assert.equal(writes.length, 2);
  assert.equal(writes[0].data.occurred_at, "2026-12-12T15:59:12.000Z");
  assert.equal(writes[1].data.occurred_at, writes[0].data.occurred_at);
  assert.equal(writes[1].idempotencyKey, writes[0].idempotencyKey);
});

test("a local failure exposes standalone manual input before any submission request", async () => {
  const env = fixture();
  const navigation=[];
  env.wx.navigateTo = value => navigation.push(value.url);
  await env.page.load();
  env.page.setData({ text:"学习了分与合", hasText:true, photos:["missing"] });
  env.page.croppedPhotos=["missing"];
  env.wx.getFileInfo=({fail})=>fail();
  await env.page.save();
  assert.equal(env.page.data.submittedId, "");
  assert.match(env.page.data.submitError, /失效/);
  assert.equal(env.writes.length,0);
  await env.page.manualEntry();
  assert.match(navigation[0], /manual=1.*current=1/);
  const intent=env.app.globalData.manualLearningIntent;
  assert.equal(intent.text,"学习了分与合");
  assert.ok(Number.isFinite(Date.parse(intent.occurredAt)));
  const manual=loadPage("pages/record-detail/index.js", async (path,options) => {
    if (!options) return [{id:"math",name:"数学",kind:"learning"}];
    return {id:"manual",input_revision:1,saved_count:1,save_state:"saved",processing_phase:"saved"};
  },{globalData:{manualLearningIntent:intent}});
  await manual.page.onLoad({manual:"1",child:"child",current:"1"});
  assert.equal(manual.page.data.intakeText,intent.text);
  assert.equal(manual.page.intakeCurrentTime,intent.occurredAt);
  assert.equal(manual.app.globalData.manualLearningIntent,undefined);
  env.app.globalData.familyId="changed";
  await manual.page.intakeSaveManual();
  assert.equal(manual.page.data.canWrite,false);
});

test("lost accepted text response recovers the original key before manual takeover", async () => {
  let calls=0;
  const env=fixture({submit:async()=>{
    if (++calls===1) throw new Error("提交响应丢失");
    return {id:"original",child_id:"child",input_revision:1,state:"queued",save_state:"processing"};
  }});
  const navigation=[];
  env.wx.navigateTo=({url})=>navigation.push(url);
  await env.page.load();
  env.page.setData({text:"原批内容",hasText:true});
  await env.page.save();
  env.page.setField({currentTarget:{dataset:{field:"text"}},detail:{value:"家长修改内容"}});
  await Promise.all([env.page.manualEntry(),env.page.manualEntry()]);
  assert.equal(env.writes.length,2);
  assert.deepEqual(env.writes[1],env.writes[0]);
  assert.deepEqual(navigation,["/pages/submission/confirm?id=original&manual=1"]);
  assert.equal(env.app.globalData.manualLearningIntent.targetSubmissionId,"original");
  assert.equal(env.app.globalData.manualLearningIntent.text,"家长修改内容");
  const writes=[];
  const manual=loadPage("pages/submission/confirm.js",async(path,options)=>{
    if (options) {writes.push({path,...options});return {id:"original",input_revision:2,save_state:"saved"};}
    if (path.endsWith("/subjects")) return [{id:"math",name:"数学",kind:"learning"}];
    return {id:"original",child_id:"child",input_revision:1,resolution_id:"r",state:"queued",input_text:"原批内容"};
  },{globalData:{manualLearningIntent:env.app.globalData.manualLearningIntent}});
  manual.page.setData({id:"original",manual:true});
  await manual.page.load();
  assert.equal(manual.page.data.intakeText,"家长修改内容");
  assert.equal(manual.app.globalData.manualLearningIntent,undefined);
  await manual.page.intakeSaveManual();
  assert.equal(writes[0].path,"/submissions/original/manual-learning");
  assert.equal(writes[0].data.expected_input_revision,1);
  assert.equal(writes[0].data.resolution_id,"r");
  assert.equal(writes[0].data.input_text,"家长修改内容");
  assert.equal(writes[0].data.occurred_at,undefined);
});

test("lost accepted photo response replays the same photo key without a second batch", async () => {
  const uploads=[];
  const env=fixture({api:{uploadSubmission:async(path,fields,progress,key)=>{
    uploads.push({path,fields,key});
    if (uploads.length===1) throw new Error("照片提交响应丢失");
    return {id:"photo-original",child_id:"child",input_revision:1,awaiting_upload:false,state:"queued"};
  }}});
  const navigation=[];
  env.wx.navigateTo=({url})=>navigation.push(url);
  await env.page.load();
  env.page.setData({photos:["photo"]});
  await env.page.save();
  await Promise.all([env.page.manualEntry(),env.page.manualEntry()]);
  assert.equal(uploads.length,2);
  assert.deepEqual(uploads[1],uploads[0]);
  assert.deepEqual(navigation,["/pages/submission/confirm?id=photo-original&manual=1"]);
  assert.equal(env.writes.length,0);
});

test("unknown original submission blocks new batches and standalone manual writes", async () => {
  const env=fixture({submit:async()=>{throw new Error("连接中断");}});
  const navigation=[];
  env.wx.navigateTo=({url})=>navigation.push(url);
  await env.page.load();
  env.page.setData({text:"原内容",hasText:true});
  await env.page.save();
  env.page.setField({currentTarget:{dataset:{field:"text"}},detail:{value:"仍可编辑"}});
  env.page.setData({submissionKey:"changed-key",submittedId:"unrelated-latest"});
  await env.page.save();
  assert.equal(env.writes.length,1);
  await env.page.manualEntry();
  assert.equal(env.writes.length,2);
  assert.equal(env.writes[1].idempotencyKey,env.writes[0].idempotencyKey);
  assert.equal(navigation.length,0);
  assert.equal(env.page.data.text,"仍可编辑");
  assert.match(env.page.data.submitError,/原提交.*未确认.*连接中断/);
  assert.equal(env.app.globalData.manualLearningIntent,undefined);
});

test("scope change during original recovery prevents takeover and stale navigation", async () => {
  let resolve;
  let calls=0;
  const env=fixture({submit:()=>++calls===1?Promise.reject(new Error("响应丢失")):
    new Promise(done=>{resolve=done;})});
  const navigation=[];
  env.wx.navigateTo=({url})=>navigation.push(url);
  await env.page.load();
  env.page.setData({text:"原内容",hasText:true});
  await env.page.save();
  const pending=env.page.manualEntry();
  await new Promise(done=>setImmediate(done));
  assert.equal(typeof resolve,"function");
  env.app.globalData.familyId="other";
  resolve({id:"original",child_id:"child",input_revision:1,state:"queued"});
  await pending;
  assert.equal(navigation.length,0);
  assert.equal(env.app.globalData.manualLearningIntent,undefined);
});

test("capability latest and a changed permission cannot replace an unknown original batch",async()=>{
  const env=fixture({receipt:{id:"entry",child_id:"child"},submit:async()=>{throw new Error("响应丢失");}});
  await env.page.load();
  env.page.setData({text:"原批",hasText:true,submittedId:""});
  await env.page.save();
  await env.page.load();
  assert.equal(env.page.data.submittedId,"");
  assert.equal(env.page.data.submitError,"响应丢失");
  env.app.globalData.currentMember={role:"viewer"};
  await env.page.manualEntry();
  await env.page.save();
  assert.equal(env.writes.length,1);
  assert.equal(env.app.globalData.manualLearningIntent,undefined);
});

test("retry freezes the original authorization even if capabilities refresh", async () => {
  const {page,writes}=fixture({submit:async()=>{throw new Error("响应丢失");}});
  await page.load();
  page.setData({text:"已学内容",hasText:true});
  await page.save();
  page.setData({autoEnabled:false});
  await page.save();
  assert.deepEqual(writes[1].data,writes[0].data);
});

test("unavailable material does not freeze a batch or issue a learning request", async () => {
  const env=fixture();
  await env.page.load();
  env.page.setData({photos:["lost-photo"]});
  env.page.croppedPhotos=["lost-photo"];
  env.wx.getFileInfo=({fail})=>fail();
  await env.page.save();
  assert.equal(env.writes.length,0);
  assert.ok(!env.page.learningBatch);
  assert.match(env.page.data.submitError,/失效/);
});
