// Synthetic offline native acceptance only. Production templates/styles are unchanged.
const fs = require("node:fs"), path = require("node:path"), crypto = require("node:crypto");
const root = path.resolve(__dirname, "../../.."), project = "/private/tmp/push-kids-reuse-native-20261207";
const themes = require(path.join(root, "apps/miniprogram/presentation/theme/registry")).listThemes();
const width = Number(process.argv[2] || 390), height = width === 390 ? 844 : 932;
const out = path.join(__dirname, "native", String(width)); fs.mkdirSync(out, { recursive: true });
const source = fs.readFileSync(path.join(project, "theme-source-sha256.json"));
fs.writeFileSync(path.join(out, "source-sha256.json"), source);
const hash = data => crypto.createHash("sha256").update(data).digest("hex");
const socket = new WebSocket("ws://127.0.0.1:9631"), waiting = new Map(); let sequence = 0;
socket.onmessage = event => { const message = JSON.parse(event.data), handler = waiting.get(message.id); if (handler) { waiting.delete(message.id); handler(message); } };
function send(method, params = {}) { return new Promise((resolve, reject) => {
  const id = String(++sequence), timer = setTimeout(() => { waiting.delete(id); reject(Error(method + " timeout")); }, 12000);
  waiting.set(id, message => { clearTimeout(timer); message.error ? reject(Error(JSON.stringify(message.error))) : resolve(message.result); });
  socket.send(JSON.stringify({ id, method, params }));
}); }
const call = async (functionDeclaration, args = []) => (await send("App.callFunction", { functionDeclaration, args })).result;
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
const material = { id: "m1", name: "英语名词单复数", knowledge_id: "k1", status: "ready", rules: [{ id: "r1", text: "名词复数的常见变化：-s、-es 与 y 词尾。" }],
  exam_points: [{ id: "p1", label: "两类 y 词尾的变化", rule: "辅音字母加 y 结尾时，去掉 y 再加 ies；元音字母加 y 结尾时，保留 y 直接加 s。先看 y 前面的字母。", example: "baby → babies；boy → boys。" }] };
const question = { id: "q1", topic: "两类 y 词尾的变化", prompt: "写出 baby 和 boy 的复数形式。", answer: "babies；boys。", explanation: "baby 的 y 前是辅音字母；boy 的 y 前是元音字母。", expanded: false };
const qdata = { name: material.name, subjectName: "英语", loading: false, loadingMore: false, questions: [question], material, materialLoaded: true, materialLoading: false,
  materialPageNumber: 1, materialNextCursor: "next", materialHasPrevious: false, status: "ready", statusText: "", error: "", errorKind: "", readOnly: false };
const item = { knowledge_id: "k1", knowledge_name: material.name, subject_id: "en", subject_name: "英语", review_id: "r1", review_count: 0, reviewCountText: "已复习0次", lastReviewText: "尚未复习", compactDateText: "建议12月8日", arrangementText: "等待安排", review_status: "normal", can_schedule: true };
const inventory = { childId: "synthetic", loaded: true, loading: false, items: [item], groups: [{ key: "en", name: "英语", tone: "english", mark: "英", expanded: true, entries: [item] }], total: 1, nextCursor: "next", pageNumber: 1, canWrite: true, error: "" };
const record = { loading: false, error: "", readOnly: true, titleText: "今天的学习记录", statusLabel: "已确认", id: "synthetic-record", submission: { child_id: "synthetic", state: "confirmed", time_label: "12月7日", submitted_label: "12月7日" },
  detailView: { hasRecord: true, summary: "练习名词复数变化。", knowledgeCount: 1, knowledge: [{ id: "k1", name: material.name, category: "英语", reviewMaterial: material }], curriculumReviews: [] } };
const cases = [];
function add(name, route, data, extra = {}) { cases.push({ name, route: "pages/" + route, data, ...extra }); }
add("details", "knowledge-questions/index", qdata, { required: [".review-material-point-rule", ".review-material-example", ".worksheet-question"] });
add("answer", "knowledge-questions/index", { ...qdata, questions: [{ ...question, expanded: true }] }, { required: [".worksheet-solution"] });
add("material-loading", "knowledge-questions/index", { ...qdata, material: null, materialLoading: true, materialLoaded: false, materialNextCursor: "" });
add("material-error", "knowledge-questions/index", { ...qdata, material: null, materialError: "复习明细读取失败，请重试。", materialNextCursor: "" }, { required: [".worksheet-question", ".worksheet-field-error"] });
add("empty", "knowledge-questions/index", { ...qdata, material: null, materialNextCursor: "", questions: [], statusText: "暂无建议题" });
add("missing", "knowledge-questions/index", { ...qdata, material: { ...material, status: "needs_confirmation" }, status: "needs_confirmation", statusText: "待补充" });
add("question-error", "knowledge-questions/index", { ...qdata, questions: [], errorKind: "read", error: "建议题读取失败" }, { required: [".review-material-point-rule"] });
add("readonly-long", "knowledge-questions/index", { ...qdata, name: "根据句意选择词语并写完整句：人物、时间、地点和动作的表达", readOnly: true,
  material: { ...material, exam_points: [{ ...material.exam_points[0], label: "判断完整词义并结合上下文选择正确表达".repeat(3), rule: "先结合上下文理解词义，再检查完整句子中的人物、时间、地点和动作。".repeat(4), example: "昨天／作天——表示今天的前一天，正确写法是昨天。".repeat(3) }] } });
add("pagination", "knowledge-questions/index", { ...qdata, materialPageNumber: 2, materialHasPrevious: true, questions: [{ ...question, expanded: true }] });
for (const view of ["time", "subject", "count"]) {
  add("inventory-" + view, "review-inventory/index", { ...inventory, view, subjectId: "en", selectedSubjectName: "英语" }, { required: [".detail-link"] });
  add("report-" + view, "reports/index", { loading: false, report: {}, metrics: [], subjects: [], activityRows: [], urgencyPages: [], activityPages: [], childId: "synthetic", inventoryExpanded: true, isEmpty: true }, { component: true, inventory: { ...inventory, view, subjectId: "en", selectedSubjectName: "英语" }, required: [".detail-link"], scroll: "#report-edit-plan" });
}
add("inventory-menu", "review-inventory/index", { ...inventory, actionMenuId: "k1", actionMenuGroup: "en", target: item }, { required: [".detail-link", ".action-menu"] });
add("inventory-readonly", "review-inventory/index", { ...inventory, canWrite: false }, { required: [".detail-link"], absent: [".more"] });
add("inventory-delete", "review-inventory/index", { ...inventory, target: item, deleting: true }, { required: [".confirm-delete"] });
add("report-menu", "reports/index", { loading: false, report: {}, metrics: [], subjects: [], activityRows: [], urgencyPages: [], activityPages: [], childId: "synthetic", inventoryExpanded: true, isEmpty: true },
  { component: true, inventory: { ...inventory, actionMenuId: "k1", actionMenuGroup: "en", target: item }, required: [".detail-link", ".action-menu"], scroll: "#report-edit-plan" });
add("report-delete", "reports/index", { loading: false, report: {}, metrics: [], subjects: [], activityRows: [], urgencyPages: [], activityPages: [], childId: "synthetic", inventoryExpanded: true, isEmpty: true },
  { component: true, inventory: { ...inventory, target: item, deleting: true }, required: [".confirm-delete"] });
add("record", "record-detail/index", record, { required: [".review-material-point-rule", ".review-material-example"] });
add("confirm-readonly", "submission/confirm", record, { required: [".review-material-point-rule", ".review-material-example"] });
add("record-no-example", "record-detail/index", { ...record, detailView: { ...record.detailView, knowledge: [{ ...record.detailView.knowledge[0], reviewMaterial: { ...material, exam_points: [{ ...material.exam_points[0], example: "" }] } }] } }, { required: [".review-material-point-rule"], absent: [".review-material-example"] });
add("today", "today/index", { loading: false, error: "", childId: "synthetic", child: { id: "synthetic", name: "小满" }, children: [{ id: "synthetic", name: "小满", avatar: "满" }],
  dashboard: { day: "2026-12-07", todo_count: 1, review_materials_enabled: true, daily_tasks: { items: [], total_count: 0 }, review_selection: {} },
  sections: { review: true }, sectionMeta: { review: "今天1项" }, hero: { total: 1, required: 1, minutes: 5, ticks: [] }, canWrite: true,
  todoCards: [{ id: "synthetic-group", subject_name: "英语", items: [{ review_id: "r1", knowledge_id: "k1", knowledge_name: material.name, review_material: { rules: [material.rules[0].text], exam_points: [material.exam_points[0].label] } }] }] }, { todo: true, required: [".pt-material-link"] });

const selectors = [".theme-page", ".page", ".pk-card", ".btn", ".worksheet-state-detail", ".worksheet-field-error", ".worksheet-question", ".worksheet-solution", ".worksheet-prompt", ".worksheet-reveal", ".worksheet-answer", ".review-material-point-label", ".review-material-point-rule", ".review-material-example", ".review-material-open", ".detail-link", ".action-menu", ".more", ".menu-option", ".confirm-delete", ".sheet", ".pt-material-link", ".pt-summary", ".pt-material-lines", ".fb-panel", ".act-done-hit"];
cases.push({ ...cases.find(scene => scene.name === "today"), name: "today-feedback", feedback: true, required: [".pt-material-link", ".fb-panel"] });
cases.push({ ...cases.find(scene => scene.name === "today"), name: "today-entrance", entrance: true });
selectors.push(".empty", ".result-head");
const geometry = `function(selectors,component,todo){return new Promise(resolve=>{
 const p=getCurrentPages().slice(-1)[0],w=wx.getWindowInfo(),hosts=[[p,'page']];
 if(component){const c=p.selectComponent('#inventory-component');if(c)hosts.push([c,'inventory']);}
 if(todo){const c=p.selectComponent('#todo-group-synthetic-group');if(c)hosts.push([c,'todo']);}
 Promise.all(hosts.map(([host,name])=>new Promise(done=>{const q=wx.createSelectorQuery().in(host);
 selectors.forEach(selector=>q.selectAll(selector).fields({rect:true,size:true,computedStyle:['fontSize','color','backgroundColor']}));
 q.exec(rows=>done(selectors.flatMap((selector,i)=>(rows[i]||[]).map(node=>({host:name,selector,...node})))));
 }))).then(rows=>resolve({route:p.route,theme:p.data.theme.id,viewport:{width:w.screenWidth,height:w.screenHeight},nodes:[].concat(...rows)}));
})}`;
const applyFixture = `function(id,data,inventory){this.theme.setTheme(id);this.themeFixture(data);
 const p=getCurrentPages().slice(-1)[0];wx.pageScrollTo({scrollTop:0,duration:0});
 return new Promise(resolve=>wx.nextTick(()=>{const c=p.selectComponent('#inventory-component');if(c&&inventory)c.setData(inventory);resolve(true);}));}`;
const actionSetup = `function(material,question){
 const api=require('./utils/api'),p=getCurrentPages().slice(-1)[0],binding=require('./utils/review-materials').scope();
 this.nativeDetailRequests=[];const app=this;
 api.request=async function(url,options){
  app.nativeDetailRequests.push({url,method:options&&options.method||'GET'});
  if(options&&options.method&&options.method!=='GET')throw Error('Native fixture forbids writes');
  if(url.includes('/questions?'))return {name:material.name,subject_name:'英语',status:'ready',read_only:false,questions:[question],next_cursor:null};
  if(url.includes('/review-materials'))return {name:material.name,subject_name:'英语',read_only:false,
   items:[url.includes('cursor=next')?{...material,id:'m2',rules:[{id:'r2',text:'有些名词的复数需要单独记忆。'}],exam_points:[{id:'p2',label:'常见不规则变化',rule:'记住特殊形式。',example:'child → children；foot → feet。'}]}:material],next_cursor:url.includes('cursor=next')?null:'next'};
  throw Error('Native action fixture has no matching GET');
 };
 p.boundScope=binding;p.visible=true;p.path='/knowledge/k1/review-materials/questions';p.materialPath='/knowledge/k1/review-materials';
 p.materialCursors=[null];p.materialPageIndex=0;p.materialReadOnly=false;p.questionReadOnly=false;
 p.materialScope=binding;p.reviewMaterialScope=binding;
 const c=p.selectComponent('#inventory-component');
 const inventory=c||p;inventory.visible=true;inventory.familyAtLoad='synthetic';inventory.inventoryReadScope=binding;
 return true;
}`;
if (process.argv.includes("--prepare")) {
  const app = path.join(project, "app.js");
  fs.writeFileSync(app, fs.readFileSync(app, "utf8").replace("App({", "App({\n nativeDetailsActionSetup:" + actionSetup + ",\n nativeDetailsApply:" + applyFixture + ",\n nativeDetailsGeometry:" + geometry + ",\n"));
  const component = path.join(project, "components/review-inventory/index.js");
  fs.writeFileSync(component, fs.readFileSync(component, "utf8").replace("  methods,", "  methods: {...methods, applyNativeReviewFixture(serialized){this.setData(JSON.parse(serialized));return true;}},"));
  console.log("Prepared copy-only native geometry helper");
  process.exit(0);
}
let route;
async function navigate(next) {
  const current = await call("function(){const a=getApp();a.gradeConfirmation=null;a.globalData.selectedChildId='synthetic';a.globalData.familyId='synthetic';a.globalData.currentMember={id:'synthetic',role:'manager'};return getCurrentPages().slice(-1)[0].route;}");
  if (next === route && current === next) return;
  if (current !== next) {
    const tabs = ["pages/today/index", "pages/reports/index"];
    if (!tabs.includes(next)) {
      const depth = await call("function(){return getCurrentPages().length;}");
      if (depth > 1) await send("App.callWxMethod", { method: "navigateBack", args: [{ delta: depth - 1 }] });
    }
    try { await send("App.callWxMethod", { method: tabs.includes(next) ? "switchTab" : "navigateTo", args: [{ url: "/" + next }] }); }
    catch (error) {
      const observed = await call("function(){return getCurrentPages().slice(-1)[0].route;}");
      if (observed !== next) throw error;
      console.log("Navigation callback timed out; observed expected route " + next);
    }
  }
  route = next; await pause(700);
}
async function main() {
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  if (process.argv.includes("--actions")) return actions();
  const results = [], failures = []; let consecutiveFailures = 0;
  const filter = process.argv.find(arg => arg.startsWith("--cases="))?.slice(8).split(",");
  const selected = filter ? cases.filter(scene => filter.includes(scene.name)) : cases;
  for (const scene of selected) for (const theme of themes) {
    const name = theme.id + "--" + scene.name;
    try {
      await navigate(scene.route);
      const data = scene.component ? { ...scene.data, children: [{ id: "synthetic", name: "小满", avatar: "满" }], childIndex: 0, canWrite: true } : scene.data;
      await call("function(id,data,inventory){return getApp().nativeDetailsApply(id,data,inventory);}", [theme.id, data, scene.inventory || null]);
      await pause(130);
      if (scene.component) await call("function(data){const c=getCurrentPages().slice(-1)[0].selectComponent('#inventory-component');if(!c)throw Error('Missing inventory fixture host');return c.applyNativeReviewFixture(JSON.stringify(data));}", [scene.inventory]);
      if (scene.feedback) await call("function(){getCurrentPages().slice(-1)[0].selectComponent('#todo-group-synthetic-group').setData({panelId:'r1'});return true;}");
      if (scene.entrance) { await call("function(){getCurrentPages().slice(-1)[0].selectComponent('#todo-group-synthetic-group').setData({panelId:''});wx.pageScrollTo({scrollTop:99999,duration:0});return true;}"); await pause(200); }
      if (scene.scroll) { await call("function(selector){wx.pageScrollTo({selector,duration:0});return true;}", [scene.scroll]); await pause(100); }
      const measured = await call("function(selectors,component,todo){return getApp().nativeDetailsGeometry(selectors,component,todo);}", [selectors, !!scene.component, !!scene.todo]);
      const errors = [];
      if (measured.viewport.width !== width || measured.viewport.height !== height || measured.theme !== theme.id || measured.route !== scene.route) throw Error("Wrong viewport, theme or route: " + measured.route);
      const nodes = measured.nodes.filter(node => node.width > 0 && node.height > 0);
      if (scene.component && (!nodes.some(node => node.host === "inventory" && node.selector === ".result-head") || nodes.some(node => node.host === "inventory" && node.selector === ".empty"))) errors.push("Inventory item/empty fixture contradiction");
      if (scene.entrance && !nodes.some(node => node.host === "todo" && node.selector === ".pt-material-link" && node.top >= 80 && node.bottom <= height - 80)) errors.push("Today entrance not visible in screenshot");
      const overflow = nodes.filter(node => node.left < -1 || node.right > width + 1).map(node => ({ host: node.host, selector: node.selector, left: node.left, right: node.right }));
      for (const selector of scene.required || []) if (!nodes.some(node => node.selector === selector)) errors.push("Missing " + selector);
      for (const selector of scene.absent || []) if (nodes.some(node => node.selector === selector)) errors.push("Unexpected " + selector);
      for (const node of nodes) {
        const existingFeedbackHit = node.host === "todo" && node.selector === ".btn" && nodes.some(hit => hit.host === "todo" && hit.selector === ".act-done-hit" && hit.height >= 43.9);
        if (!existingFeedbackHit && [".btn", ".detail-link", ".review-material-open", ".worksheet-reveal", ".pt-material-link", ".menu-option"].includes(node.selector) && node.height < 43.9) errors.push("Small touch " + node.selector + ":" + node.height);
        if ([".review-material-point-rule", ".review-material-example", ".worksheet-answer"].includes(node.selector) && parseFloat(node.fontSize) < 14) errors.push("Small text " + node.selector);
      }
      const png = await send("App.captureScreenshot"), bytes = Buffer.from(png.data, "base64");
      fs.writeFileSync(path.join(out, name + ".png"), bytes);
      fs.writeFileSync(path.join(out, name + ".json"), JSON.stringify({ ...measured, source: "native wx.createSelectorQuery; synthetic offline copy; production templates/styles exact", validation_errors: errors, horizontal_overflow: overflow, screenshot_sha256: hash(bytes) }, null, 2) + "\n");
      results.push({ name, nodes: nodes.length, validation_errors: errors, horizontal_overflow: overflow, screenshot_errors: [], screenshot_sha256: hash(bytes) });
      consecutiveFailures = 0;
      console.log(name + " " + (errors.length || overflow.length ? "FAIL" : "PASS"));
    } catch (error) { failures.push({ name, error: error.message }); consecutiveFailures++; console.log(name + " ERROR " + error.message); }
    const matrixName = process.argv.find(arg => arg.startsWith("--matrix-name="))?.slice(14) || (filter ? "matrix-extra.json" : "matrix.json");
    fs.writeFileSync(path.join(out, matrixName), JSON.stringify({ width, themes: themes.map(theme => theme.id), groups: results.length, source_manifest_sha256: hash(source), results, failures }, null, 2) + "\n");
    if (consecutiveFailures >= 3) throw Error("Native bridge failed repeatedly; remaining scenes NOT_RUN");
  }
  console.log(JSON.stringify({ width, groups: results.length, failures: failures.length, invalid: results.filter(row => row.validation_errors.length || row.horizontal_overflow.length).length }));
  if (failures.length || results.some(row => row.validation_errors.length || row.horizontal_overflow.length)) process.exitCode = 1;
}
async function tap(selector, index = 0) {
  const { pageId } = await send("App.getCurrentPage");
  const [hostSelector, childSelector] = selector.split(" >>> ");
  let { elements } = await send("Page.getElements", { pageId, selector: hostSelector });
  if (childSelector && elements[0]) ({ elements } = await send("Element.getElements", { pageId, elementId: elements[0].elementId, selector: childSelector }));
  if (!elements[index]) throw Error("Missing native tap target " + selector);
  await send("Element.tap", { pageId, elementId: elements[index].elementId }); await pause(700);
}
async function actions() {
  const results = [];
  const state = () => call("function(){const p=getCurrentPages().slice(-1)[0];return {route:p.route,material:p.data.material&&p.data.material.id,expanded:p.data.questions&&p.data.questions[0]&&p.data.questions[0].expanded,page:p.data.materialPageNumber,requests:getApp().nativeDetailRequests||[]};}");
  const setup = () => call("function(material,question){return getApp().nativeDetailsActionSetup(material,question);}", [material, { id: question.id, exam_point_label: question.topic, prompt: question.prompt, answer: question.answer, explanation: question.explanation }]);
  for (const theme of themes) {
    await navigate("pages/knowledge-questions/index");
    await call("function(id,data){return getApp().nativeDetailsApply(id,data,null);}", [theme.id, qdata]); await setup();
    await tap(".worksheet-reveal"); const open = await state();
    await tap(".material-details-pagination .btn", 1); const next = await state();
    await tap(".material-details-pagination .btn", 0); const previous = await state();
    if (!open.expanded || !next.expanded || next.material !== "m2" || next.page !== 2 || !previous.expanded || previous.material !== "m1") throw Error("Native material/answer action failed");
    const png = await send("App.captureScreenshot"), bytes = Buffer.from(png.data, "base64");
    fs.writeFileSync(path.join(out, theme.id + "--actions-answer.png"), bytes);
    results.push({ name: theme.id + "--answer-and-material-paging", open, next, previous, screenshot_sha256: hash(bytes) });
    for (const view of ["time", "subject", "count"]) for (const host of ["inventory", "report"]) {
      const scene = cases.find(row => row.name === (host === "report" ? "report-" : "inventory-") + view);
      await navigate(scene.route);
      const data = host === "report" ? { ...scene.data, children: [{ id: "synthetic", name: "小满", avatar: "满" }], childIndex: 0 } : scene.data;
      await call("function(id,data){return getApp().nativeDetailsApply(id,data,null);}", [theme.id, data]); await pause(100);
      if (host === "report") {
        await call("function(data){getCurrentPages().slice(-1)[0].selectComponent('#inventory-component').setData(data);wx.pageScrollTo({selector:'#report-edit-plan',duration:0});return true;}", [scene.inventory]); await pause(100);
      }
      await setup();
      await tap(host === "report" ? "#inventory-component >>> .detail-link" : ".detail-link");
      const entered = await state();
      if (entered.route !== "pages/knowledge-questions/index") throw Error("Native inventory navigation failed " + host);
      await send("App.callWxMethod", { method: "navigateBack", args: [{ delta: 1 }] }); await pause(500);
      const back = await state(); if (back.route !== scene.route) throw Error("Native return failed");
      results.push({ name: theme.id + "--" + host + "-" + view + "-navigation", entered: entered.route, returned: back.route });
    }
    for (const name of ["record", "confirm-readonly", "today"]) {
      const scene = cases.find(row => row.name === name); await navigate(scene.route);
      await call("function(id,data){return getApp().nativeDetailsApply(id,data,null);}", [theme.id, scene.data]); await pause(120); await setup();
      await tap(name === "today" ? "#todo-group-synthetic-group >>> .pt-material-link" : ".review-material-open");
      const entered = await state(); if (entered.route !== "pages/knowledge-questions/index") throw Error("Native source navigation failed " + name);
      await send("App.callWxMethod", { method: "navigateBack", args: [{ delta: 1 }] }); await pause(500);
      const back = await state(); if (back.route !== scene.route) throw Error("Native source return failed");
      results.push({ name: theme.id + "--" + name + "-navigation", entered: entered.route, returned: back.route });
    }
    fs.writeFileSync(path.join(out, "actions.json"), JSON.stringify({ width, height, source_manifest_sha256: hash(source), results }, null, 2) + "\n");
    console.log("NATIVE_ACTIONS_PASS " + theme.id + " " + results.length);
  }
}
main().then(async () => {
  if (process.argv.includes("--hold")) { console.log("NATIVE_CAPTURE_COMPLETE_HOLDING"); await new Promise(resolve => process.once("SIGINT", resolve)); }
}).catch(error => { console.error(error.message); process.exitCode = 1; }).finally(() => socket.close());
