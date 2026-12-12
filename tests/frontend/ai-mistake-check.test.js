const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");
const tap = data => ({ currentTarget:{dataset:data} });
const uncertain = { item_id:"n", number:"3", state:"pending", can_decide:true, stem:"3 × 4", answer:"11" };
const receipt = { id:"batch", child_id:"child", revision:3, entries:[uncertain], pending:["3"], saved_ids:[], phase:"needs_material", pending_count:1 };
const dialog = {showModal:({success})=>success({confirm:true})};
async function record(callback, capability=true) {
  const instance=loadPage("pages/records/index.js", async(path,opts)=>{
    if(path.endsWith("/subjects")) return [{id:"s",name:"数学",active:true,kind:"learning"}];
    if(path.endsWith("preferences")) return {items:[]};
    if(path.endsWith("capabilities")){
      if(!capability) throw Object.assign(new Error("old API"),{statusCode:404});
      return {assisted_supported:true};
    }
    return callback(path,opts);
  },{wx:dialog});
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
