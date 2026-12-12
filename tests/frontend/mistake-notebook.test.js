const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");
const tap = (data, value) => ({ currentTarget: { dataset: data }, detail: { value } });
const enter = request => loadPage("pages/records/index.js", request).page;

test("record switch keeps the learning draft separate and submits manual mistakes without AI", async () => {
  const writes = [];
  const p = enter(async (path, options) => {
    if (path.endsWith("/subjects")) return [{ id:"math", active:true, kind:"learning", name:"数学" }];
    if (path.endsWith("/curriculum-preferences")) return { items:[] };
    if (path.endsWith("/mistake-capabilities")) return { assisted_supported:false };
    writes.push({ path, ...options });
    return { id: "one", child_id: "child", state: "unclassified" };
  });
  p.setData({ childId:"child", canWrite:true, text:"未提交的学习" });
  await p.switchRecord(tap({mode:"mistake"}));
  assert.equal(p.data.mistakeMode,true);
  assert.equal(p.data.text,"未提交的学习");
  p.mField(tap({field:"mode", value:"manual"}));
  p.mField(tap({field:"question"},"题干"));
  await p.submitMistake();
  assert.equal(writes.length,1);
  assert.equal(writes[0].path,"/children/child/mistakes");
  assert.equal(writes[0].data.confirmed_wrong,true);
  assert.equal(writes[0].data.question,"题干");
  assert.ok(writes[0].idempotencyKey);
  assert.equal(p.data.m.receipt.saved_ids[0],"one");
});

test("a marked sheet with no visible mark offers number selection, never an automatic all command", async () => {
  const cmds=[];
  const p=enter(async (path,opts) => {
    if(path.endsWith("/subjects"))return [{id:"s",name:"数学",active:true,kind:"learning"}];
    if(path.endsWith("preferences"))return {items:[]};
    if(path.endsWith("recognize")) { cmds.push(opts.data); return {id:"i",phase:"needs_selection",pending:[],saved_ids:[]}; }
    return {id:"i",phase:"uploading",media_ids:["a"],revision:1};
  });
  p.setData({childId:"child"});
  await p.switchRecord(tap({mode:"mistake"}));
  p.setData({"m.photos":["synthetic"]});
  await p.submitMistake();
  assert.equal(cmds[0].mode,"marked");
  assert.equal(cmds[0].confirmed_all,undefined);
  assert.equal(p.data.m.mode,"numbers");
  await p.submitMistake();
  assert.equal(cmds.length,1);
  p.mField(tap({field:"numbers"},"1，3"));
  await p.submitMistake();
  assert.equal([...cmds[1].numbers].join(),"1,3");
});
test("record region uses bounded fractions and is discarded when changing child",async()=>{
  const {page:p}=loadPage("pages/records/index.js",async path=>path.endsWith("subjects")?[]:{items:[]},{
    wx:{createSelectorQuery:()=>({in(){return this;},select(){return this;},
      boundingClientRect(fn){fn({left:20,top:100,width:200,height:400});return this;},exec(){}})}
  });
  p.setData({childId:"child"});
  await p.switchRecord(tap({mode:"mistake"}));
  p.regionStart({touches:[{clientX:70,clientY:200}]});
  p.regionEnd({changedTouches:[{clientX:255,clientY:300}]});
  assert.deepEqual([...p.data.m.regions[0].box],[.25,.25,.75,.25]);
  p.resetMistake();
  assert.equal(p.data.m.regions.length,0);
});
test("failed next page retains 100 rows, successful next group replaces them and filters reset",async()=>{
  let failed=false;
  const {page:p}=loadPage("pages/mistakes/index.js",async path=>{
    if (path==="/children")return [{id:"child",name:"甲",active:true}];
    if(path.endsWith("/subjects"))return [];
    if(path.endsWith("/mistake-concepts"))return {items:[]};
    const n=Number(path.match(/cursor=(\d+)/)?.[1]||0);
    if(n===5&&!failed){ failed=true; throw Error("网络错误"); }
    return {next_cursor:String(n+1),total:155,items:Array.from({length:20},(_,i)=>({id:n*20+i,links:[],occurred_at:"2026-03-01"}))};
  });
  await p.onShow();
  for(let n=0;n<4;n++)await p.next();
  assert.equal(p.data.rows.length,100);
  await p.next();
  assert.equal(p.data.rows.length,100);
  assert.equal(p.data.cursor,"5");
  await p.retry();
  assert.equal(p.data.rows[0].id,100);
  assert.equal(p.data.rows.length,20);
  await p.filter(tap({i:2},1));
  assert.equal(p.data.rows[0].id,0);
  assert.equal(p.data.selected.state,"unclassified");
});
test("detail conflict keeps the parent's local edits, reapply uses the newest revision",async()=>{
  const q={id:"one",revision:1,question:"题干",child_id:"child",links:[],occurred_at:"2026-04-01"};
  let current=q;
  const commands=[];
  const {page:p}=loadPage("pages/mistakes/detail.js",async (path,opts)=>{
    if(!opts)return current;
    commands.push(opts.data);
    if(commands.length===1) {current={...q,revision:2,answer:"3"};throw Object.assign(Error("冲突"),{statusCode:409});}
    return {...current,...opts.data,revision:3};
  });
  await p.onLoad({id:q.id});
  p.panel(tap({panel:"edit"}));
  p.field(tap({field:"note"},"本地内容"));
  await p.save(tap({action:"edit"}));
  assert.equal(p.data.fields.note,"本地内容");
  assert.equal(p.data.latest.revision,2);
  await p.save(tap({action:"reapply"}));
  assert.equal(commands[1].expected_revision,2);
  assert.equal(commands[1].answer,undefined);
  assert.equal(p.data.q.answer,"3");
  assert.equal(p.data.q.note,"本地内容");
});
test("no confirmed write after dismissal or family switch",async()=>{
  const writes=[];
  const {page:p,app}=loadPage("pages/mistakes/detail.js",async (path,opts)=>{
    if(opts)writes.push(opts);
    return {revision:1,id:"one",links:[{concept_id:"c"}],child_id:"child",occurred_at:"2026-04-01"};
  },{wx:{showModal:({success})=>success({confirm:false})}});
  await p.onLoad({id:"one"});
  p.panel(tap({panel:"learn"}));
  await p.save(tap({action:"learn"}));
  p.close();
  await p.save(tap({action:"remove"}));
  app.globalData.selectedChildId="other";
  p.onShow();
  assert.equal(p.data.q,null);
  assert.equal(writes.length,0);
});
test("switching children confirms an unsaved mistake once and never prompts for a saved receipt",async()=>{
  for (const saved of [false,true]) {
    let prompts=0;
    const children=[{id:"child",active:true},{id:"other",active:true}];
    const {page:p}=loadPage("pages/records/index.js",async path=>{
      if(path==="/children")return children;
      return path.endsWith("subjects")?[]:{items:[]};
    },{wx:{showModal:({success})=>{prompts++;success({confirm:saved?false:prompts===1});}}});
    p.setData({children,childId:"child"});
    p.refreshHistory=p.loadIntake=async()=>{};
    await p.switchRecord(tap({mode:"mistake"}));
    p.setData({"m.question":"仅属于原档案","m.receipt":saved?{phase:"saved"}:null});
    await p.changeChild(tap({},1));
    assert.equal(prompts,saved?0:1);
    assert.equal(p.data.childId,"other");
    assert.equal(p.data.m.question,"");
  }
});
