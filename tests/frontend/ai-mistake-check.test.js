const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { loadPage } = require("./harness");
const tap = data => ({ currentTarget:{dataset:data} });
const uncertain = { item_id:"n", number:"3", state:"pending", can_decide:true, stem:"3 × 4", answer:"11" };
const receipt = { id:"batch", child_id:"child", revision:3, entries:[uncertain], pending:["3"], saved_ids:[], phase:"needs_material", pending_count:1 };
const dialog = {showModal:({success})=>success({confirm:true})};
async function record(callback, capability=true, options={}) {
  const instance=loadPage("pages/records/index.js", async(path,opts)=>{
    if(path.endsWith("/subjects")) return [{id:"s",name:"数学",active:true,kind:"learning"}];
    if(path.endsWith("preferences")) return {items:[]};
    if(path.endsWith("capabilities")){
      if(!capability) throw Object.assign(new Error("old API"),{statusCode:404});
      return {assisted_supported:true};
    }
    return callback(path,opts);
  },{...options,wx:{...dialog,...options.wx}});
  instance.page.setData({childId:"child",canWrite:true});
  await instance.page.switchRecord(tap({mode:"mistake"}));
  return instance;
}

test("assisted capability, bounded scope and manual fallback on old service",async()=>{
  const modes=[];
  for(const enabled of [true,false]){
    const {page:p}=await record(async(path,opts)=>{
      if(path.endsWith("recognize")) { modes.push(opts.data.mode);return receipt; }
      return {id:"batch",revision:1,phase:"uploading",media_ids:["page"]};
    },enabled);
    p.setData({"m.photos":["synthetic"]});
    await p.submitMistake();
    assert.equal(p.data.m.receipt.id,"batch");
  }
  assert.deepEqual(modes,["assisted","marked"]);
});

test("only a versioned parent decision is sent, repeated taps cannot save twice",async()=>{
  const writes=[];
  const {page:p}=await record(async(path,opts)=>{
    writes.push({path,...opts});
    return {...receipt,phase:"saved",pending:[],excluded_count:1,pending_count:0,entries:[{...uncertain,state:"excluded"}]};
  });
  p.mResult(receipt);
  p.mInspect(tap({i:0}));
  assert.equal(p.data.m.focus.number,"3");
  await Promise.all([p.mDecide(tap({choice:"correct"})),p.mDecide(tap({choice:"wrong"}))]);
  assert.equal(writes.length,1);
  assert.equal(writes[0].path,"/mistake-inputs/batch/decisions");
  assert.deepEqual({...writes[0].data},{expected_revision:3,item_id:"n",decision:"correct"});
  assert.ok(writes[0].idempotencyKey);
  assert.equal(p.data.m.receipt.excluded_count,1);
  assert.equal(p.data.m.focus,null);
});

test("saved items load only the selected attempt inside the current recording page",async()=>{
  const navigation=[],reads=[];
  const saved={...uncertain,state:"saved",question_id:"q",attempt_id:"a",can_decide:false};
  const {page:p}=await record(async path=>{
    reads.push(path);
    return {id:"q",child_id:"child",attempt_id:"a",question:"3 × 4",answer:null,reason:null,
      reference_answer:"12",sources:[],input_id:"batch",item_id:"n",expected_revision:3,can_decide:true};
  },true,{wx:{navigateTo:r=>navigation.push(r.url),switchTab:r=>navigation.push(r.url)}});
  p.mResult({...receipt,entries:[saved],saved_ids:["q"],saved_count:1,pending_count:0,phase:"saved"});
  await p.mInspect(tap({i:0}));
  assert.deepEqual(navigation,[]);
  assert.deepEqual(reads,["/mistakes/q?attempt=a"]);
  assert.equal(p.data.m.focus.question_id,"q");
  assert.equal(p.data.m.detail.reference_answer,"12");
  assert.equal(p.data.m.detail.answer,null);
  assert.equal(p.data.m.detail.reason,null);
  await p.mInspect(tap({}));
  assert.equal(p.data.m.focus,null);
  assert.equal(p.data.m.detail,null);
  assert.equal(p.data.m.receipt.saved_count,1);
});

test("late saved question details cannot follow a changed family into the inline result",async()=>{
  let resolve;
  const {page:p,app}=await record(()=>new Promise(done=>{resolve=done;}));
  p.mResult({...receipt,entries:[{...uncertain,question_id:"q",attempt_id:"a"}]});
  const pending=p.mInspect(tap({i:0}));
  app.globalData.familyId="another";
  if(resolve)resolve({id:"q",child_id:"child",question:"迟到原题",answer:"私有作答"});
  await pending;
  assert.ok(!p.data.m.detail || p.data.m.detail.question!=="迟到原题");
});

test("inline correction targets the loaded attempt and keeps its batch receipt",async()=>{
  const writes=[],navigation=[];
  const {page:p}=await record(async(path,options)=>{
    if(options){writes.push({path,...options});return {...receipt,phase:"saved",excluded_count:1};}
    return {id:"q",child_id:"child",attempt_id:"a",input_id:"batch",item_id:"n",expected_revision:7,can_decide:true};
  },true,{wx:{navigateTo:r=>navigation.push(r.url),navigateBack:()=>navigation.push("back")}});
  p.mResult({...receipt,entries:[{...uncertain,question_id:"q",attempt_id:"a"}]});
  await p.mInspect(tap({i:0}));
  await p.mCorrect();
  assert.equal(writes[0].path,"/mistake-inputs/batch/decisions");
  assert.equal(writes[0].data.expected_revision,7);
  assert.equal(writes[0].data.item_id,"n");
  assert.equal(p.data.m.receipt.excluded_count,1);
  assert.equal(p.data.m.detail,null);
  assert.deepEqual(navigation,[]);
});

test("inline learning is a separate default-unchecked confirmation and never navigates",async()=>{
  const writes=[];
  const {page:p}=await record(async(path,options)=>{
    if(options){writes.push({path,...options});return {id:"learning"};}
    return {id:"q",child_id:"child",attempt_id:"a",revision:4,links:[{concept_id:"c",name:"乘法"}]};
  });
  p.mResult({...receipt,entries:[{...uncertain,question_id:"q",attempt_id:"a"}]});
  await p.mInspect(tap({i:0}));
  p.mLearnOpen();
  assert.equal(p.data.m.learnConfirmed,false);
  await p.mLearnSave();
  assert.equal(writes.length,0);
  p.mLearnField({currentTarget:{dataset:{field:"confirmed"}},detail:{value:["confirmed"]}});
  await p.mLearnSave();
  assert.equal(writes[0].path,"/mistakes/q/learning-command");
  assert.equal(writes[0].data.attempt_id,"a");
  assert.deepEqual(Array.from(writes[0].data.concept_ids),["c"]);
  assert.equal(p.data.m.receipt.id,"batch");
});

test("detail and learning sheets isolate the receipt and restore the exact selected attempt",async()=>{
  const {page:p,app}=await record(async(path,options)=>options?{id:"learning"}:
    {id:"q",child_id:"child",attempt_id:"a",revision:4,links:[{concept_id:"c"}]});
  const bar={data:{},setData(value){Object.assign(this.data,value);}};
  p.getTabBar=()=>bar;
  p.mResult({...receipt,entries:[{...uncertain,question_id:"q",attempt_id:"a"}]});
  await p.mInspect(tap({i:0}));
  assert.equal(bar.data.recordOverlayVisible,true);
  assert.equal(p.data.m.detail.attempt_id,"a");
  p.mLearnOpen();
  assert.equal(bar.data.recordOverlayVisible,true);
  assert.equal(p.data.m.learnOpen,true);
  p.mLearnClose();
  assert.equal(bar.data.recordOverlayVisible,true);
  assert.equal(p.data.m.detail.attempt_id,"a");
  p.mLearnOpen();
  p.mLearnField({currentTarget:{dataset:{field:"confirmed"}},detail:{value:["confirmed"]}});
  await p.mLearnSave();
  assert.equal(bar.data.recordOverlayVisible,true);
  p.mLearnOpen();
  await p.mInspect(tap({i:0}));
  assert.equal(bar.data.recordOverlayVisible,true);
  await p.mInspect(tap({}));
  assert.equal(bar.data.recordOverlayVisible,false);
  assert.equal(p.data.m.receipt.id,"batch");
  await p.mInspect(tap({i:0}));
  p.mLearnOpen();
  p.onHide();
  assert.equal(bar.data.recordOverlayVisible,false);
  assert.equal(p.data.m.learnOpen,false);
  p.hidden=false;
  app.globalData.familyId="changed";
  p.mLearnOpen();
  assert.equal(p.data.m.learnOpen,false);
  assert.equal(bar.data.recordOverlayVisible,false);
});

test("approved current-batch detail is a separate scrollable modal outside the hidden background",()=>{
  const index=fs.readFileSync("apps/miniprogram/pages/records/index.wxml","utf8");
  const receipt=fs.readFileSync("apps/miniprogram/pages/records/mistakes.wxml","utf8");
  assert.match(index,/aria-hidden="{{gradeConfirmationVisible \|\| m.learnOpen \|\| !!m.focus}}"/);
  assert.match(index,/<include src="\.\/mistake-detail.wxml" \/>/);
  assert.doesNotMatch(receipt,/wx:if="{{m.focus}}" class="pk-card/);
  const detail=fs.readFileSync("apps/miniprogram/pages/records/mistake-detail.wxml","utf8");
  assert.match(detail,/wx:if="{{m.focus && !m.learnOpen}}"/);
  assert.match(detail,/class="pk-sheet m-detail-sheet"[^>]*aria-role="dialog"[^>]*aria-modal="{{true}}"/);
  assert.match(detail,/class="icon-btn m-detail-close"[^>]*bindtap="mInspect"/);
  assert.match(detail,/<scroll-view class="sheet-body m-form" scroll-y>/);
  assert.match(detail,/返回本批回执/);
});

test("failed model processing still accepts a manually confirmed photo with unknown answer",async()=>{
  const writes=[];
  const {page:p}=await record(async(path,options)=>{
    if(options)writes.push({path,...options});
    return path.endsWith("recognize")?{...receipt,phase:"saved",entries:[]}:
      {id:"manual-batch",revision:1,phase:"uploading",media_ids:["page"]};
  },false);
  p.mResult({id:"failed-batch",revision:1,phase:"failed",entries:[],saved_ids:[]});
  p.mField(tap({field:"mode",value:"manual"}));
  p.setData({"m.photos":["synthetic"],"m.question":"原图题目"});
  await p.submitMistake();
  const selection=writes.find(item=>item.path.endsWith("recognize")).data;
  assert.equal(selection.mode,"manual");
  assert.equal(selection.confirmed_all,true);
  assert.equal(selection.manual_answer,null);
  assert.equal(selection.manual_note,null);
  assert.equal(p.data.m.receipt.phase,"saved");
});

test("partial failed receipts retry only the original unresolved input",async()=>{
  const calls=[];
  const {page:p}=await record(async(path,options)=>{
    calls.push({path,...options});
    return {...receipt,phase:"saved",pending_count:0};
  });
  p.mResult({...receipt,phase:"failed",saved_ids:["already-saved"],saved_count:1});
  await p.submitMistake();
  assert.equal(calls.length,1);
  assert.equal(calls[0].path,"/mistake-inputs/batch/recognize");
  assert.equal(calls[0].data.input_revision,3);
});

test("photo mistake uses the first explicit submission instant and keeps it after midnight retry",async()=>{
  let now="2026-12-12T15:57:08.000Z";
  class Clock extends Date {
    constructor(...args){ super(...(args.length?args:[now])); }
    static now(){return Date.parse(now);}
  }
  const starts=[];
  const {page:p}=await record(async(path,options)=>{
    if(path.endsWith("/mistake-inputs")){
      starts.push(options);
      if(starts.length===1)throw new Error("暂时离线");
      return {id:"batch",phase:"uploading",media_ids:["page"]};
    }
    if(path.endsWith("/recognize"))return receipt;
    return {id:"batch",revision:1,phase:"uploading",media_ids:["page"]};
  },true,{Date:Clock});
  p.setData({"m.photos":["synthetic"]});
  now="2026-12-12T15:59:27.000Z";
  await p.submitMistake();
  now="2026-12-12T16:03:14.000Z";
  await p.submitMistake();
  assert.equal(starts.length,2);
  assert.equal(starts[0].data.occurred_at,"2026-12-12T15:59:27.000Z");
  assert.equal(starts[1].data.occurred_at,starts[0].data.occurred_at);
  assert.equal(starts[1].idempotencyKey,starts[0].idempotencyKey);
});

test("conflict retains evidence until refresh, viewer and switched child cannot decide",async()=>{
  let writes=0;
  const {page:p,app}=await record(async(path,opts)=>{
    if(opts){ writes++; throw Object.assign(new Error("stale"),{statusCode:409}); }
    return {...receipt,revision:4};
  });
  p.mResult(receipt); p.mInspect(tap({i:0}));
  await p.mDecide(tap({choice:"wrong"}));
  assert.match(p.data.m.error,/刷新/);
  assert.ok(p.data.m.focus);
  await p.pollMistake();
  assert.equal(p.data.m.receipt.revision,4);
  p.mInspect(tap({i:0}));
  p.setData({canWrite:false});
  await p.mDecide(tap({choice:"correct"}));
  p.setData({canWrite:true}); app.globalData.selectedChildId="other";
  await p.mDecide(tap({choice:"correct"}));
  assert.equal(writes,1);
});

test("history labels match the source of each attempt",async()=>{
  const basis=["marked","parent_confirmed","ai_checked","numbers"];
  const {page:p}=loadPage("pages/mistakes/detail.js",async path=>path.includes("attempts")?
    {items:basis.map((b,i)=>({basis:b,attempt_id:String(i),occurred_at:"2026-10-10"}))}:
    {id:"q",child_id:"child",occurred_at:"2026-10-10"});
  await p.onLoad({id:"q"});
  await p.panel(tap({panel:"history"}));
  assert.deepEqual(Array.from(p.data.entries,x=>x.evidence),["老师错标","家长确认","AI 判错","家长指定"]);
  const source=require("node:fs").readFileSync("apps/miniprogram/pages/mistakes/detail.wxml","utf8");
  assert.ok(source.includes("{{item.evidence}}"));
});

test("correction has a confirmation and targets just the selected attempt",async()=>{
  const writes=[];
  let confirms=false;
  const {page:p}=loadPage("pages/mistakes/detail.js",async(path,opts)=>{
    if(opts){writes.push({path,...opts});return receipt;}
    return {id:"q",child_id:"child",basis:"ai_checked",input_id:"i",item_id:"k",expected_revision:8,expected:"12",explanation:"三乘四",can_decide:true,attempt_count:2,occurred_at:"2026-10-10"};
  },{wx:{showModal:({success})=>success({confirm:confirms})}});
  await p.onLoad({id:"q"});
  assert.equal(p.data.q.evidence,"AI 判错");
  await p.correctAttempt();
  assert.equal(writes.length,0);
  confirms=true;
  await p.correctAttempt();
  assert.equal(writes[0].path,"/mistake-inputs/i/decisions");
  assert.deepEqual({...writes[0].data},{expected_revision:8,item_id:"k",decision:"correct"});
});
