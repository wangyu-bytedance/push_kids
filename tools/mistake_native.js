// Native geometry/screenshots of synthetic fixtures in the prepared offline copy.
// Usage: node tools/mistake_native.js 430 9756 --project=/tmp/copy --output=dist/notebook-native
const fs = require("node:fs"), path = require("node:path"), crypto = require("node:crypto");
const { current, byBaseline } = require("./frontend_viewports.json");
const viewports = byBaseline[current];
const sceneNames = ["record","manual","photos","regions","numbers","all","markers","processing","receipt","partial","list","filter","none","empty","offline","more","viewer","loading","detail","long","unknown","readonly","edit","conflict","history","again","learn","expired","saving","saved"];
const assisted=process.argv.includes("--assisted");
const {scenes,assistedFixture}=require("./assisted_native_fixtures");
const activeScenes=assisted?scenes:sceneNames;
const arg = (name) => process.argv.find((value) => value.startsWith(`--${name}=`))?.slice(name.length + 3);
if (process.argv.includes("--list-scenes")) { console.log(activeScenes.join("\n")); process.exit(0); }
if (process.argv.includes("--list-viewports")) {
  console.log(Object.entries(viewports).map(([w, h]) => `${w}x${h}`).join("\n")); process.exit(0);
}
const width = Number(process.argv[2] || 390), port = Number(process.argv[3] || 9756);
if (!Object.hasOwn(viewports, width)) throw Error("Expected current viewport width 390 or 430");
if (!Number.isInteger(port) || port < 1 || port > 65535) throw Error("Invalid automation port");
const project = path.resolve(arg("project") || "/private/tmp/push-kids-notebook-native");
const out = path.resolve(arg("output") || "dist/notebook-native", String(width));
const manifestFile = path.join(project, "notebook-manifest.json");
const manifest = JSON.parse(fs.readFileSync(manifestFile, "utf8"));
if (manifest.marker !== "notebook-offline-v1") throw Error("Only a prepared offline notebook project is allowed");
for (const [file, digest] of Object.entries(manifest.prepared_sha256)) {
  // DevTools owns its private IDE preferences after opening a copied project.
  if (file === "project.private.config.json") continue;
  const actual = crypto.createHash("sha256").update(fs.readFileSync(path.join(project, file))).digest("hex");
  if (actual !== digest) throw Error("Prepared source changed; create a fresh copy: " + file);
}
const registry = require(path.join(project, "presentation/theme/registry"));
const allThemes = registry.listThemes(), only = arg("only");
if (only && !allThemes.some((theme) => theme.id === only)) throw Error("Unknown theme: " + only);
const themes = allThemes.filter((theme) => !only || theme.id === only);
const cases = arg("case")?.split(",") || activeScenes;
if (cases.some((name) => !activeScenes.includes(name))) throw Error("Unknown scene in --case");
const child = { id: "synthetic", name: "小满", label: "小满", avatar: "满", active: true,
  grade: "小学二年级", daily_budget_minutes: 15 };
const today = "2026-12-12";
function fixture(name) {
  const record = sceneNames.indexOf(name)<10, list = sceneNames.indexOf(name)<18;
  const question = "一根绳子长 24 米，第一次用去 8 米，第二次用去 5 米。还剩多少米？";
  const row = { id:"1", status:"待整理", text:question, subject:"数学", date:today, attempts:2, photo:"photo", tag:{ name:"连续减法", point:"列式求剩余" } };
  const page = { childId:child.id,children:[child],childIndex:0,loading:false,canWrite:!["viewer","readonly"].includes(name),today };
  let route;
  if (record) {
    route = "pages/records/index";
    const mode = ["regions","numbers","manual","all"].includes(name)?name:"marked";
    const m = { subjects:[{name:"数学",book:"人教版"}],index:0,date:today,mode,question:name==="manual"?question:"",answer:"16 米",
      numbers:"1，3",photos:["record","manual"].includes(name)?[]:["/assets/illustrations/record-books.webp"],page:0,
      regions:[{page:0,style:"left:5%;top:10%;width:85%;height:30%",item:"1"},{page:0,style:"left:10%;top:55%;width:65%;height:30%",item:"2"}] };
    const phase = {markers:"needs_selection",processing:"processing",receipt:"saved",partial:"partial"}[name];
    if (phase) m.receipt={phase,saved_ids:["partial","receipt"].includes(name)?["1"]:[],pending:name==="partial"?["2"]:[]};
    m.busy = name==="processing";
    Object.assign(page,{ m,mistakeMode:true });
  } else if (list) {
    route = "pages/mistakes/index";
    const rows = ["empty","none","offline","loading"].includes(name)?[]:[row,{...row,id:"2",text:"把 2.5 米换算成厘米。",photo:null,status:"待归类",tag:null}];
    Object.assign(page,{ rows, total:name==="more"?22:rows.length, filters:["全部科目","全部知识点","全部状态"].map(label=>({label,key:label,items:[]})),
      filtered:["filter","none"].includes(name),loading:name==="loading",cursor:name==="more"?"next":"",error:["offline","more"].includes(name)?"网络连接失败，已保留当前内容。":"" });
  } else {
    route = "pages/mistakes/detail";
    const q = { id:"1",subject_name:"数学",date:today,status:"待整理",question:name==="long"?question.repeat(30):question,answer:"16 米",
      links:[row.tag],reference_answer:"11 米",sources:[{id:"photo"}],attempt_count:2,evidence:"原图有错误标记" };
    if(name==="unknown")Object.assign(q,{ links:[],answer:null,reference_answer:null,status:"待归类",evidence:"家长指定" });
    Object.assign(page,{ q, panel:["history","again","learn"].includes(name)?name:["edit","conflict","saving"].includes(name)?"edit":"",
      fields:{...q,date:today},latest:name==="conflict"?{...q,answer:"18 米"}:null,entries:[{attempt_id:"1",answer:"16 米",date:today,basis:"marked"}],
      busy:name==="saving",notice:name==="saved"?"已记录本次学习，可到今日查看复习安排。":"", error:name==="expired"?"题图预览已过期，点按原图重试。":"" });
  }
  return {name,page,route};
}
const socket = new WebSocket("ws://127.0.0.1:" + port), pending = new Map(); let sequence = 0;
socket.onmessage = (event) => {
  const message = JSON.parse(event.data), handler = pending.get(message.id);
  if (handler) { pending.delete(message.id); handler(message); }
};
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = String(++sequence), timer = setTimeout(() => { pending.delete(id); reject(Error(method + " timed out")); },
      method === "App.captureScreenshot" ? 5000 : 15000);
    pending.set(id, (message) => { clearTimeout(timer); message.error ? reject(Error(JSON.stringify(message.error))) : resolve(message.result); });
    socket.send(JSON.stringify({ id, method, params }));
  });
}
const call = async (functionDeclaration, args = []) => (await send("App.callFunction", { functionDeclaration, args })).result;
const geometry = `function(){return new Promise(resolve=>{
 const p=getCurrentPages().slice(-1)[0],w=wx.getWindowInfo(),query=wx.createSelectorQuery().in(p);
 const keys=['.page','.pg-title','.notebook','.m-switch','.m-form','.pk-card','.pk-notice','.btn','.pk-picker','.pk-input','.pk-textarea','.question','.filters','.m-frame','.m-paper','.pk-empty','.child-chip','.m-pages','.m-check','.m-switch button'];
 keys.forEach(k=>query.selectAll(k).boundingClientRect());
 query.exec(data=>resolve({route:p.route,theme:p.data.theme.id,viewport:[w.screenWidth,w.screenHeight,w.windowWidth,w.windowHeight],sdk:wx.getAppBaseInfo().SDKVersion,
  guard:getApp().notebookFixture(),nodes:keys.flatMap((selector,i)=>(data[i]||[]).map(({left,right,top,bottom,width,height})=>({selector,left,right,top,bottom,width,height}))) }));
})}`;
async function run() {
  await new Promise((resolve,reject) => {socket.onopen=resolve;socket.onerror=reject;setTimeout(()=>reject(Error("connect timeout")),9000).unref();});
  const marker=await call("function(){return getApp().notebookFixture&&getApp().notebookFixture()}");
  if (!marker || marker.marker!==manifest.marker || marker.useCloud) throw Error("offline fixture required");
  fs.mkdirSync(out,{recursive:true});
  if(assisted) Object.assign(manifest,{spec_revision:"AI-MISTAKE-CHECK-SPEC-01 / NAV-SIMPLIFICATION-SPEC-01",
    design_revision:"DREV-20261212-AI-MISTAKE-CHECK-01 / DREV-20261212-NAVIGATION-01"});
  const outputManifest=path.join(out,"source-manifest.json");
  const resume=process.argv.includes("--resume");
  const encoded=JSON.stringify(manifest,null,2)+"\n";
  if(resume&&fs.readFileSync(outputManifest,"utf8")!==encoded) throw Error("Prepared project changed");
  fs.writeFileSync(outputManifest,encoded);
  let last;
  if (process.argv.includes("--route-smoke")){
    if(!manifest.lifecycle || !assisted)throw Error("prepare --navigation-lifecycle and pass --assisted");
    const viewport=await call("function(){const w=wx.getWindowInfo();return [w.screenWidth,w.screenHeight]}");
    if(viewport[0]!==width||viewport[1]!==viewports[width])throw Error("Wrong simulator size");
    const results=await require("./assisted_native_fixtures").navigationLifecycle(call,send,themes);
    fs.writeFileSync(path.join(out,"navigation.json"),JSON.stringify({viewport,results},null,2)+"\n");
    console.log(results.length,"native theme routes passed");
    return;
  }
  const results=resume?JSON.parse(fs.readFileSync(path.join(out,"matrix.json"),"utf8")).results:[];
  for (const name of cases) {
    const item=assisted?assistedFixture(name,fixture):fixture(name);
    if(last!==item.route) {
      await send("App.callWxMethod",{method:"reLaunch",args:[{url:"/"+item.route}]});
      last=item.route;
    }
    for(const theme of themes) {
      const key=theme.id+"--"+name;
      const prior=results.find(x=>x.key===key);
      if(prior) {
        const hash=crypto.createHash("sha256").update(fs.readFileSync(path.join(out,key+".png"))).digest("hex");
        if(hash!==prior.sha256) throw Error("Corrupt screenshot "+key);
        continue;
      }
      await call(`async function(id,page){
        const app=getApp();app.theme.setTheme(id);app.themeFixture(page);
        const p=getCurrentPages().slice(-1)[0],bar=p.getTabBar&&p.getTabBar();if(bar&&bar.syncSelected)bar.syncSelected();
        await new Promise(r=>wx.nextTick(r));wx.pageScrollTo({scrollTop:0,duration:0});return true;
      }`,[theme.id,item.page]);
      const g=await call(geometry);
      if(g.route!==last || g.theme!==theme.id || g.viewport[0]!==width || g.viewport[1]!==viewports[width] || g.viewport[2]!==width || !g.nodes.length || g.guard.useCloud || g.guard.transport) throw Error(JSON.stringify([key,g.route,g.viewport,g.theme,g.guard,g.nodes.length]));
      if(assisted) {
        g.tabs=await call(`function(){const p=getCurrentPages().slice(-1)[0],bar=p.getTabBar&&p.getTabBar();
          if(!bar||!bar.data.tabs)return null;
          return new Promise(resolve=>wx.createSelectorQuery().in(bar).selectAll('.tab').boundingClientRect(nodes=>
            resolve({nodes,route:bar.data.tabs[bar.data.selected].pagePath,theme:bar.data.theme.id})).exec());
        }`);
        if(last.endsWith("/index")&&(!g.tabs||g.tabs.route!=="/"+last||g.tabs.theme!==theme.id||g.tabs.nodes.length!==5))
          throw Error("Invalid tab state: "+JSON.stringify([key,g.tabs]));
        if(g.tabs) g.nodes.push(...g.tabs.nodes.map(({left,right,top,bottom,width,height})=>({selector:".tab",left,right,top,bottom,width,height})));
      }
      const overflow=g.nodes.filter(n=>n.left< -1 || n.right>width+1);
      const small=g.nodes.filter(n=>[".btn",".pk-picker",".child-chip",".question",".m-check",".m-switch button",".tab"].includes(n.selector)&&n.height>0&&n.height<43.5);
      const bytes=Buffer.from((await send("App.captureScreenshot")).data,"base64");
      const px=bytes.readUInt32BE(16),py=bytes.readUInt32BE(20);
      if(bytes.toString("hex",0,8)!=="89504e470d0a1a0a" || Math.abs(px/py*viewports[width]/width-1)>.02)throw Error("screenshot aspect");
      const sha256=crypto.createHash("sha256").update(bytes).digest("hex");
      fs.writeFileSync(path.join(out,key+".png"),bytes);
      fs.writeFileSync(path.join(out,key+".json"),JSON.stringify({...g,sha256,px,py,overflow,small},null,2)+"\n");
      results.push({key,sha256,overflow:overflow.length,small:small.length,nodes:g.nodes.length});
      if(overflow.length || small.length)console.log("check",key,overflow.length,small.length);
    }
    console.log("captured",width,name,results.length);
    fs.writeFileSync(path.join(out,"matrix.json"),JSON.stringify({results,physical_device:"NOT_RUN",scope:"offline synthetic presentation only"},null,2)+"\n");
  }
  if(results.some(x=>x.overflow||x.small))process.exitCode=1;
}
run().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>socket.close());
