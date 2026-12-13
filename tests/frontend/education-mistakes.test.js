const test = require("node:test");
const assert = require("node:assert/strict");
const { observation, receipt, decision, cancelForView } = require("../../apps/miniprogram/pages/mistakes/detail.observation");
const { mistakeBook } = require("../../apps/miniprogram/pages/mistakes/index.groups");

const saved = {
  subject_id:"math", subject_resolution:"resolved", question_id:"q1", item_id:"one",
  display_locator:"第 2 题", outcome:"saved", issue:null, mistake_id:"m1", attempt_id:"a1",
  attempt_revision:4, review_state:"pending_review", scope_deferred:false,
  question_revision:2, decision_revision:3
};
const pending = { ...saved, subject_id:"cn", question_id:"q2", item_id:"two", outcome:"needs_review",
  issue:"answer_uncertain", mistake_id:null, attempt_id:null, attempt_revision:null, review_state:null };
const batch = {
  revision:7, snapshot:"a".repeat(64), next_cursor:"more",
  items:[saved, pending], counts:{ saved:1, needs_review:1, missing_material:1, excluded:1 }
};
const attempt = {
  ...saved, source_mode:"assisted", batch_id:"batch", revision:7, legacy:false, content_ids:[],
  corrected_at:"2026-12-12T17:00:00+08:00", answer_verdict:"incorrect", process_verdict:"incorrect",
  first_error:{ question_id:"q1", source_id:"s1", quote:"8 − 6", rule:"两袋糖的数量应相加。" },
  inherited_from:null, error_kind:"method",
  field_roles:["student_answer","working","teacher_annotation","correction","reference_answer","ai_reference"]
};
function load(role, text, owner=attempt, status="present") {
  return { owner, role, field:{ role, value:{ status, text }, source_ids:[role==="student_answer"?"s2":"s1"],
    author:role === "ai_reference" ? "verified_reference" : "material" } };
}
const work = load("working","8 − 6 = 2");
test("08-TP-02/04 roles retain distinct material, correction and independent reference", () => {
  const view = observation(attempt,[load("ai_reference","8 + 8 = 16"), load("student_answer","2"),
    load("teacher_annotation","未核清"), work, load("reference_answer","",attempt,"not_present"),
    load("correction","16")]);
  assert.deepEqual(view.fields.map(f=>[f.label,f.text]),[
    ["孩子原答","2"], ["原过程","8 − 6 = 2"], ["教师批注","未核清"], ["图上订正","16"],
    ["卷面答案","未印出"], ["AI 独立参考","8 + 8 = 16"]
  ]);
  assert.deepEqual(view.firstError,attempt.first_error);
  assert.equal(view.correction,"已订正");
  assert.equal(view.review,"待复习");
  const other = { ...attempt, corrected_at:null, review_state:"recorded" };
  const before = observation(other,[load("correction","16",other)]);
  assert.equal(before.correction,"尚未标记");
  assert.equal(before.review,"录入");
});
test("08-TP-02 only continuous original working on the same question and source can show first error", () => {
  for (const fields of [[], [load("working","8 + 8 = 16")], [load("working",null,attempt,"uncertain")],
    [load("working","8 − 6",{ ...attempt })], [{ ...work,field:{ ...work.field,source_ids:["s2"] } }],
    [load("correction","8 − 6")], [{ ...work,role:"student_answer" }]]) {
    assert.equal(observation(attempt,fields).firstError,null);
  }
  for (const change of [{ inherited_from:"q0" },{ first_error:{ ...attempt.first_error,question_id:"q2" } }]) {
    const owner = { ...attempt,...change };
    assert.equal(observation(owner,[{ ...work,owner }]).firstError,null);
  }
});
test("08-TP-02/05 late, mismatched and undeclared roles stay out of the next view", () => {
  const fields = [work,{ ...work,role:"student_answer" },load("parent_note","旧注"),
    load("working","上一题",{ ...attempt,question_id:"q2" }),load("student_answer",null,attempt,"uncertain"),
    load("reference_answer","",attempt,"not_present"),load("correction",null,attempt,"legacy_unknown")];
  assert.deepEqual(observation(attempt,fields).fields.map(f=>f.text),["待核对","8 − 6 = 2","未知","未印出"]);
});
test("08-TP-01 receipt uses four server counts, not just loaded rows, and binds repeated locators by id", () => {
  const result = receipt(batch);
  assert.deepEqual(result.counts.map(c=>[c.label,c.count]),[["已收录",1],["待核对",1],["待补图",1],["未收录",1]]);
  assert.deepEqual(result.rows.map(r=>[r.item_id,r.subject_id,r.label]),[["one","math","已收录"],["two","cn","待核对"]]);
  assert.deepEqual(decision(batch,pending,"correct"),{
    expected_input_revision:7,expected_revision:3,question_id:"q2",decision:"correct",subject_id:"cn"
  });
  assert.equal(decision(batch,saved,"wrong"),null);
  assert.equal(decision(batch,{ ...pending },"wrong"),null);
});
test("08-TP-01/05 ambiguous subject requires a choice to save and a stale edit cannot target a new batch", () => {
  const ambiguous = { ...pending,subject_id:null,subject_resolution:"ambiguous",issue:"subject_ambiguous" };
  const current = { ...batch,items:[ambiguous] };
  assert.equal(decision(current,ambiguous,"wrong"),null);
  assert.equal(decision(current,ambiguous,"wrong","math").subject_id,"math");
  assert.equal(decision(current,pending,"correct"),null);
  assert.equal(decision(current,ambiguous,"withdraw"),null);
});

const card = { mistake_id:"m1", attempt_id:"a1", subject_id:"math", summary:"还剩多少颗？",
  occurred_at:"2026-12-12T12:00:00+08:00", review_state:"pending_review", corrected:true,
  group_id:"g1", group_name:"加法", group_count:2, attempt_revision:4, question_revision:2 };
const next = { ...card,mistake_id:"m2",attempt_id:"a2" };
const page = { snapshot:"b".repeat(64),items:[card],next_cursor:"page2",total_questions:3 };
test("08-TP-03 group headings span pages and counts stay server-owned across shared questions", () => {
  const book = mistakeBook("knowledge");
  book.finish(book.start(),page);
  const req = book.start();
  assert.equal(req.cursor,"page2");
  book.finish(req,{ ...page, next_cursor:null, items:[next,
    { ...card,group_id:"g2",group_name:"加法",group_count:1 },
    { ...next,mistake_id:"m3",attempt_id:"a3",group_id:null,group_name:null,group_count:1 }] });
  assert.equal(book.rows.length,4);
  assert.equal(book.total,3);
  assert.deepEqual(book.rows.map(r=>r.heading),["加法",null,"加法","未匹配"]);
  assert.equal(book.start(),null);
});
test("08-TP-03/05 duplicate clicks, stale scopes, failed next page and late retries preserve rows", () => {
  const book = mistakeBook("knowledge");
  const first = book.start();
  assert.equal(book.start(),null);
  assert.equal(book.finish(mistakeBook("knowledge").start(),page),false);
  book.finish(first,page);
  const old = book.start();
  assert.equal(book.finish(old,null),false);
  const retry = book.start();
  assert.equal(retry.cursor,"page2");
  assert.equal(book.finish(old,page),false);
  assert.equal(book.finish(retry,{ ...page,snapshot:"c".repeat(64),items:[next] }),false);
  assert.deepEqual(book.rows.map(r=>r.mistake_id),["m1"]);
  assert.equal(book.total,3);
  assert.equal(book.finish(book.start(),{ ...page,items:[next],next_cursor:null }),true);
});

test("08-TP-01 subject hints cannot silently resolve an ambiguous item, exclusion can be reopened", () => {
  const hint = { ...pending,subject_resolution:"ambiguous",issue:"subject_ambiguous" };
  const skipped = { ...pending,question_id:"q3",item_id:"three",outcome:"excluded",issue:"verified_correct" };
  const missing = { ...pending,question_id:"q4",item_id:"four",outcome:"missing_material",issue:"missing_material" };
  const current = { ...batch,items:[saved,hint,skipped,missing],next_cursor:null };
  assert.equal(decision(current,hint,"wrong"),null);
  assert.equal(decision(current,hint,"wrong","math").subject_id,"math");
  assert.equal(decision(current,skipped,"wrong").question_id,"q3");
  assert.equal(decision(current,missing,"wrong"),null);
  assert.deepEqual(receipt(current).rows.map(r=>r.label),["已收录","待核对","未收录","待补图"]);
});

test("08-TP-02/04 unknown legacy facts and unsaved reviews do not turn into formal states", () => {
  const legacy = { ...attempt,legacy:true,corrected_at:null,first_error:null,field_roles:[],
    question_id:null,item_id:null,batch_id:null,revision:null,decision_revision:null,question_revision:null };
  assert.equal(observation(legacy,[]).correction,"未知");
  const unconfirmed = { ...attempt,...pending,corrected_at:null,first_error:null,
    answer_verdict:"correct",process_verdict:"incorrect",issue:"process_conflict" };
  const view = observation(unconfirmed,[]);
  assert.equal(view.correction,null);
  assert.equal(view.review,null);
  assert.equal(view.answer,"correct");
  assert.equal(view.process,"incorrect");
  assert.equal(unconfirmed.outcome,"needs_review");
});

test("08-TP-02 conflicting or substituted working cannot be used as original evidence", () => {
  assert.equal(observation(attempt,[work,work]).firstError,null);
  const parent = { ...work,field:{ ...work.field,author:"parent" } };
  const view = observation(attempt,[parent]);
  assert.equal(view.fields[0].author,"parent");
  assert.equal(view.firstError,null);
});

const dated = { ...card,group_name:null,group_id:null,group_count:1 };
test("08-TP-03 time cards have no daily aggregate and the active filter stays fixed across a retry", () => {
  const filters = { subject_id:"math",unmatched:true,review_state:"pending_review" };
  const book = mistakeBook("time",filters);
  const read = book.start();
  assert.deepEqual(read,{ ...filters,limit:20,group_by:"time" });
  filters.subject_id = "cn";
  book.finish(read,{ ...page,items:[dated] });
  assert.equal(book.rows[0].heading,null);
  const ticket = book.start();
  assert.equal(ticket.subject_id,"math");
  assert.equal(book.finish(ticket,{ ...page,items:[dated],next_cursor:null,total_questions:4 }),false);
  assert.equal(book.finish(book.start(),{ ...page,items:[dated],next_cursor:null }),false);
  assert.equal(book.rows.length,1);
  assert.equal(mistakeBook("knowledge",{ ...filters,concept_id:"c1" }).start(),null);
});

test("08-TP-03 a new window starts with its own group heading and stays bounded", () => {
  const book = mistakeBook("knowledge");
  for (let i=0;i<6;i++) {
    const items = Array.from({length:20},(_,j)=>({ ...card,mistake_id:"m"+(20*i+j),
      attempt_id:"a"+(20*i+j),group_count:120 }));
    assert.equal(book.finish(book.start(),{ ...page,items,total_questions:120,next_cursor:"cursor"+i }),true);
    assert.ok(book.rows.length <= 100);
    assert.equal(book.rows[0].heading,"加法");
  }
  assert.equal(book.rows.at(-1).attempt_id,"a119");
  assert.equal(book.total,120);
});

test("08-TP-03/05 only the active book supplies the cursor and page size", () => {
  const filters = { subject_id:"math",from:"2026-12-01T00:00:00+08:00",to:"2027-01-01T00:00:00+08:00" };
  const book = mistakeBook("knowledge",{ ...filters,cursor:"stale",limit:200,internal:"draft" });
  const request = book.start();
  assert.deepEqual(request,{ ...filters,group_by:"knowledge",limit:20 });
  book.finish(request,page);
  assert.equal(book.finish(book.start(),{ ...page,items:[next] }),false);
  assert.equal(book.rows.length,1);
});

test("08-TP-02 conflicting absence of process suppresses the alleged first error", () => {
  const owner = { ...attempt,process_verdict:"not_present" };
  assert.equal(observation(owner,[{ ...work,owner }]).firstError,null);
});

const caps = { contract_revision:"EDU-CONTRACTS-03", mistake:true, writable:true,
  learning:false, progress:false, assisted:false, auto_save:false, content_versions:[] };
const snapshot = {
  batch_id:"batch",intake_kind:"mistake",phase:"partial",revision:1,proposal_revision:2,
  decision_revision:0,cancel_revision:3,occurred_at:card.occurred_at,created_at:card.occurred_at,
  pages:[{ media_id:"sheet",page_ordinal:1,width:800,height:900,transform_version:1,page_revision:1 }],
  has_text:false,question_count:2,target_count:0,remaining:1,processed_units:2,shared_parent_count:0,
  issue:null,continuation:null
};

test("08-TP-05 C01 original visible snapshot maps to exactly the approved four cancel versions", () => {
  const examples = require("../../specs/evidence/education-20261212/EDU-00/examples-03.json");
  const [,expected] = examples.pass.find(([name])=>name === "CancelPending");
  const confirm = cancelForView(snapshot,"v1",caps);
  const body = confirm(snapshot,"v1",caps);
  assert.deepEqual(body,expected);
  assert.ok(Object.isFrozen(body));
  assert.deepEqual(confirm(snapshot,"v1",caps),expected);
  const initial = { ...snapshot,phase:"uploading",proposal_revision:0,cancel_revision:0 };
  assert.equal(cancelForView(initial,"v2",caps)(initial,"v2",caps).expected_cancel_revision,0);
});

test("08-TP-05 C01 same input with any changed clock needs a new visible view", () => {
  for (const key of ["revision","proposal_revision","decision_revision","cancel_revision"]) {
    const current = { ...snapshot };
    const confirm = cancelForView(current,"v1",caps);
    current[key]++;
    assert.equal(confirm(current,"v1",caps),null,key);
    const again = cancelForView(current,"v2",caps);
    assert.equal(again(current,"v2",caps)["expected_"+key],current[key]);
  }
});

test("08-TP-05 C01 scope replacement or permission loss invalidates a visible cancellation", () => {
  const confirm = cancelForView(snapshot,"v1",caps);
  for (const invalid of ["",null,true,1]) assert.equal(cancelForView(snapshot,invalid,caps),null);
  assert.equal(confirm(snapshot,"v2",caps),null);
  assert.equal(confirm({ ...snapshot,batch_id:"other" },"v1",caps),null);
  assert.equal(confirm(null,"v1",caps),null);
  for (const disabled of [null, { ...caps,writable:false },{ ...caps,mistake:false },
    { ...caps,contract_revision:undefined }]) {
    assert.equal(cancelForView(snapshot,"v1",disabled),null);
    assert.equal(confirm(snapshot,"v1",disabled),null);
  }
});

test("08-TP-05 C01 no command Batch, learning batch, terminal state or invalid clock can cancel", () => {
  const { cancel_revision, ...commandReply } = snapshot;
  assert.equal(cancel_revision,3);
  for (const invalid of [commandReply,{ ...snapshot,intake_kind:"learning" },{ ...snapshot,revision:0 },
    { ...snapshot,decision_revision:null },{ ...snapshot,proposal_revision:"2" },
    { ...snapshot,cancel_revision:-1 },{ ...snapshot,cancel_revision:2147483647 }]) {
    assert.equal(cancelForView(invalid,"v1",caps),null);
  }
  for (const phase of ["failed","stale","committed","cancelled"]) {
    const closed = { ...snapshot,phase,remaining:0 };
    assert.equal(cancelForView(closed,"v1",caps),null);
    assert.equal(cancelForView(snapshot,"v1",caps)(closed,"v1",caps),null);
  }
});

const { loadPage } = require("./harness");
const tap = (dataset,value)=>({ currentTarget:{dataset},detail:{value} });
const oldRequest = async path=>{
  if (path === "/children") return [{ id:"child",name:"甲",active:true }];
  if (path.endsWith("/subjects")) return [{ id:"math",kind:"learning",name:"数学" }];
  if (path.endsWith("/mistake-concepts")) return {items:[]};
  if (path.startsWith("/mistakes/m1")) return { id:"m1",attempt_id:"a1",child_id:"child",subject_name:"数学",
    occurred_at:card.occurred_at,question:card.summary,links:[],revision:2,answer:"旧答案",basis:"ai_checked" };
  return {items:[],total:0,next_cursor:null};
};
class Midnight extends Date {
  static now(){ return Date.parse("2026-12-31T16:30:00Z"); }
  constructor(...args) { super(...(args.length?args:[Midnight.now()])); }
}
test("08-R1 default repeat date and UTC write use Shanghai wall time outside China",async()=>{
  let posted;
  const {page:p}=loadPage("pages/mistakes/detail.js",async(path,opts)=>{
    if(opts?.method==="POST")posted=opts.data;
    return oldRequest(path);
  },{Date:Midnight});
  await p.onLoad({id:"m1"});
  p.panel(tap({panel:"again"}));
  const date=p.data.fields.date;
  p.field(tap({field:"date"},"2026-12-30"));
  await p.save(tap({action:"again"}));
  assert.deepEqual([date,posted.occurred_at],["2027-01-01","2026-12-29T16:30:00.000Z"]);
});
test("08-R1 filter sheet stages choices and applies exactly one Shanghai query",async()=>{
  const queries=[];
  const {page:p}=loadPage("pages/mistakes/index.js",oldRequest,{Date:Midnight,api:{education:async(_,path)=>{
    if(path==="/capabilities")return caps;
    queries.push(new URLSearchParams(path.split("?")[1]));
    return page;
  }}});
  const bar={setData(d){this.hidden=d.recordOverlayVisible;}};
  p.getTabBar=()=>bar;
  await p.onShow();
  assert.match(require("node:fs").readFileSync("apps/miniprogram/pages/mistakes/index.wxml","utf8"),/应用筛选/);
  p.openFilters();
  assert.equal(bar.hidden,true);
  p.filter(tap({i:0},1));
  p.dismiss();
  assert.equal(bar.hidden,false);
  assert.equal(p.data.selected.subject,"");
  p.openFilters();
  p.filter(tap({i:1},1));
  p.filter(tap({i:2,value:2}));
  p.filter(tap({i:3,value:7}));
  assert.equal(queries.length,1);
  await p.apply();
  assert.equal(queries.length,2);
  const q=queries[1];
  assert.equal(q.get("unmatched"),"true");
  assert.equal(q.get("review_state"),"pending_review");
  assert.equal(Date.parse(q.get("from")),Date.parse("2026-12-25T16:00Z"));
  assert.equal(Date.parse(q.get("to")),Date.parse("2027-01-01T16:00Z"));
  assert.equal(q.has("cursor"),false);
  assert.equal(bar.hidden,false);
  p.openFilters();
  await p.reset();
  assert.equal(queries.length,3);
  assert.deepEqual([...queries[2].keys()].sort(),["group_by","limit"]);
});
const source={source_id:"s1",question_id:"q1",role:"working",quote:"8 − 6 = 2",media_id:"media",
  page_ordinal:1,coordinate_space:"uploaded_1000",region:[0,0,100,100],transform_version:1};
const link={concept_id:"c1",name:"加法",point_name:"进位",point_id:"p1",content_id:null};
const sources=[source,{...source,source_id:"s2",role:"answer",quote:"2"}];
function evidencePage(path,refs=sources,links=[]) {
  return {items:path.endsWith("/sources")?refs:links,snapshot:"d".repeat(64),next_cursor:null};
}
test("08-R1 attempt evidence uses scoped links and source references, never a bare field id",async()=>{
  for(const ref of [source,{...source,question_id:"q2"},{...source,role:"annotation"}]) {
    const calls=[];
    const {page:p}=loadPage("pages/mistakes/detail.js",oldRequest,{api:{education:async(_,path)=>{
      calls.push(path);
      if(path==="/capabilities")return caps;
      if(path.endsWith("/a1"))return {...attempt,field_roles:["working"]};
      if(path.endsWith("/working"))return work.field;
      return evidencePage(path,[ref],[link]);
    }}});
    await p.onLoad({id:"m1",attempt:"a1"});
    assert.ok(calls.includes("/mistakes/m1/attempts/a1/sources"));
    assert.ok(calls.includes("/mistakes/m1/attempts/a1/links"));
    if(ref===source) {
      assert.equal(p.data.q.links[0].point,"进位");
      assert.equal(p.data.observed.firstError.quote,"8 − 6");
      assert.equal(p.data.observed.fields[0].source,"第 1 张 · 第 2 题");
    } else assert.ok(!p.data.observed?.firstError && !p.data.observed?.fields[0]?.source);
  }
});
test("08-R1 archived child cannot lend a window, filters or cursor to the new selection",async()=>{
  for (const fails of [true,false]) {
    let archived=false,query,visible;
    const {page:p}=loadPage("pages/mistakes/index.js",path=>archived && path==="/children"?
      [{id:"beta",name:"乙",active:true}]:oldRequest(path),{api:{education:async(child,path)=>{
      if(path==="/capabilities")return caps;
      if(child==="child")return page;
      visible=p.data.rows.length;
      query=path;
      if(fails)throw Error("读取乙失败");
      return {...page,items:[next],next_cursor:null};
    }}});
    await p.onShow();
    p.openFilters();
    await p.filter(tap({i:1},1));
    await p.apply();
    p.view(tap({id:"m1",attempt:"a1"}));
    p.onHide();
    archived=true;
    await p.onShow();
    assert.equal(p.data.childId,"beta");
    assert.equal(visible,0);
    assert.doesNotMatch(query,/cursor|unmatched/);
    assert.equal(p.data.filtered,false);
    assert.equal(p.data.rows[0]?.id,fails?undefined:"m2");
    assert.equal(p.data.total,fails?0:3);
    assert.ok(!p.data.cursor);
    assert.equal(p.data.error,fails?"读取乙失败":"");
  }
});

test("08-R1 empty archive selection invalidates an in-flight page and its concept cursor",async()=>{
  let archived=false,resolve;
  const {page:p}=loadPage("pages/mistakes/index.js",async path=>{
    if(path==="/children" && archived)return [];
    if(path.endsWith("mistake-concepts"))return {items:[],next:"after-A"};
    return oldRequest(path);
  },{api:{education:async(_,path)=>path==="/capabilities"?caps:
    path.includes("cursor=")?new Promise(done=>{resolve=done;}):page}});
  await p.onShow();
  const pendingPage=p.next();
  p.onHide();
  archived=true;
  await p.onShow();
  resolve({...page,items:[next]});
  await pendingPage;
  assert.ok(!p.data.childId && !p.book && !p.data.after && !p.data.cursor);
  assert.equal(p.data.rows.length+p.data.filters.length+p.data.total,0);
});
test("08-R1 changing owner clears child content even while bootstrap is pending",async()=>{
  const {page:p,app}=loadPage("pages/mistakes/index.js",oldRequest,{api:{education:async(_,path)=>
    path==="/capabilities"?caps:page}});
  await p.onShow();
  let ready;
  app.globalData.selectedChildId="beta";
  app.globalData.bootstrapState="loading";
  app.bootstrapReady=new Promise(done=>{ready=done;});
  const pending=p.onFamilyScopeChanged();
  const visible=p.data.rows.length;
  ready();
  await pending;
  assert.equal(visible,0);
});
function attemptHost(state={}) {
  let current={...attempt,field_roles:["student_answer"],first_error:null,corrected_at:null};
  let manual;
  const writes=[];
  const {page:p}=loadPage("pages/mistakes/detail.js",async(path,opts)=>{
    const row=await oldRequest(path);
    if(path.includes("/attempts?"))return {items:[row,{...row,attempt_id:"a0"}],next_cursor:null};
    if(path.endsWith("?attempt=a0"))return {...row,attempt_id:"a0"};
    if(path==="/mistakes/m1" && state.fail)throw Error("刷新失败");
    if(path==="/mistakes/m1" && state.backdate && manual)return row;
    if(path==="/mistakes/m1/attempts" && opts.method==="POST")
      manual={...row,attempt_id:"a2",answer:opts.data.answer,basis:"parent",revision:3,occurred_at:opts.data.occurred_at};
    return manual || row;
  },{api:{education:async(_,path,opts)=>{
    if(path==="/capabilities")return caps;
    if(path.endsWith("/a1"))return current;
    if(path.endsWith("/a0"))return {...current,attempt_id:"a0",attempt_revision:2,field_roles:[]};
    if(/\/(sources|links)$/.test(path))return evidencePage(path);
    if(path.endsWith("/a2"))return {...current,attempt_id:"a2",legacy:true,field_roles:[],batch_id:null,
      revision:null,question_id:null,item_id:null,question_revision:3,attempt_revision:null,decision_revision:null,
      issue:"legacy_unknown",source_mode:"legacy_unknown",answer_verdict:"legacy_unknown",process_verdict:"legacy_unknown"};
    if(path.endsWith("/student_answer"))return load("student_answer","2").field;
    if(!path.endsWith("/actions"))throw Error(path);
    writes.push({path,...opts.data});
    if(path.endsWith("/a0/actions"))return {operation_id:opts.idempotencyKey,attempt_id:"a0",
      revision:3,corrected_at:attempt.corrected_at,withdrawn:false};
    if(opts.data.action==="withdraw")return {operation_id:opts.idempotencyKey,attempt_id:"a1",
      revision:5,corrected_at:null,withdrawn:true};
    current={...current,attempt_revision:current.attempt_revision+1,
      corrected_at:opts.data.action==="mark_corrected"?attempt.corrected_at:null};
    return {operation_id:opts.idempotencyKey,attempt_id:"a1",revision:current.attempt_revision,
      corrected_at:current.corrected_at,withdrawn:false};
  }}});
  return {p,writes};
}
for (const edu of [true,false]) test("08-R2 exact attempt retry keeps history rows and cursor, edu="+edu,async()=>{
  for (const cursor of [null,"later"]) {
    const failures=cursor?2:1;
    let lists=0, reads=0;
    const {page:p}=loadPage("pages/mistakes/detail.js",async path=>{
      const row=await oldRequest(path);
      if(path.includes("/attempts?")) {
        lists++;
        return {items:[row,{...row,attempt_id:"a0"}],next_cursor:cursor};
      }
      if(path.endsWith("?attempt=a0")) {
        if(!edu && ++reads<=failures)throw Error("原作答暂不可读");
        return {...row,attempt_id:"a0"};
      }
      return row;
    },{api:{education:async(_,path)=>{
      if(path==="/capabilities")return {...caps,mistake:edu};
      if(/\/(sources|links)$/.test(path))return evidencePage(path);
      if(path.endsWith("/a0") && ++reads<=failures)throw Error("原作答暂不可读");
      return {...attempt,field_roles:[],first_error:null,attempt_id:path.split("/").pop()};
    }}});
    await p.onLoad({id:"m1"});
    await p.panel(tap({panel:"history"}));
    await p.showAttempt(tap({id:"a0"}));
    for(let n=0;n<failures;n++) {
      assert.match(p.data.error,/暂不可读/);
      assert.equal(p.data.cursor,cursor);
      await p.history(tap({}));
    }
    assert.deepEqual([lists,reads,Array.from(p.data.entries,r=>r.attempt_id)],[1,failures+1,["a1","a0"]]);
    assert.equal(p.data.previous.attempt_id,"a0");
    assert.equal(p.data.panel,"attempt");
    assert.equal(p.data.cursor,cursor);
    await p.panel(tap({panel:"history"}));
    assert.equal(p.data.panel,"history");
    assert.equal(lists,2);
  }
});
test("08-R2 an exact retry expires on close and on a child switch",async()=>{
  let reads=0;
  const {page:p,app}=loadPage("pages/mistakes/detail.js",async path=>{
    if(path.includes("/attempts?"))return {items:[{...await oldRequest(path),attempt_id:"a0"}],next_cursor:null};
    if(path.endsWith("?attempt=a0")) {reads++;throw Error("再试");}
    return oldRequest(path);
  });
  await p.onLoad({id:"m1"});
  for(let n=1;n<=2;n++) {
    await p.panel(tap({panel:"history"}));
    await p.showAttempt(tap({id:"a0"}));
    assert.equal(reads,n);
    if(n===1)await p.close();
    else {
      app.globalData.selectedChildId="beta";
      p.onShow();
    }
    await p.history(tap({}));
    assert.equal(reads,n);
    assert.ok(!p.data.retryAttempt);
    assert.equal(p.data.entries.length,0);
  }
});
test("08-R2 retry of a failed history page uses the unchanged cursor only once",async()=>{
  const requests=[];
  const {page:p}=loadPage("pages/mistakes/detail.js",async path=>{
    if(!path.includes("/attempts?"))return oldRequest(path);
    requests.push(path);
    if(requests.length===2)throw Error("分页失败");
    return {items:[{...await oldRequest(path),attempt_id:requests.length===1?"a1":"a0"}],
      next_cursor:requests.length===1?"a/b":null};
  });
  await p.onLoad({id:"m1"});
  await p.panel(tap({panel:"history"}));
  await p.history(tap({}));
  assert.equal(p.data.cursor,"a/b");
  await p.history(tap({}));
  assert.equal(requests[1],requests[2]);
  assert.match(requests[1],/cursor=a%2Fb/);
  await p.history(tap({}));
  assert.equal(requests.length,3);
  assert.deepEqual(Array.from(p.data.entries,r=>r.attempt_id),["a1","a0"]);
});
test("08-R2 a second-page concept retains its name only for the same owner",async()=>{
  let archived=false,blank=false;
  const requests=[],concepts=Array.from({length:50},(_,i)=>({id:"c"+String(i+1).padStart(2,"0"),name:"题型"+i}));
  const {page:p}=loadPage("pages/mistakes/index.js",async path=>{
    if(archived && path==="/children")return [{id:"beta",name:"乙",active:true}];
    if(path.endsWith("/mistake-concepts"))return {items:concepts,next:"c50"};
    if(path.endsWith("/mistake-concepts?after=c50"))return {items:[{id:"c51",name:"分数"}],next:null};
    return oldRequest(path);
  },{api:{education:async(child,path)=>{
    if(path==="/capabilities")return caps;
    requests.push([child,path]);
    return blank?{...page,items:[],total_questions:0,next_cursor:null}:page;
  }}});
  await p.onShow();
  p.openFilters();
  await p.moreConcepts();
  p.filter(tap({i:1},2));
  await p.apply();
  assert.equal(p.data.selected.concept,"c51");
  p.view(tap({id:"m1",attempt:"a1"}));
  p.onHide();
  await p.onShow();
  p.openFilters();
  assert.equal(p.data.draft.concept,"c51");
  assert.equal(p.data.draft.labels[1],"分数");
  const picked=()=>p.data.filters[1].items[p.data.filters[1].index]?.id;
  assert.equal(picked(),"c51");
  assert.ok(p.data.filters[1].items.length<=53);
  assert.match(requests.at(-1)[1],/concept_id=c51/);
  assert.doesNotMatch(requests.at(-1)[1],/conceptName|%E5%88%86/);
  await p.moreConcepts();
  assert.equal(p.data.filters[1].items.filter(i=>i.id==="c51").length,1);
  assert.equal(picked(),"c51");
  p.filter(tap({i:1},0));
  assert.equal(picked(),"");
  p.dismiss();
  p.openFilters();
  assert.equal(p.data.draft.labels[1],"分数");
  assert.equal(picked(),"c51");
  blank=true;
  await p.apply();
  assert.equal(p.data.rows.length,0);
  assert.equal(p.data.filtered,true);
  p.openFilters();
  assert.equal(p.data.draft.labels[1],"分数");
  p.dismiss();
  p.onHide();
  archived=true;
  await p.onShow();
  p.openFilters();
  assert.equal(p.data.childId,"beta");
  assert.equal(p.data.draft.concept,"");
  assert.equal(p.data.draft.labels[1],"全部知识点");
  assert.doesNotMatch(JSON.stringify(p.data),/分数|c51/);
  assert.doesNotMatch(requests.at(-1)[1],/concept_id/);
});
test("08-R2 a dismissed draft never pins a second concept outside the current directory page",async()=>{
  const {page:p}=loadPage("pages/mistakes/index.js",async path=>{
    if (path.includes("/mistake-concepts")) {
      const offset=path.includes("after=")?50:0;
      return {items:Array.from({length:50},(_,i)=>({id:"c"+(i+offset),name:"知识"+(i+offset)})),
        next:offset?null:"c49"};
    }
    return oldRequest(path);
  },{api:{education:async(_,path)=>path==="/capabilities"?caps:page}});
  await p.onShow();
  p.openFilters();
  p.filter(tap({i:1},2));
  await p.apply();
  p.openFilters();
  p.filter(tap({i:1},3));
  await p.moreConcepts();
  p.dismiss();
  p.openFilters();
  const f=p.data.filters[1];
  assert.equal(f.items.length,53);
  assert.equal(f.items[f.index].id,"c0");
  assert.equal(p.data.draft.labels[1],"知识0");
  assert.ok(!f.items.some(i=>i.id==="c1"));
});
test("08-R1 returning from a corrected history entry revalidates the original revision",async()=>{
  const {p,writes}=attemptHost();
  await p.onLoad({id:"m1",attempt:"a1"});
  await p.panel(tap({panel:"history"}));
  await p.showAttempt(tap({id:"a1"}));
  await p.markAttempt();
  assert.equal(p.data.previous.observed.revision,5);
  assert.equal(p.data.observed.revision,5);
  await p.close();
  assert.equal(p.data.observed.correction,"已订正");
  assert.equal(p.data.observed.revision,5);
  await p.markAttempt();
  assert.deepEqual(writes.map(w=>[w.expected_revision,w.action]),[[4,"mark_corrected"],[5,"clear_correction"]]);
});
test("08-R1 a different historical correction leaves the current attempt untouched",async()=>{
  const {p,writes}=attemptHost();
  await p.onLoad({id:"m1",attempt:"a0"});
  await p.markAttempt();
  assert.equal(p.data.previous.observed.revision,3);
  assert.equal(p.data.observed.revision,4);
  assert.equal(writes[0].path,"/mistakes/m1/attempts/a0/actions");
  assert.equal(writes[0].expected_revision,2);
  await p.panel(tap({panel:"history"}));
  await p.close();
  assert.equal(p.data.observed.correction,"尚未标记");
  assert.equal(p.data.observed.attempt,"a1");
  assert.equal(p.data.previous,null);
});
test("08-R1 withdrawal cannot be submitted twice while waiting for navigation",async()=>{
  const {p,writes}=attemptHost();
  await p.onLoad({id:"m1"});
  await p.markAttempt(tap({action:"withdraw"}));
  await p.markAttempt(tap({action:"withdraw"}));
  assert.equal(writes.length,1);
  assert.equal(p.data.observed,null);
  assert.equal(p.data.q,null);
});
test("08-R1 a failed reload after saving a repeat leaves no old answer or repeat command",async()=>{
  const state={};
  const {p,writes}=attemptHost(state);
  await p.onLoad({id:"m1",attempt:"a1"});
  await p.panel(tap({panel:"history"}));
  await p.panel(tap({panel:"again"}));
  state.fail=true;
  await p.save(tap({action:"again"}));
  assert.equal(p.data.notice,"已保存");
  assert.match(p.data.error,/刷新失败/);
  assert.equal(p.data.q,null);
  assert.equal(p.data.observed,null);
  await p.markAttempt();
  assert.equal(writes.length,0);
  state.fail=false;
  await p.load();
  assert.equal(p.data.q.attempt_id,"a2");
  assert.equal(p.data.observed,null);
});
test("08-R1 backdating keeps the exact manual receipt apart from the newer original",async()=>{
  const {p,writes}=attemptHost({backdate:true});
  await p.onLoad({id:"m1",attempt:"a1"});
  await p.panel(tap({panel:"history"}));
  await p.panel(tap({panel:"again"}));
  p.field(tap({field:"date"},"2026-12-01"));
  p.field(tap({field:"answer"},"手填旧日期"));
  await p.save(tap({action:"again"}));
  assert.equal(p.data.panel,"attempt");
  assert.equal(p.data.previous.attempt_id,"a2");
  assert.equal(p.data.previous.date,"2026-12-01");
  assert.equal(p.data.previous.answer,"手填旧日期");
  assert.ok(!p.data.previous.observed);
  await p.markAttempt();
  assert.equal(writes.length,0);
  await p.close();
  assert.equal(p.data.observed.attempt,"a1");
  assert.equal(p.data.panel,"");
});
test("08-R1 a mismatched attempt or question revision cannot be confirmed",async()=>{
  const {p,writes}=attemptHost();
  await p.onLoad({id:"m1"});
  assert.equal(p.data.observed.attempt,"a1");
  p.setData({"q.attempt_id":"a2"});
  await p.markAttempt();
  p.setData({"q.attempt_id":"a1","q.revision":8});
  await p.markAttempt();
  assert.equal(writes.length,0);
});
test("08-R1 a manual repeat must never present or submit its predecessor's observation",async()=>{
  const {p,writes}=attemptHost();
  await p.onLoad({id:"m1",attempt:"a1"});
  await p.panel(tap({panel:"history"}));
  await p.panel(tap({panel:"again"}));
  p.field(tap({field:"answer"},"手填新答案"));
  await p.save(tap({action:"again"}));
  assert.equal(p.data.q.attempt_id,"a2");
  assert.equal(p.data.q.answer,"手填新答案");
  await p.markAttempt();
  assert.deepEqual(writes,[]);
  assert.equal(p.data.observed,null);
  assert.equal(p.data.previous,null);
  await p.load();
  assert.equal(p.data.panel,"");
});
test("08-R1 history, detail and list show the same Shanghai day abroad",async()=>{
  const occurred_at="2026-12-12T16:30:00Z";
  const row={...await oldRequest("/mistakes/m1"),occurred_at};
  const {page:list}=loadPage("pages/mistakes/index.js",oldRequest,{api:{education:async(_,path)=>
    path==="/capabilities"?caps:{...page,items:[{...card,occurred_at}]}}});
  const {page:p}=loadPage("pages/mistakes/detail.js",async path=>path.includes("/attempts?")?
    {items:[row],next_cursor:null}:row);
  await list.onShow();
  await p.onLoad({id:"m1"});
  await p.panel(tap({panel:"history"}));
  await p.showAttempt(tap({id:"a1"}));
  assert.deepEqual([list.data.rows[0],p.data.q,p.data.entries[0],p.data.previous].map(r=>r.date),
    Array(4).fill("2026-12-13"));
});
test("08-R1 both observed hosts render the collection basis and separate verdicts",()=>{
  const read=file=>require("node:fs").readFileSync(__dirname+"/../../apps/miniprogram/pages/"+file+".wxml","utf8");
  for(const host of ["mistakes/detail","records/mistake-detail"])
    assert.match(read(host),/is="attemptFacts" data="{{facts:(m\.detail\.)?observed/);
  const template=read("mistakes/detail.facts");
  for(const key of ["basis","answerLabel","processLabel"])
    assert.ok(template.includes("{{facts."+key+"}}"),key);
});
test("08-R1 teacher evidence and absent process never imply an independent AI verdict",()=>{
  const view=observation({...attempt,source_mode:"teacher_marked",answer_verdict:"not_checked",
    process_verdict:"not_present",first_error:null},[]);
  assert.equal(view.basis,"老师错标");
  assert.equal(view.answerLabel,"未单独判题");
  assert.equal(view.processLabel,"没有可核对的步骤");
  assert.equal(observation({...attempt,issue:"parent_decision"},[]).basis,"家长确认");
  assert.equal(observation({...attempt,source_mode:"parent_designated"},[]).basis,"家长指定");
  const unknown=observation({...attempt,source_mode:"legacy_unknown",answer_verdict:"legacy_unknown",
    process_verdict:"uncertain"},[]);
  assert.deepEqual([unknown.basis,unknown.answerLabel,unknown.processLabel],["未知","未知","待核对"]);
});
test("08-TP-03 host negotiates once, uses server counts and opens the exact attempt", async()=>{
  const calls=[];
  let url;
  const {page:p} = loadPage("pages/mistakes/index.js",oldRequest,{
    wx:{navigateTo:args=>{url=args.url;}},
    api:{education:async(child,path)=>{
      assert.equal(child,"child");
      calls.push(path);
      if (path === "/capabilities") return caps;
      if (path.includes("cursor=")) throw Error("下一页未读完");
      return path.includes("group_by=time")?{...page,items:[dated]}:page;
    }}
  });
  await p.onShow();
  assert.equal(p.data.total,3);
  assert.equal(p.data.rows[0].heading,"加法");
  assert.equal(p.data.rows[0].status,"待复习");
  assert.equal(p.data.rows[0].correction,"已订正");
  assert.match(calls[1],/group_by=knowledge/);
  p.view(tap({id:"m1",attempt:"a1"}));
  assert.equal(url,"/pages/mistakes/detail?id=m1&attempt=a1");
  await p.next();
  assert.equal(p.data.rows[0].id,"m1");
  assert.equal(p.data.cursor,"page2");
  assert.match(p.data.error,/下一页/);
  p.openFilters();
  await p.filter(tap({i:1},1));
  await p.apply();
  assert.match(calls.at(-1),/unmatched=true/);
  assert.doesNotMatch(calls.at(-1),/concept_id|cursor/);
  p.openFilters();
  await p.filter(tap({i:2,value:2}));
  await p.apply();
  assert.match(calls.at(-1),/review_state=pending_review/);
  await p.group(tap({group:"time"}));
  assert.match(calls.at(-1),/group_by=time/);
});
test("08-TP-03 filtered results reject a delayed page belonging to a previous child",async()=>{
  let done;
  const {page:p,app}=loadPage("pages/mistakes/index.js",oldRequest,{api:{education:async(_,path)=>
    path==="/capabilities"?caps:path.includes("cursor=")?new Promise(resolve=>{done=resolve;}):page}});
  await p.onShow();
  assert.equal(p.data.rows.length,1);
  const pendingRead=p.next();
  app.globalData.selectedChildId="second";
  done({...page,items:[next],next_cursor:null});
  await pendingRead;
  assert.equal(p.data.rows.length,1);
});
test("08-TP-04 host reads role fields for one attempt and a correction never completes review",async()=>{
  const writes=[];
  const {page:p}=loadPage("pages/mistakes/detail.js",oldRequest,{wx:{showModal:a=>a.success({confirm:true})},
    api:{education:async(_,path,options)=>{
      if(path==="/capabilities")return caps;
      if(path.endsWith("/a1"))return {...attempt,corrected_at:null,field_roles:["student_answer","working"]};
      if(/\/(sources|links)$/.test(path))return evidencePage(path);
      if(path.endsWith("/working"))return work.field;
      if(path.endsWith("/student_answer"))return load("student_answer","2").field;
      writes.push({path,options});
      return {attempt_id:"a1",corrected_at:attempt.corrected_at,revision:5,withdrawn:false,operation_id:options.idempotencyKey};
    }}});
  await p.onLoad({id:"m1",attempt:"a1"});
  assert.equal(p.data.observed?.fields[0].text,"2");
  assert.equal(p.data.observed.firstError.quote,"8 − 6");
  assert.equal(p.data.observed.correction,"尚未标记");
  await p.markAttempt();
  assert.equal(writes.length,1);
  assert.equal(writes[0].path,"/mistakes/m1/attempts/a1/actions");
  assert.equal(writes[0].options.method,"POST");
  assert.deepEqual({...writes[0].options.data},{expected_revision:4,action:"mark_corrected",confirmed:true});
  assert.ok(writes[0].options.idempotencyKey);
  assert.equal(p.data.observed.correction,"已订正");
  assert.equal(p.data.observed.review,"待复习");
});

test("08-TP-01/02 saved evidence stays on the record sheet and checks the learning scope separately",async()=>{
  const {page:p}=loadPage("pages/records/index.js",async path=>path.includes("?attempt=")?
    {...await oldRequest(path),subject_id:"math",links:[{concept_id:"c1",name:"加法"}]}:oldRequest(path),{
    Date:Midnight,api:{education:async(_,path)=>{
      if(path==="/capabilities")return caps;
      if(path.endsWith("/a1"))return {...attempt,field_roles:["student_answer"],first_error:null};
      if(/\/(sources|links)$/.test(path))return evidencePage(path,sources,[link]);
      if(path.endsWith("/eligibility"))return {revision:2,subject_id:"math",can_confirm_learning:true,concept_ids:["c1"]};
      if(path.endsWith("/student_answer"))return load("student_answer","2").field;
      throw Error(path);
    }}
  });
  p.setData({childId:"child",canWrite:true});
  await p.switchRecord(tap({mode:"mistake"}));
  const bar={setData(data){this.visible=data.recordOverlayVisible;}};
  p.getTabBar=()=>bar;
  p.mResult({id:"input",phase:"saved",entries:[{item_id:"x",question_id:"m1",attempt_id:"a1",state:"saved"}]});
  await p.mInspect(tap({i:0}));
  assert.equal(p.data.m.detail?.observed?.fields[0].text,"2");
  assert.equal(p.data.m.detail.observed.fields[0].source,"第 1 张 · 第 2 题");
  assert.equal(p.data.m.detail.observed.basis,"AI 核对 · 家长已授权");
  assert.equal(p.data.m.detail.links[0].point,"进位");
  assert.equal(bar.visible,true);
  p.mLearnOpen();
  assert.equal(p.data.m.learnConfirmed,false);
  assert.equal(p.data.m.learnOpen,true);
  assert.equal(p.data.m.learnToday,"2027-01-01");
  assert.equal(p.data.m.learnDate,"2027-01-01");
  p.mLearnClose();
  assert.equal(p.data.m.detail.attempt_id,"a1");
  await p.mInspect(tap({}));
  assert.equal(bar.visible,false);
  assert.equal(p.data.m.receipt.id,"input");
});

test("08-TP-04/05 an inconsistent correction receipt stays unconfirmed, retries reuse the original key",async()=>{
  let count=0;
  const keys=[];
  const {page:p}=loadPage("pages/mistakes/detail.js",oldRequest,{api:{
    newIdempotencyKey:()=>"operation-"+(++count),
    education:async(_,path,opts)=>{
      if(path==="/capabilities")return caps;
      if(path.endsWith("/a1"))return {...attempt,field_roles:[],first_error:null,corrected_at:null};
      if(/\/(sources|links)$/.test(path))return evidencePage(path);
      keys.push(opts.idempotencyKey);
      return {attempt_id:keys.length===1?"other":"a1",operation_id:opts.idempotencyKey,
        corrected_at:attempt.corrected_at,withdrawn:false,revision:5};
    }
  }});
  await p.onLoad({id:"m1",attempt:"a1"});
  await p.markAttempt();
  assert.equal(p.data.observed.correction,"尚未标记");
  assert.match(p.data.error,/回执/);
  await p.markAttempt();
  assert.equal(keys[0],keys[1]);
  assert.equal(p.data.observed.correction,"已订正");
});

test("08-TP-05 capability off keeps the old path and a denied read never falls back to it",async()=>{
  for (const denied of [true,false]) {
    let lists=0;
    const {page:p}=loadPage("pages/mistakes/index.js",async path=>{
      if(path.includes("/mistakes?"))lists++;
      return oldRequest(path);
    },{api:{education:async()=>{
      if(denied)throw Object.assign(Error("失权"),{statusCode:403});
      return {...caps,mistake:false};
    }}});
    await p.onShow();
    assert.equal(lists,denied?0:1);
    assert.equal(p.data.error,denied?"失权":"");
  }
});

test("08-TP-03 returning from a detail keeps the loaded window if the same server snapshot is still valid",async()=>{
  const {page:p}=loadPage("pages/mistakes/index.js",oldRequest,{api:{education:async(_,path)=>
    path==="/capabilities"?caps:path.includes("cursor=")?{...page,items:[next],next_cursor:null}:page}});
  await p.onShow();
  await p.next();
  p.view(tap({id:"m2",attempt:"a2"}));
  p.onHide();
  await p.onShow();
  assert.equal(p.data.rows.length,2);
  assert.equal(p.data.rows[1].attempt,"a2");
  assert.equal(p.data.cursor,null);
});

test("08-TP-03 the 30-day Shanghai window has an exclusive next-day bound across a year change",async()=>{
  let request;
  const {page:p}=loadPage("pages/mistakes/index.js",oldRequest,{Date:Midnight,api:{education:async(_,path)=>{
    if(path==="/capabilities")return caps;
    request=path;
    return page;
  }}});
  await p.onShow();
  p.openFilters();
  p.filter(tap({i:3,value:30}));
  await p.apply();
  const query=new URLSearchParams(request.split("?")[1]);
  assert.equal(Date.parse(query.get("from")),Date.parse("2026-12-02T16:00Z"));
  assert.equal(Date.parse(query.get("to")),Date.parse("2027-01-01T16:00Z"));
});

test("08-TP-04/05 a migrated historical attempt is read only on revoked write access",async()=>{
  const writes=[];
  const {page:p}=loadPage("pages/mistakes/detail.js",oldRequest,{api:{education:async(_,path,options)=>{
    if(options)writes.push(options);
    if(path==="/capabilities")return {...caps,writable:false};
    if(/\/(sources|links)$/.test(path))return evidencePage(path);
    return {...attempt,field_roles:[],first_error:null};
  }}});
  await p.onLoad({id:"m1",attempt:"a1"});
  assert.equal(p.data.observed.writable,false);
  await p.markAttempt();
  await p.correctAttempt();
  await p.panel(tap({panel:"again"}));
  assert.equal(p.data.panel,"");
  assert.equal(writes.length,0);
});

test("08-TP-05 a supplement keeps the old receipt and discards a crop completed after a switch",async()=>{
  const removed=[];
  let finish,ready;
  const opened = new Promise(resolve=>{ready=resolve;});
  const {page:p,app}=loadPage("pages/records/index.js",oldRequest,{wx:{
    chooseMedia({success}) { success({tempFiles:[{tempFilePath:"fixture-selected"}]}); },
    navigateTo({events}) {
      if (finish) ready();
      finish=events.learningPhotosDone;
    },
    getFileSystemManager() { return {unlink:({filePath})=>removed.push(filePath)}; }
  }});
  p.setData({childId:"child",canWrite:true});
  await p.switchRecord(tap({mode:"mistake"}));
  const first=p.mChoose();
  finish({paths:["first"],owned:[]});
  await first;
  assert.equal(p.data.m.photos[0],"first");
  p.mResult({id:"original",phase:"partial",entries:[{item_id:"m",state:"incomplete"}]});
  const supplement=p.mSupplement();
  await opened;
  finish({paths:["extra"],owned:[]});
  await supplement;
  assert.equal(p.data.m.photos[0],"extra");
  assert.equal(p.mPrevious.id,"original");
  assert.equal(p.mPrevious.m.receipt.entries[0].item_id,"m");
  const switched=p.mChoose();
  app.globalData.selectedChildId="other";
  finish({paths:["stale"],owned:["stale"]});
  await switched;
  assert.deepEqual(removed,["stale"]);
  assert.equal(p.data.m.photos.length,1);
  assert.equal(p.photoSelection,false);
});

test("08-TP-04 a pending correction cannot be posted to a different child",async()=>{
  let confirm;
  const writes=[];
  const {page:p,app}=loadPage("pages/mistakes/detail.js",oldRequest,{wx:{showModal:a=>{confirm=a.success;}},
    api:{education:async(_,path,opts)=>{
      if(opts)writes.push(opts);
      if(/\/(sources|links)$/.test(path))return evidencePage(path);
      return path==="/capabilities"?caps:{...attempt,field_roles:[],first_error:null};
    }}});
  await p.onLoad({id:"m1",attempt:"a1"});
  const write=p.markAttempt(tap({action:"withdraw"}));
  app.globalData.selectedChildId="other";
  confirm({confirm:true});
  await write;
  p.onShow();
  assert.equal(writes.length,0);
  assert.equal(p.data.q,null);
  assert.equal(p.data.observed,null);
});

test("08-TP-01 saved attempt with a mismatched learning grant stays on the detail sheet",async()=>{
  const writes=[];
  const {page:p}=loadPage("pages/records/index.js",async (path,opts)=>{
    if(opts)writes.push(opts);
    return path.includes("?attempt=")?{...await oldRequest(path),subject_id:"math",
      links:[{concept_id:"c1",name:"加法"}]}:oldRequest(path);
  },{api:{education:async(_,path)=>{
    if(path==="/capabilities")return caps;
    if(path.endsWith("/eligibility"))return {revision:2,subject_id:"math",can_confirm_learning:true,concept_ids:["c2"]};
    if(/\/(sources|links)$/.test(path))return evidencePage(path,sources,[link]);
    return {...attempt,field_roles:[],first_error:null,scope_deferred:true};
  }}});
  p.setData({childId:"child",canWrite:true});
  await p.switchRecord(tap({mode:"mistake"}));
  p.mResult({id:"input",phase:"saved",entries:[{item_id:"x",question_id:"m1",attempt_id:"a1",state:"saved"}]});
  await p.mInspect(tap({i:0}));
  assert.equal(p.data.m.detail.eligible,false);
  p.mLearnOpen();
  assert.equal(p.data.m.learnOpen,false);
  assert.equal(p.data.m.detail.attempt_id,"a1");
  await p.mLearnSave();
  assert.equal(writes.length,0);
});
