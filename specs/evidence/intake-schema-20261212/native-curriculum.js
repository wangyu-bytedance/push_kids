// Run only against the offline synthetic copy prepared by prepare_theme_native.py.
const fs = require("node:fs"), path = require("node:path"), crypto = require("node:crypto");
const registry = require("../../../apps/miniprogram/presentation/theme/registry");
const width = Number(process.argv[2] || 390), port = Number(process.argv[3] || 9638);
const project = port === 9639 ? "/private/tmp/push-kids-intake-record-native-20261212" : "/private/tmp/push-kids-curriculum-native-20261212";
const output = path.join(__dirname, port === 9639 ? "native-r3" : "native-r2", String(width));
const socket = new WebSocket("ws://127.0.0.1:" + port), pending = new Map();
let sequence = 0;
socket.onmessage = ({ data }) => {
  const result = JSON.parse(data), done = pending.get(result.id);
  if (done) { pending.delete(result.id); done(result); }
};
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = String(++sequence), timeout = setTimeout(() => {
      pending.delete(id); reject(Error(method + " timed out"));
    }, 15000);
    pending.set(id, (result) => {
      clearTimeout(timeout);
      result.error ? reject(Error(JSON.stringify(result.error))) : resolve(result.result);
    });
    socket.send(JSON.stringify({ id, method, params }));
  });
}
const call = async (functionDeclaration, args = []) => (await send("App.callFunction", { functionDeclaration, args })).result;
const pause = (milliseconds) => new Promise((resolve) => setTimeout(resolve, milliseconds));
const fields = [
  ["publisher", "出版社 / 版本", "其他教材"], ["edition", "出版修订 / 课程体系", "2024年修订"],
  ["grade", "年级", "一年级"], ["volume", "册次", "上册"], ["term", "生效范围", "本学期"]
].map(([key, label, value]) => ({ key, label, value, maxlength: 80, placeholder: "选填" }));
const base = {
  loading: false, error: "", children: [{ id: "synthetic", name: "合成孩子", active: true }],
  childIndex: 0, childId: "synthetic", canWrite: true, isManager: true, baseLearning: [],
  subjects: [{ id: "synthetic-math", name: "数学", kind: "learning", active: true }],
  addedLearning: [], addedActivities: [], archivedChildren: [], travelArrangements: [], dailyTasks: [],
  curriculumOpen: true, curriculumLoaded: true, curriculumLoading: false,
  curriculumSubject: { id: "synthetic-math", name: "数学" }, curriculumFields: fields
};
const cases = {
  entry: { curriculumOpen: false, baseLearning: [{ name: "数学", selected: true, subject: { id: "synthetic-math" } }],
    addedLearning: [{ id: "synthetic-other", name: "自然观察与科学探索课程", custom: true, canRemove: true }] },
  configured: {}, empty: { curriculumFields: fields.map((field) => ({ ...field, value: "" })) },
  readonly: { canWrite: false }, loading: { curriculumLoading: true, curriculumLoaded: false },
  conflict: { curriculumConflict: true, curriculumError: "教材配置已更新，刚才填写的内容仍保留。" },
  error: { curriculumLoaded: false, curriculumError: "教材配置暂时读不到，请重试。" },
  saving: { curriculumSaving: true },
  long: { curriculumSubject: { id: "synthetic-long", name: "自然观察与科学探索课程" },
    curriculumFields: fields.map((field) => ({ ...field, value: "很长的合成教材名称，用来核对输入与界面边界".repeat(3) })) }
};
const geometry = `function(){return new Promise(resolve=>{
 const p=getCurrentPages().slice(-1)[0],info=wx.getWindowInfo();
 const selectors=['.curriculum-entry','.curriculum-sheet','.curriculum-body','.curriculum-input','.curriculum-action','.curriculum-close','.curriculum-label','.curriculum-error'];
 const q=wx.createSelectorQuery().in(p);
 selectors.forEach(s=>q.selectAll(s).boundingClientRect());
 q.exec(groups=>resolve({theme:p.data.theme.id,viewport:{width:info.windowWidth,height:info.windowHeight,screenWidth:info.screenWidth,screenHeight:info.screenHeight},
  nodes:selectors.flatMap((selector,i)=>(groups[i]||[]).map(n=>({selector,...n})))}));
})}`;

async function tap(selector) {
  const { pageId } = await send("App.getCurrentPage");
  const { elements } = await send("Page.getElements", { pageId, selector });
  if (!elements.length) throw Error("Missing native tap target: " + selector);
  await send("Element.tap", { pageId, elementId: elements[0].elementId });
  await pause(250);
}

async function run() {
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  await send("App.callWxMethod", { method: "switchTab", args: [{ url: "/pages/settings/index" }] });
  await pause(700);
  fs.mkdirSync(output, { recursive: true });
  fs.copyFileSync(path.join(project, "theme-source-sha256.json"), path.join(output, "source-sha256.json"));
  const results = [];
  for (const theme of registry.listThemes()) {
    for (const [state, extra] of Object.entries(cases)) {
      await call("function(id,data){getApp().theme.setTheme(id);getApp().themeFixture(data);return true;}",
        [theme.id, { ...base, ...extra }]);
      await pause(160);
      const measured = await call(geometry);
      const errors = [];
      if (measured.viewport.screenWidth !== width || measured.viewport.screenHeight !== ({ 390: 844, 430: 932 })[width])
        throw Error("Unexpected native viewport: " + JSON.stringify(measured.viewport));
      if (state !== "entry" && !measured.nodes.some((node) => node.selector === ".curriculum-sheet")) errors.push("missing_sheet");
      for (const node of measured.nodes) {
        if (node.left < -1 || node.right > measured.viewport.width + 1) errors.push("horizontal:" + node.selector);
        if ([".curriculum-entry", ".curriculum-input", ".curriculum-action", ".curriculum-close"].includes(node.selector)
          && node.height < 43.5) errors.push("small_target:" + node.selector);
        if (node.selector === ".curriculum-close" && node.width > 48) errors.push("close_width");
        if (node.selector === ".curriculum-action" && node.width < measured.viewport.width - 42)
          errors.push("action_width");
      }
      let screenshot = null, screenshotError = null;
      try {
        const capture = await send("App.captureScreenshot");
        const bytes = Buffer.from(capture.data, "base64"), name = theme.id + "-" + state + ".png";
        fs.writeFileSync(path.join(output, name), bytes);
        screenshot = { file: name, sha256: crypto.createHash("sha256").update(bytes).digest("hex") };
      } catch (error) { screenshotError = error.message; }
      results.push({ theme: theme.id, state, ...measured, errors, screenshot, screenshotError });
      if (state === "entry") {
        const before = await call("function(){return getApp().themeFixtureRequestCount();}");
        await tap(".curriculum-entry");
        const opened = await call("function(){const p=getCurrentPages().slice(-1)[0];return {open:p.data.curriculumOpen,subject:p.data.curriculumSubject.id,error:p.data.curriculumError,requests:getApp().themeFixtureRequestCount()};}");
        await tap(".curriculum-close");
        const closed = await call("function(){const p=getCurrentPages().slice(-1)[0];return {open:p.data.curriculumOpen,requests:getApp().themeFixtureRequestCount()};}");
        results.at(-1).nativeAction = { before, opened, closed };
        if (!opened.open || opened.subject !== "synthetic-math" || !opened.error
          || closed.open || opened.requests !== before + 1 || closed.requests !== opened.requests)
          errors.push("entry_read_cancel_flow");
      }
      fs.writeFileSync(path.join(output, "matrix.json"), JSON.stringify({
        scope: "offline synthetic native presentation; production WXML/WXSS; lifecycle suppressed; no business writes",
        results
      }, null, 2) + "\n");
      console.log(theme.id + " " + state + " " + (errors.length || screenshotError ? "FAIL" : "PASS"));
    }
  }
  if (results.some((row) => row.errors.length || row.screenshotError)) process.exitCode = 1;
}
run().catch((error) => { console.error(error.message); process.exitCode = 1; }).finally(() => socket.close());
