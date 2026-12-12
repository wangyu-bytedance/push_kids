// Synthetic native presentation only. Run against the isolated prepare_theme_native copy.
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const registry = require("../../../apps/miniprogram/presentation/theme/registry");
const width = Number(process.argv[2] || 430);
const port = Number(process.argv[3] || 9637);
const caseFilter = process.argv[5] ? new Set(process.argv[5].split(",")) : null;
const out = path.join(__dirname, process.argv[4] || "focused-native-r2", String(width));
fs.mkdirSync(out, { recursive: true });
const project = port === 9639 ? "/private/tmp/push-kids-intake-record-native-20261212" : "/private/tmp/push-kids-focused-review-native-20261212";
fs.copyFileSync(path.join(project, "theme-source-sha256.json"), path.join(out, "source-sha256.json"));
const socket = new WebSocket(`ws://127.0.0.1:${port}`);
const awaiting = new Map();
let sequence = 0;
socket.onmessage = ({ data }) => { const message = JSON.parse(data); const resolve = awaiting.get(message.id); if (resolve) { awaiting.delete(message.id); resolve(message); } };
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = String(++sequence);
    const timer = setTimeout(() => { awaiting.delete(id); reject(new Error(`${method} timeout`)); }, 12000);
    awaiting.set(id, (response) => { clearTimeout(timer); if (response.error) reject(new Error(JSON.stringify(response.error))); else resolve(response.result); });
    socket.send(JSON.stringify({ id, method, params }));
  });
}
const call = async (functionDeclaration, args = []) => (await send("App.callFunction", { functionDeclaration, args })).result;
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const observed = Array.from({ length: 5 }, (_, index) => ({ id: `point-${index}`, name: ["把一个总数分成两部分", "已知总数和一部分，求另一部分", "看图填写分合式", "用分合式表示数量关系", "有顺序地列出不同的分法"][index], rule: index ? "" : "已学范围 · 10以内" }));
const baseItem = { review_id: "review", knowledge_id: "knowledge", knowledge_name: "数的分与合", observed_points_preview: observed.slice(0, 3), observed_point_count: 5, point_cursor: "next", source_submission_id: "synthetic-source" };
const child = { id: "synthetic", name: "小满", label: "小满", avatar: "满", active: true };
const base = { loading: false, error: "", children: [child], childId: child.id, multiChild: false, canWrite: true,
  dayLabel: "12 月 12 日 · 星期六", dashboard: { day: "2026-12-12", show_guide: false, review_materials_enabled: true, todo_count: 1, daily_tasks: { items: [], total_count: 0 }, daily_summary: { record_count: 0 } },
  hero: { total: 1, required: 1, minutes: 5, ticks: [] }, stablePlan: true, sections: { review: true, daily: false, learning: false }, sectionMeta: { review: "今天安排 1 项 · 约 5 分钟", daily: "还未设置", learning: "已确认 0 条" }, worksheetEntryVisible: true, worksheetEntryStatus: "3 道题", scheduleContext: null };
const scenarios = [
  ["ready", {}], ["long", { item: { knowledge_name: "整体与部分之间的关系及数的分与合在具体情境中的应用", observed_points_preview: [{ ...observed[0], name: "根据实际生活情境里的整体和部分数量关系，已知其中两个数量求另一个数量并说出理由" }, ...observed.slice(1, 3)] } }],
  ["expanded", { pointStates: { knowledge: { expanded: true, rows: observed, total: 5, cursor: "", offset: 0 } } }],
  ["missing", { item: { observed_point_count: null, observed_points_preview: [] } }],
  ["material-failed", { item: { material_status: "failed" } }],
  ["readonly", { canWrite: false }], ["feedback-menu", { panel: true }],
  ["feedback-failed", { feedbackError: "反馈没有保存成功，请重试" }],
  ["feedback-conflict", { feedbackError: "这项复习已更新，请刷新后继续" }],
  ["points-failed", { pointStates: { knowledge: { expanded: true, rows: observed.slice(0, 3), total: 5, error: "考点读取失败，请重试", cursor: "next" } } }],
  ["loading", { loading: true, dashboard: null, todoCards: [] }],
  ["empty", { dashboard: { ...base.dashboard, todo_count: 0 }, todoCards: [], hero: { total: 0, required: 0, minutes: 0, ticks: [] }, sectionMeta: { ...base.sectionMeta, review: "今天 0 项" } }],
  ["completed", { dashboard: { ...base.dashboard, todo_count: 0 }, todoCards: [], planCompleted: true, hero: { total: 0, required: 0, minutes: 0, ticks: [] }, sectionMeta: { ...base.sectionMeta, review: "今天 1 项已完成" } }]
];
const geometry = `function(){return new Promise(resolve=>{
  const p=getCurrentPages().slice(-1)[0], info=wx.getWindowInfo(),card=p.selectComponent('#todo-group-group');
  const groups=[[p,'page',['.page','.review-worksheet-entry','.feedback-refresh']]];
  if(card)groups.push([card,'todo-card',['.todo','.pt-n','.point-heading','.point-name','.point-rule','.point-toggle','.act-done','.act-more','.pt-material-link','.fb','.fb-cancel','.point-feedback','.point-count','.point-status']]);
  Promise.all(groups.map(([host,label,selectors])=>new Promise(done=>{const q=wx.createSelectorQuery().in(host);selectors.forEach(s=>q.selectAll(s).boundingClientRect());q.exec(r=>done(selectors.flatMap((selector,i)=>(r[i]||[]).map(n=>({host:label,selector,...n})))))}))).then(rows=>resolve({viewport:info,theme:p.data.theme.id,baseLibrary:wx.getAppBaseInfo().SDKVersion,nodes:rows.flat()}));
})}`;
const results = [];
async function main() {
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  for (const theme of registry.listThemes()) {
    for (const [name, overrides] of scenarios) {
      if (caseFilter && !caseFilter.has(name)) continue;
      const { item, panel, ...data } = overrides;
      const group = { id: "group", subject_name: "数学", subject_kind: "learning", review_method: "复习一遍", estimated_minutes: 5, items: [{ ...baseItem, ...item }] };
      const fixture = { ...base, todoCards: [group], ...data };
      await call("function(id,data){getApp().theme.setTheme(id);getApp().themeFixture(data);wx.pageScrollTo({scrollTop:0,duration:0});return true}", [theme.id, fixture]);
      await pause(160);
      if (fixture.todoCards.length && fixture.dashboard) { await call("function(){wx.pageScrollTo({selector:'#todo-group-group',offsetTop:-12,duration:0});return true}"); await pause(100); }
      if (panel) { await call("function(){getCurrentPages().slice(-1)[0].selectComponent('#todo-group-group').openMore({currentTarget:{dataset:{reviewId:'review'}}});return true}"); await pause(100); }
      const capture = await call(geometry);
      if (capture.viewport.screenWidth !== width) throw new Error(`Unexpected viewport ${capture.viewport.screenWidth}`);
      const errors = [];
      const count = (selector) => capture.nodes.filter((node) => node.selector === selector).length;
      const noCard = ["loading", "empty", "completed"].includes(name);
      if (count(".todo") !== (noCard ? 0 : 1)) errors.push("unexpected knowledge-card count");
      const expectedPoints = noCard || name === "missing" ? 0 : name === "expanded" ? 5 : 3;
      if (count(".point-name") !== expectedPoints) errors.push("unexpected observed-point preview count");
      if (count(".act-done") !== (noCard || name === "readonly" ? 0 : 1)) errors.push("unexpected writable feedback action");
      if (name === "feedback-menu" && count(".fb") !== 4) errors.push("feedback menu missing actions");
      const actions = [".point-toggle", ".act-done", ".act-more", ".pt-material-link", ".fb", ".fb-cancel", ".review-worksheet-entry", ".feedback-refresh"];
      for (const node of capture.nodes) {
        if (node.left < -1 || node.right > width + 1) errors.push(`${node.selector}: outside viewport`);
        if (actions.includes(node.selector) && (node.width < 43.9 || node.height < 43.9)) errors.push(`${node.selector}: target below44 ${node.width}x${node.height}`);
      }
      const pair = capture.nodes.filter((node) => [".act-done", ".act-more"].includes(node.selector));
      if (pair.length === 2) {
        if (Math.abs(pair[0].width - pair[1].width) > 1) errors.push("feedback unequal widths");
        if (pair[1].left - pair[0].right < 7.5) errors.push("feedback gap below8");
      }
      const prefix = `${theme.id}-${name}`;
      let screenshot = null, screenshotError = null;
      try {
        const png = await send("App.captureScreenshot");
        const bytes = Buffer.from(png.data, "base64");
        fs.writeFileSync(path.join(out, prefix + ".png"), bytes);
        screenshot = { file: prefix + ".png", sha256: crypto.createHash("sha256").update(bytes).digest("hex") };
      } catch (error) { screenshotError = error.message; }
      const result = { name, theme: theme.id, ...capture, errors, screenshot, screenshotError, provenance: "isolated synthetic native copy; exact production WXML/WXSS; page loading suppressed; no business/network data" };
      fs.writeFileSync(path.join(out, prefix + ".json"), JSON.stringify(result, null, 2) + "\n");
      results.push({ name, theme: theme.id, errors, screenshotError });
      console.log(prefix, errors.length ? JSON.stringify(errors) : "PASS");
    }
  }
  fs.writeFileSync(path.join(out, "summary.json"), JSON.stringify({ width, cases: results.length, results }, null, 2) + "\n");
  if (results.some((result) => result.errors.length || result.screenshotError)) process.exitCode = 1;
}
main().catch((error) => { console.error(error.message); process.exitCode = 1; }).finally(() => socket.close());
