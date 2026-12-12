const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { loadPage } = require("./harness");
const scope = { familyId:"family", selectedChildId:"child", currentMember:{id:"parent",role:"editor"} };

test("6B registers the mistake tab while retaining the calendar compatibility route", () => {
  const config = JSON.parse(fs.readFileSync("apps/miniprogram/app.json"));
  assert.deepEqual(config.tabBar.list.map(x => x.pagePath), ["today","mistakes","records","reports","settings"].map(x => `pages/${x}/index`));
  assert.ok(config.pages.includes("pages/calendar/index"));
  const {page}=loadPage("custom-tab-bar/index.js");
  assert.deepEqual([...page.data.tabs.map(x=>x.pagePath.slice(1))],config.tabBar.list.map(x=>x.pagePath));
  assert.deepEqual([...page.data.tabs.map(x=>x.text)],config.tabBar.list.map(x=>x.text));
  assert.equal(page.data.tabs[1].glyph,"mistakes");
});

test("calendar forwards only a bounded schedule intent without any request or write", async () => {
  const routes = [];
  const {page,app} = loadPage("pages/calendar/index.js", () => { throw Error("compatibility page must not fetch"); },
    {globalData:scope,wx:{switchTab:r => routes.push(r.url)}});
  page.onLoad({day:"2026-12-11",child_id:"child",event_id:"event",source:"calendar"});
  await page.onShow();
  assert.deepEqual(routes,["/pages/today/index"]);
  assert.equal(app.globalData.scheduleIntent.day,"2026-12-11");
  assert.equal(app.globalData.scheduleIntent.eventId,"event");
  assert.equal(app.globalData.scheduleIntent.familyId,"family");
});

test("invalid legacy links fall back to Today without forwarding an edit intent", async () => {
  const notices=[];
  const {page,app} = loadPage("pages/calendar/index.js", null, {globalData:scope,wx:{showToast:r=>notices.push(r.title),switchTab:r=>r.success()}});
  page.onLoad({day:"2026-02-30",event_id:"event",source:"calendar",create:"1"});
  await page.onShow();
  assert.equal(app.globalData.scheduleIntent,undefined);
  assert.equal(notices.length,1);
});

test("opening notebook uses switchTab, while a detail retains the current tab stack", () => {
  const tabs=[],pages=[];
  const {exports:actions}=loadPage("pages/mistakes/actions.js",null,{wx:{switchTab:r=>tabs.push(r.url),navigateTo:r=>pages.push(r.url)}});
  actions.open(); actions.open("a/b");
  assert.deepEqual(tabs,["/pages/mistakes/index"]);
  assert.deepEqual(pages,["/pages/mistakes/detail?id=a%2Fb"]);
});

test("mistake entry refuses an unscoped or stale intent and protects existing learning input", async () => {
  for (const valid of [false,true]) {
    let prompts=0;
    const routes=[];
    const {page,app}=loadPage("pages/records/index.js",null,{globalData:{...scope,recordIntent:{type:"mistake",childId:"child",familyId:valid?"family":"other",scope:"family//parent/editor/child",expiresAt:Date.now()+60000}},
      wx:{showModal:r=>{prompts++;r.success({confirm:false});},switchTab:r=>routes.push(r.url)}});
    page.load=async()=>{};
    page.setData({childId:"child",text:"现有内容",hasText:true});
    await page.onShow();
    assert.equal(page.data.mistakeMode,false);
    assert.equal(page.data.text,"现有内容");
    assert.equal(prompts,valid?1:0);
    assert.equal(app.globalData.recordIntent,undefined);
    assert.deepEqual(routes,valid?["/pages/mistakes/index"]:[]);
  }
});

test("confirmed scoped entry preserves learning input and initialises the mistake form once", async () => {
  let initialised=0;
  const {page,app}=loadPage("pages/records/index.js",null,{globalData:{...scope,recordIntent:{
    type:"mistake",childId:"child",familyId:"family",scope:"family//parent/editor/child",expiresAt:Date.now()+60000}}});
  page.load=async()=>{}; page.newMistake=async()=>{initialised++;};
  page.setData({childId:"child",text:"保留输入",photos:["synthetic-path"]});
  await page.onShow();
  assert.equal(page.data.mistakeMode,true);
  assert.equal(page.data.text,"保留输入");
  assert.deepEqual([...page.data.photos],["synthetic-path"]);
  assert.equal(app.globalData.recordIntent,undefined);
  await page.onShow();
  assert.equal(initialised,1);
});

test("viewer, busy, expired and other-child entry intents cannot change the active form", async () => {
  for (const change of [{canWrite:false},{saving:true},{expiresAt:0},{targetChild:"other"}]) {
    const {page,app}=loadPage("pages/records/index.js",null,{globalData:{...scope,recordIntent:{
      type:"mistake",childId:change.targetChild||"child",familyId:"family",scope:"family//parent/editor/child",
      expiresAt:change.expiresAt??Date.now()+60000}}});
    page.load=async()=>{};
    page.setData({childId:"child",...change});
    await page.onShow();
    assert.equal(page.data.mistakeMode,false);
    assert.equal(app.globalData.recordIntent,undefined);
  }
});

test("a failed calendar handoff clears the shared intent and retry keeps the original date", async () => {
  let tries=0;
  const {page,app}=loadPage("pages/calendar/index.js",null,{globalData:scope,wx:{switchTab:r=>{if(!tries++)r.fail();else r.success();}}});
  page.onLoad({day:"2026-11-30"}); await page.onShow();
  assert.equal(app.globalData.scheduleIntent,undefined);
  assert.ok(page.data.error);
  await page.onShow();
  assert.equal(app.globalData.scheduleIntent.day,"2026-11-30");
});

test("explicit learning entry restores the learning form without erasing a mistake draft",async()=>{
  for(const [source,method] of [["today","recordLearning"],["reports","goRecord"]]){
    const {page:from,app:start}=loadPage(`pages/${source}/index.js`,null,{globalData:scope});
    from.setData({childId:"child"});
    from[method]();
    for(const accepted of [true,false]){
      let prompts=0;
      const {page,app}=loadPage("pages/records/index.js",null,{globalData:{...scope,recordIntent:start.globalData.recordIntent},
        wx:{showModal:opts=>{prompts++;opts.success({confirm:accepted});}}});
      page.setData({childId:"child",mistakeMode:true,"m.question":"未交的错题",text:"学习原文"});
      page.load=()=>page.consumeRecordIntent();
      await page.onShow();
      assert.equal(page.data.mistakeMode,!accepted);
      assert.equal(page.data.m.question,"未交的错题");
      assert.equal(page.data.text,"学习原文");
      assert.equal(prompts,1);
      assert.equal(app.globalData.recordIntent,undefined);
      await page.onShow();
      assert.equal(prompts,1);
    }
  }
});

test("reselecting the record tab keeps its mode, a scoped new learning intent switches even after receipt",async()=>{
  const {page,app}=loadPage("pages/records/index.js",null,{globalData:scope});
  page.setData({childId:"child",mistakeMode:true,"m.receipt":{phase:"saved"}});
  page.load=()=>page.consumeRecordIntent();
  await page.onShow();
  assert.equal(page.data.mistakeMode,true);
  app.globalData.recordIntent={childId:"other",view:"new"};
  await page.onShow();
  assert.equal(page.data.mistakeMode,true);
  app.globalData.recordIntent={childId:"child",view:"new"};
  await page.onShow();
  assert.equal(page.data.mistakeMode,false);
  assert.equal(page.data.m.receipt.phase,"saved");
});

test("learning intent is consumed once and ignores busy or late confirmations across owners",async()=>{
  for(const stop of ["busy","hidden","family","child","viewer"]){
    let prompted=0;
    const {page,app}=loadPage("pages/records/index.js",null,{globalData:{...scope,recordIntent:{childId:"child",view:"new"}},
      wx:{showModal:options=>{
        prompted++;
        if(stop==="hidden")page.onHide();
        if(stop==="family")app.globalData.familyId="another";
        if(stop==="child")app.globalData.selectedChildId="another";
        if(stop==="viewer")app.globalData.currentMember={id:"parent",role:"viewer"};
        options.success({confirm:true});
      }}});
    page.setData({childId:"child",mistakeMode:true,"m.busy":stop==="busy","m.question":"未提交"});
    page.load=()=>page.consumeRecordIntent();
    await page.onShow();
    assert.equal(page.data.mistakeMode,true);
    assert.equal(app.globalData.recordIntent,undefined);
    assert.equal(prompted,stop==="busy"?0:1);
  }
});

test("custom tab selection comes from its pagePath and stale calendar badges do not move", () => {
  const {page}=loadPage("custom-tab-bar/index.js",null,{globalData:{tabBadges:{calendar:8,records:2}},getCurrentPages:()=>[{route:"pages/mistakes/index"}]});
  page.methods.syncSelected.call(page); page.methods.syncBadges.call(page);
  assert.equal(page.data.selected,1);
  assert.equal(page.data.badges.records,2);
  assert.equal(page.data.badges.mistakes,undefined);
});
