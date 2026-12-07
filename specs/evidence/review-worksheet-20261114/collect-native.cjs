// Requires a local WeChat DevTools automation socket and the isolated worksheet fixture.
const fs = require("node:fs");
const path = require("node:path");
const { createHash } = require("node:crypto");
const assert = require("node:assert/strict");
const { current, byBaseline } = require("../../../tools/frontend_viewports.json");
const { listThemes } = require("../../../apps/miniprogram/presentation/theme/registry");

const width = Number(process.argv[2]), height = byBaseline[current][width];
const port = Number(process.argv[3]), out = process.argv[4];
if (!height || !port || !out) throw Error("Usage: collect-native.cjs <390|430> <automation port> <out>");
const filter = (name) => process.argv.find((arg) => arg.startsWith(`--${name}=`))?.split("=")[1];
const themes = listThemes().filter(({ id }) => !filter("theme") || filter("theme") === id);
const today = "pages/today/index", worksheet = "pages/review-worksheet/index";
const states = ["today-ready", "today-pending", "today-empty", "today-failed", "today-complete", "today-complete-open",
  "loading", "pending", "waiting", "ready", "answer", "no-search", "editing", "edit-error", "read-error", "failed", "terminal", "empty", "unavailable", "readonly"];
const requested = filter("state")?.split(",");
const extraStates = ["withdrawn", "withdrawn-auth", "withdrawn-role", "day-rollover"];
const selectedStates = requested ? [...states, ...extraStates].filter((state) => requested.includes(state)) : states;
const targets = ["#review-worksheet-entry", ".review-worksheet-name", ".review-worksheet-status", ".todo-slot",
  ".worksheet-overview", ".worksheet-count", ".worksheet-search", ".worksheet-state", ".worksheet-state-title",
  ".worksheet-action", ".worksheet-question", ".worksheet-topic", ".worksheet-prompt", ".worksheet-reveal",
  ".worksheet-solution", ".worksheet-answer", ".worksheet-source", ".worksheet-source-title",
  ".worksheet-source .worksheet-text-action", ".worksheet-edit-link", ".worksheet-input",
  ".worksheet-field-error", ".worksheet-edit-actions button"];
const text = [".review-worksheet-name", ".review-worksheet-status", ".worksheet-count", ".worksheet-search", ".worksheet-prompt",
  ".worksheet-topic", ".worksheet-answer", ".worksheet-source-title", ".worksheet-state-title", ".worksheet-field-error"];
const actions = ["#review-worksheet-entry", ".worksheet-action", ".worksheet-reveal", ".worksheet-source .worksheet-text-action", ".worksheet-edit-link",
  ".worksheet-input", ".worksheet-edit-actions button"];
const sha = (bytes) => createHash("sha256").update(bytes).digest("hex");
fs.mkdirSync(out, { recursive: true });
const socket = new WebSocket(`ws://127.0.0.1:${port}`);
let sequence = 0;
const pending = new Map();
socket.onmessage = ({ data }) => {
  const message = JSON.parse(data), waiter = pending.get(message.id);
  if (waiter) { pending.delete(message.id); waiter(message); }
};
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = String(++sequence);
    const timer = setTimeout(() => { pending.delete(id); reject(Error(`${method} timed out`)); }, method === "App.captureScreenshot" ? 2600 : 7800);
    pending.set(id, (response) => { clearTimeout(timer); response.error ? reject(Error(JSON.stringify(response.error))) : resolve(response.result); });
    socket.send(JSON.stringify({ id, method, params }));
  });
}
const call = async (functionDeclaration, ...args) => (await send("App.callFunction", { functionDeclaration, args })).result;
const pageState = `function(){const p=getCurrentPages().slice(-1)[0]; return p ? {route:p.route,
  theme:p.data.theme.id, dashboard:!!p.data.dashboard,loading:p.data.loading,state:p.data.state||'',
  hasEntry:!!p.data.worksheetEntryVisible, label:p.data.worksheetEntryStatus||'', canWrite:p.data.canWrite,
  error:p.data.errorKind||'',editingId:p.data.editingId||'',sheetCount:(p.data.questions||[]).length} : null;}`;
async function waitFor(description, predicate) {
  for (let pass = 0; pass < 65; pass += 1) {
    const state = await call(pageState);
    if (state && predicate(state)) return state;
    await delay(65);
  }
  throw Error(`${description}: ${JSON.stringify(await call(pageState))}`);
}
const fixture = `async function(theme,scene){const app=getApp(); const scope=app.worksheetFixtureScene(scene);
  app.theme.setTheme(theme); await app.refreshBootstrap(false); return scope;}`;
const routeTo = `function(route,scope){const top=getCurrentPages().slice(-1)[0];
  if(route==='pages/today/index') {
    if(top.route===route) { top.onShow(); } else { wx.reLaunch({url:'/'+route}); }
  } else {wx.navigateTo({url:'/'+route+'?childId='+scope.child.id+'&day='+scope.day+'&planId='+scope.plan});}
  return true;}`;
const back = `function(){return new Promise(resolve=>wx.navigateBack({delta:1,
  success:()=>resolve({ok:true}),fail:error=>resolve({ok:false,message:error.errMsg,stack:getCurrentPages().map(p=>p.route)})}));}`;
const native = `function(selectors){return new Promise(resolve=>{
  const p=getCurrentPages().slice(-1)[0], win=wx.getWindowInfo(), query=wx.createSelectorQuery();
  selectors.forEach(s=>query.selectAll(s).boundingClientRect());
  query.selectViewport().scrollOffset();
  query.exec(rows=>resolve({route:p.route, theme:p.data.theme.id, baseLibrary:wx.getAppBaseInfo().SDKVersion,
    window:win, capsule:wx.getMenuButtonBoundingClientRect(), scroll:rows[selectors.length],
    nodes:selectors.flatMap((selector,index)=>(rows[index]||[]).map(({left,right,top,bottom,width,height})=>({selector,left,right,top,bottom,width,height})))}));
});}`;
const scrollTo = `function(selector){return new Promise(resolve=>wx.createSelectorQuery().select(selector).boundingClientRect()
  .selectViewport().scrollOffset().exec(rows=>{if(!rows[0])return resolve(false);
  wx.pageScrollTo({scrollTop:Math.max(0,rows[0].top+rows[1].scrollTop-10),duration:0,complete:()=>resolve(true)}); }));}`;

async function element(selector, index = 0) {
  const { pageId } = await send("App.getCurrentPage");
  const { elements } = await send("Page.getElements", { pageId, selector });
  assert.ok(elements[index], `Native node ${selector} missing`);
  return { pageId, elementId: elements[index].elementId };
}
async function tap(selector, index = 0) {
  await send("Element.tap", await element(selector, index));
  await delay(55);
}
const invokeQuestion = `function(action){const p=getCurrentPages().slice(-1)[0];
  p[action]({currentTarget:{dataset:{id:p.data.questions[0].id}}}); return true;}`;
async function scene(theme, state) {
  const scope = await call(fixture, theme, state === "withdrawn" ? "ready" : state);
  if (state.startsWith("today-")) {
    await call(routeTo, today, scope);
    await waitFor(state, (p) => p.route === today && p.dashboard && !p.loading && p.theme === theme
      && (state === "today-empty" || p.hasEntry));
    if (["today-empty", "today-complete-open"].includes(state)) await tap(".sec-bar");
    await call(scrollTo, ".sec-bar");
    return;
  }
  // A fresh root avoids measuring the outgoing custom navigation from a previous test scene.
  await call(`function(){return new Promise(resolve=>wx.reLaunch({url:'/pages/today/index',complete:()=>resolve(true)}));}`);
  await waitFor("today before detail", (p) => p.route === today && p.dashboard && !p.loading);
  await delay(360);
  if (state === "ready") {
    await waitFor("entry navigation", (p) => p.hasEntry && p.label === "3 道题");
    await call(scrollTo, "#review-worksheet-entry");
    await tap("#review-worksheet-entry");
    await waitFor("open entry and ready details", (p) => p.route === worksheet && p.state === "succeeded" && p.sheetCount === 3);
    const returned = await call(back);
    assert.ok(returned.ok, JSON.stringify(returned));
    await waitFor("return from actual entry", (p) => p.route === today && p.hasEntry);
    await call(scrollTo, "#review-worksheet-entry");
    await tap("#review-worksheet-entry");
  } else await call(routeTo, worksheet, scope);
  await waitFor(state, (p) => {
    if (p.route !== worksheet || p.theme !== theme) return false;
    if (state === "loading") return p.loading;
    if (state === "read-error") return p.error === "read-error";
    if (state === "unavailable") return ["expired", "unavailable"].includes(p.error);
    if (["pending", "waiting"].includes(state)) return ["queued", "running"].includes(p.state);
    if (["failed", "terminal"].includes(state)) return p.state === "failed";
    if (state === "empty") return p.state === "empty";
    return p.state === "succeeded" && p.sheetCount === 3;
  });
  // Logic-ready precedes the native navigation transition on some simulator runs.
  await delay(380);
  if (extraStates.includes(state)) {
    await call(invokeQuestion, "toggleAnswer");
    const before = await call(native, [".worksheet-solution", ".worksheet-source"]);
    assert.equal(before.nodes.length, 2, "real answer and citation opened before scope withdrawal");
    if (state === "withdrawn-role") {
      await call(`async function(){const app=getApp();app.worksheetFixtureScene('role-revoked');
        await app.refreshBootstrap();return true;}`);
    } else if (state === "day-rollover") {
      await call(invokeQuestion, "startEdit");
      await waitFor("draft open before rollover", (p) => !!p.editingId);
      // Shorten the time until the deadline in this native-only fixture. The clock/date
      // conversion is independently tested; the real page callback still does the clearing.
      await call(`function(){const p=getCurrentPages().slice(-1)[0];
        p.clearExpiry(); p.expiresAt=Date.now()+220; p.scheduleExpiry(); return true;}`);
    } else {
      await call(`function(next){getApp().worksheetFixtureScene(next);
        getCurrentPages().slice(-1)[0].onPullDownRefresh();return true;}`, state === "withdrawn-auth" ? "unauthenticated" : "unavailable");
    }
    const kind = ["withdrawn", "day-rollover"].includes(state) ? "expired" : "unavailable";
    await waitFor("withdrawn scope removes question data and draft", (p) => p.error === kind && p.sheetCount === 0 && !p.editingId);
  }
  if (state === "waiting") {
    // Advance only the loop counter. The real poll callback still renders the budget-exhausted state.
    await call(`function(){const p=getCurrentPages().slice(-1)[0];p.pollCount=10; return true;}`);
    await delay(3150);
  }
  if (["answer", "editing", "edit-error", "readonly"].includes(state)) {
    if (process.argv.includes("--native-tap")) await tap(".worksheet-reveal");
    else await call(invokeQuestion, "toggleAnswer");
  }
  if (["editing", "edit-error"].includes(state)) {
    await call(scrollTo, ".worksheet-edit-link");
    if (process.argv.includes("--native-tap")) await tap(".worksheet-edit-link");
    else await call(invokeQuestion, "startEdit");
    if (state === "edit-error") {
      await call(`function(){const p=getCurrentPages().slice(-1)[0];
        p.editField({currentTarget:{dataset:{field:'answer'}},detail:{value:''}}); return true;}`);
      await call(scrollTo, ".worksheet-edit-actions");
      if (process.argv.includes("--native-tap")) await tap(".worksheet-edit-actions button", 1);
      else await call(`function(){getCurrentPages().slice(-1)[0].applyEdit();return true;}`);
    }
    await call(scrollTo, ".worksheet-field");
  }
}

function validate(measurement, state, theme) {
  assert.equal(measurement.window.screenWidth, width, "native screen width");
  assert.equal(measurement.window.screenHeight, height, "native screen height");
  assert.equal(measurement.theme, theme);
  const { nodes } = measurement;
  const count = (selector) => nodes.filter((node) => node.selector === selector).length;
  for (const node of nodes) {
    assert.ok(node.left >= -1 && node.right <= width + 1 && node.width > 0, `horizontal bounds ${JSON.stringify(node)}`);
    if (actions.includes(node.selector)) assert.ok(node.width >= 43.9 && node.height >= 43.9, `44px target ${JSON.stringify(node)}`);
  }
  if (state.startsWith("today-")) {
    assert.equal(measurement.route, today);
    assert.equal(count("#review-worksheet-entry"), ["today-empty", "today-complete"].includes(state) ? 0 : 1);
    const entry = nodes.find((n) => n.selector === "#review-worksheet-entry"), todo = nodes.find((n) => n.selector === ".todo-slot");
    if (entry && todo) assert.ok(entry.bottom <= todo.top + 1, "entry should be above the todo");
    return;
  }
  assert.equal(measurement.route, worksheet);
  const questions = ["ready", "answer", "no-search", "editing", "edit-error", "readonly"].includes(state);
  assert.equal(count(".worksheet-question"), questions ? 3 : 0);
  assert.equal(count(".worksheet-count"), questions ? 1 : 0);
  assert.equal(count(".worksheet-state"), questions ? 0 : 1);
  assert.equal(count(".worksheet-search"), state === "no-search" ? 1 : 0);
  assert.equal(count(".worksheet-solution"), ["answer", "editing", "edit-error", "readonly"].includes(state) ? 1 : 0);
  assert.equal(count(".worksheet-source"), ["answer", "readonly"].includes(state) ? 1 : 0);
  assert.equal(count(".worksheet-edit-link"), state === "answer" ? 1 : 0);
  assert.equal(count(".worksheet-input"), ["editing", "edit-error"].includes(state) ? 3 : 0);
  assert.equal(count(".worksheet-field-error"), state === "edit-error" ? 1 : 0);
  assert.equal(count(".worksheet-action"), ["waiting", "read-error", "failed", "terminal", "empty", "unavailable", ...extraStates].includes(state) ? 1 : 0);
}

async function measureStyles(measurement) {
  const styles = {};
  const names = ["font-size", "color", "background-color"];
  for (const selector of text.filter((s) => measurement.nodes.some((n) => n.selector === s))) {
    const { styles: result } = await send("Element.getStyles", { ...await element(selector), names });
    if (!Array.isArray(result) || result.length !== names.length) throw Error(`No native styles for ${selector}`);
    styles[selector] = Object.fromEntries(names.map((name, i) => [name, result[i]]));
    assert.ok(parseFloat(styles[selector]["font-size"]) >= 14, `14px text: ${selector}=${result[0]}`);
  }
  return styles;
}

async function preference(theme) {
  return call(`function(theme){const app=getApp(), page=getCurrentPages().slice(-1)[0];
    const before=page.data.editingId, draft=page.data.editAnswer, next=theme==='tech'?'original':'tech';
    const result=app.theme.setTheme(next), actual=page.data.theme.id, restored=app.worksheetFixtureRestartTheme();
    const kept=page.data.editingId===before && page.data.editAnswer===draft;
    app.theme.setTheme(theme); return {next,result,actual,restored,kept};}`, theme);
}
async function run() {
  const initial = await call(native, []);
  assert.equal(initial.window.screenWidth, width, `Set DevTools simulator to ${width}×${height}`);
  assert.equal(initial.window.screenHeight, height, `Set DevTools simulator to ${width}×${height}`);
  const summaryPath = path.join(out, "summary.json");
  const results = fs.existsSync(summaryPath) ? JSON.parse(fs.readFileSync(summaryPath, "utf8")) : [];
  let attempted = 0;
  for (const { id } of themes) for (const state of selectedStates) {
    const name = `${id}-${state}`, result = { name, errors: [], screenshot: null };
    const previous = results.findIndex((entry) => entry.name === name);
    if (process.argv.includes("--resume") && results[previous]?.screenshot && !results[previous].errors.length) continue;
    attempted += 1;
    const file = path.join(out, name);
    try {
      await scene(id, state);
      const measurement = await call(native, targets);
      fs.writeFileSync(`${file}.json`, JSON.stringify(measurement, null, 2) + "\n");
      if (!process.argv.includes("--no-screens")) {
        const screenshot = await send("App.captureScreenshot");
        const png = Buffer.from(screenshot.data, "base64");
        assert.equal(png.subarray(1, 4).toString(), "PNG");
        fs.writeFileSync(`${file}.png`, png);
        result.screenshot = `${name}.png`;
        result.screenshotSha256 = sha(png);
      }
      validate(measurement, state, id);
      result.styles = await measureStyles(measurement);
      if (state === "editing") {
        result.preference = await preference(id);
        const { next, result: change, actual, restored, kept } = result.preference;
        assert.ok(change.persisted && change.id === next && actual === next && restored === next && kept, "theme changes and restores without discarding form");
      }
    } catch (error) { result.errors.push(error.message); }
    if (previous >= 0) results[previous] = result;
    else results.push(result);
    console.log(JSON.stringify({ name, errors: result.errors, screenshot: result.screenshot }));
    fs.writeFileSync(summaryPath, JSON.stringify(results, null, 2) + "\n");
    // Keep scene re-entry equivalent to user navigating back; no foreground timers survive it.
    if ((await call(pageState))?.route === worksheet) {
      if (state === "loading") await call(fixture, id, "empty");
      let returned;
      try { returned = await call(back); }
      catch (error) { console.log(JSON.stringify({ teardown: error.message })); }
      try { await waitFor("return after capture", (p) => p.route === today); }
      catch (error) {
        // The simulator may still be navigating when the automation RPC returns.
        if (returned && !returned.ok) console.log(JSON.stringify({ teardown: returned }));
        await call(`function(){wx.reLaunch({url:'/pages/today/index'});return true;}`);
        await waitFor("relaunch between synthetic states", (p) => p.route === today);
      }
    }
  }
  if (!attempted && !results.length || results.some(({ errors }) => errors.length)) process.exitCode = 1;
}
socket.onopen = () => run().then(() => socket.close(), (error) => { console.error(error.message); process.exitCode = 1; socket.close(); });
socket.onerror = () => { console.error("DevTools automation unavailable"); process.exitCode = 1; };
