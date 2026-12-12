// Offline synthetic presentation; exact production WXML/WXSS, no business writes.
const fs = require("node:fs"), path = require("node:path"), crypto = require("node:crypto");
const registry = require("../../../apps/miniprogram/presentation/theme/registry");
const width = Number(process.argv[2] || 430), port = Number(process.argv[3] || 9639);
const out = path.join(__dirname, "record-native", String(width));
fs.mkdirSync(out, { recursive: true });
fs.copyFileSync("/private/tmp/push-kids-intake-record-native-20261212/theme-source-sha256.json", path.join(out, "source-sha256.json"));
const socket = new WebSocket(`ws://127.0.0.1:${port}`), pending = new Map();
let sequence = 0;
socket.onmessage = ({ data }) => { const m = JSON.parse(data), done = pending.get(m.id); if (done) { pending.delete(m.id); done(m); } };
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = `record-${port}-${++sequence}`, timer = setTimeout(() => { pending.delete(id); reject(Error(`${method} timeout`)); }, 12000);
    pending.set(id, m => { clearTimeout(timer); if (m.error) reject(Error(JSON.stringify(m.error))); else resolve(m.result); });
    socket.send(JSON.stringify({ id, method, params }));
  });
}
const call = async (functionDeclaration, args = []) => (await send("App.callFunction", { functionDeclaration, args })).result;
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
const child = { id: "synthetic", name: "小满", avatar: "满", active: true };
const slot = { slot_id: "synthetic-slot", name: "分一分", evidence: "把7个圆片分成两组，再填写分合式", selected: "", candidates: [{ id: "a", name: "数的分与合", description: "整体与部分之间的数量关系" }, { id: "b", name: "位值分解", description: "按数位分解" }] };
const view = { label: "部分已保存", saved: 1, unresolved: 1, remaining: 0, cancelled: 0, actions: ["resolve", "cancel"], busy: false, resolutions: [slot], receipts: [{ commit_id: "synthetic-commit", new_count: 1, reused_count: 0, items: [{ name: "数的分与合", points: ["把一个总数分成两部分", "用分合式表示数量关系"] }] }] };
const detail = { loading: false, newIntake: true, canWrite: true, submission: { id: "synthetic", child_id: "synthetic", state: "pending_confirmation", time_label: "12月12日 12:00" }, intakeView: view,
  intakeSubjects: [{ id: "math", name: "数学", kind: "learning" }], intakeSubjectIndex: 0, intakeSubjectName: "数学", intakeText: "学习了6的分与合", intakeDate: "2026-12-12" };
const records = { loading: false, error: "", children: [child], childId: child.id, childIndex: 0, canWrite: true, date: "2026-12-12", dateLabel: "12月12日", time: "12:00", today: "2026-12-12", autoEnabled: true, manualEnabled: true };
const cases = [
  ["partial", detail],
  ["multiple", { ...detail, intakeView: { ...view, saved: 0, receipts: [], label: "需要补充归属" } }],
  ["no-match", { ...detail, intakeView: { ...view, receipts: [], resolutions: [{ ...slot, candidates: [] }] } }],
  ["manual", { ...detail, submission: null, intakeManual: true }],
  ["supplement", { ...detail, intakeSupplement: { slot_id: slot.slot_id, kindIndex: 3, name: "天平关系", object: "天平关系", boundary: "等量关系", evidence: "根据材料确认天平两边等量", independent_from: "区别于数的分合", confirmed: false } }],
  ["save-failed", { ...detail, intakeError: "尚未保存，可直接重试保存", intakeView: { ...view, saved: 0, receipts: [], resolutions: [], actions: ["save-retry"], label: "尚未保存" } }],
  ["readonly", { ...detail, canWrite: false }],
  ["long", { ...detail, intakeView: { ...view, resolutions: [{ ...slot, name: "整体与部分之间的数量关系在具体生活情境中的应用和有序拆分", candidates: [{ id: "a", name: "根据生活情境里的整体和部分数量关系，已知其中两个数量求另一个数量并说出理由", description: "必须保留完整适用边界与材料来源" }] }] } }],
  ["record-entry", records],
  ["record-photos", { ...records, photos: ["/assets/illustrations/record-books.png", "/assets/illustrations/record-books.png"], text: "学习了6的分与合", hasText: true }],
  ["record-error", { ...records, text: "学习了6的分与合", hasText: true, error: "网络断开，输入已保留" }],
  ["record-readonly", { ...records, canWrite: false }]
];
const geometry = `function(){return new Promise(resolve=>{
  const p=getCurrentPages().slice(-1)[0],q=wx.createSelectorQuery().in(p),sels=['.page','.intake-content','.intake-card','.intake-heading','.intake-source','.intake-button','.intake-option','.pk-picker','.pk-input','.pk-textarea','.intake-consent label','.add-photo-tile','.record-cta .btn','.voice-touch'];
  sels.forEach(s=>q.selectAll(s).boundingClientRect());q.exec(rows=>resolve({viewport:wx.getWindowInfo(),theme:p.data.theme.id,route:p.route,baseLibrary:wx.getAppBaseInfo().SDKVersion,nodes:sels.flatMap((selector,i)=>(rows[i]||[]).map(n=>({selector,...n})))}));
})}`;
async function main() {
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  const results = [];
  for (const theme of registry.listThemes()) {
    let route = "";
    for (const [name, fixture] of cases) {
      const target = name.startsWith("record-") ? "pages/records/index" : "pages/record-detail/index";
      if (route !== target) {
        const launched = await call("function(route){return new Promise(resolve=>wx.reLaunch({url:'/'+route,success:()=>setTimeout(()=>resolve(getCurrentPages().slice(-1)[0].route),250),fail:e=>resolve(e)}))}", [target]);
        if (launched !== target) throw Error(`route launch failed: ${JSON.stringify(launched)}`);
        route = target;
      }
      await call("function(theme,fixture){getApp().theme.setTheme(theme);getApp().themeFixture(fixture);wx.pageScrollTo({scrollTop:0,duration:0});return true}", [theme.id, fixture]);
      await pause(100);
      const capture = await call(geometry), errors = [];
      if (capture.viewport.screenWidth !== width) throw Error(`wrong viewport ${capture.viewport.screenWidth}`);
      if (capture.route !== target) throw Error(`wrong route ${capture.route}`);
      for (const node of capture.nodes) {
        if (node.width && (node.left < -1 || node.right > width + 1)) errors.push(`${node.selector} outside viewport`);
        if ([".intake-button", ".intake-option", ".pk-picker", ".intake-consent label", ".add-photo-tile"].includes(node.selector) && (node.width < 43.9 || node.height < 43.9)) errors.push(`${node.selector} below44: ${node.width}x${node.height}`);
      }
      const content = capture.nodes.find(node => node.selector === ".intake-content");
      if (name === "manual" && content) {
        const button = capture.nodes.find(node => node.selector === ".intake-button");
        if (!button || Math.abs(button.width - content.width) > 1) errors.push("manual CTA does not fill content width");
      }
      if (!capture.nodes.length) errors.push("no native nodes");
      const prefix = theme.id + "-" + name;
      const png = Buffer.from((await send("App.captureScreenshot")).data, "base64");
      fs.writeFileSync(path.join(out, prefix + ".png"), png);
      const result = { name, theme: theme.id, ...capture, errors, screenshot: prefix + ".png", sha256: crypto.createHash("sha256").update(png).digest("hex"), provenance: "isolated synthetic native copy; production WXML/WXSS exact; no business/network writes" };
      fs.writeFileSync(path.join(out, prefix + ".json"), JSON.stringify(result, null, 2));
      results.push({ name, theme: theme.id, errors });
      console.log(prefix, errors.length ? JSON.stringify(errors) : "PASS");
    }
  }
  fs.writeFileSync(path.join(out, "summary.json"), JSON.stringify({ width, cases: results.length, results }, null, 2));
  if (results.some(result => result.errors.length)) process.exitCode = 1;
}
main().catch(error => { console.error(error.message); process.exitCode = 1; }).finally(() => socket.close());
