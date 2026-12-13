// Native geometry/screenshots of synthetic fixtures in the prepared offline copy.
// Usage: node tools/schedule_native.js 430 9756 --project=/tmp/copy --output=dist/schedule-native
const fs = require("node:fs"), path = require("node:path"), crypto = require("node:crypto");
const { current, byBaseline } = require("./frontend_viewports.json");
const viewports = byBaseline[current];
const sceneNames = ["today", "future", "past", "empty", "clash", "warning", "load", "error", "review", "viewer",
  "long", "create", "edit", "work", "remove", "saving", "failed", "keyboard", "midnight",
  "folded", "unknown", "guide-removed", "daily-open", "daily-complete", "daily-folded"];
const arg = (name) => process.argv.find((value) => value.startsWith(`--${name}=`))?.slice(name.length + 3);
if (process.argv.includes("--list-scenes")) { console.log(sceneNames.join("\n")); process.exit(0); }
if (process.argv.includes("--list-viewports")) {
  console.log(Object.entries(viewports).map(([w, h]) => `${w}x${h}`).join("\n")); process.exit(0);
}
const width = Number(process.argv[2] || 390), port = Number(process.argv[3] || 9756);
if (!Object.hasOwn(viewports, width)) throw Error("Expected current viewport width 390 or 430");
if (!Number.isInteger(port) || port < 1 || port > 65535) throw Error("Invalid automation port");
const project = path.resolve(arg("project") || "/private/tmp/push-kids-schedule-native");
const out = path.resolve(arg("output") || "dist/schedule-native", String(width));
const manifestFile = path.join(project, "schedule-native-manifest.json");
const manifest = JSON.parse(fs.readFileSync(manifestFile, "utf8"));
if (manifest.marker !== "schedule-native-offline-v1") throw Error("Only a prepared offline schedule project is allowed");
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
const cases = arg("case")?.split(",") || sceneNames;
if (cases.some((name) => !sceneNames.includes(name))) throw Error("Unknown scene in --case");
const child = { id: "synthetic", name: "小满", label: "小满", avatar: "满", active: true,
  grade: "小学二年级", daily_budget_minutes: 15 };
const today = "2026-12-12";
function week(day, home, empty) {
  const date = new Date(day + "T12:00:00Z"), offset = (date.getUTCDay() + 6) % 7;
  date.setUTCDate(date.getUTCDate() - offset);
  return Array.from({ length: 7 }, (_, index) => {
    const item = new Date(date); item.setUTCDate(item.getUTCDate() + index);
    const key = item.toISOString().slice(0, 10);
    return { key, day: item.getUTCDate(), weekday: "一二三四五六日"[index], today: key === home,
      marked: !empty && key >= "2026-12-10" && key <= "2026-12-13", dim: false };
  });
}
function fixture(name) {
  const day = name === "future" ? "2026-12-13" : name === "past" ? "2026-12-11" : today;
  const home = name === "midnight" ? "2026-12-13" : today, canWrite = name !== "viewer";
  const label = `${Number(day.slice(5, 7))} 月 ${Number(day.slice(8))} 日 · 星期${"日一二三四五六"[new Date(day + "T12:00:00Z").getUTCDay()]}`;
  const entry = (id, source, kind, title, start, end, extra = {}) => ({ id, occurrence_id: id + ":" + day,
    source, kind, name: title, day, event_date: day, start_time: start, end_time: end, kind_label:
      { class: "课外活动", activity: "自主活动", other: "其他安排", travel: "出行" }[kind],
    time_text: start + "–" + end, past: day < home, has_conflict: false, conflict_lines: [],
    can_practice: false, action_text: day < home ? "补记这次练习" : "记录这次练习", ...extra });
  const rows = [entry("travel", "travel_arrangement", "travel", "上学接送", "07:30", "08:00"),
    entry("piano", "activity_schedule", "class", name === "long" ? "少年宫春季钢琴与室内乐合奏提高班（周六下午）" : "钢琴课",
      "17:00", "18:00", { subject_id: "synthetic-piano", can_practice: canWrite && day <= home }),
    entry("reading", "calendar", "other", "绘本共读", "18:00", "18:40", { repeat_weekly: true,
      time_text: "18:00–18:40 · 每周重复" })];
  if (day !== today) rows.splice(0, 1);
  if (name === "clash") {
    Object.assign(rows[0], { start_time: "16:45", end_time: "17:15", time_text: "16:45–17:15" });
    for (const [index, other] of [[0, 1], [1, 0]]) Object.assign(rows[index], { has_conflict: true,
      conflict_lines: [`与「${rows[other].name}」重叠 15 分钟`],
      conflicts: [{ name: rows[other].name, start_time: rows[other].start_time, end_time: rows[other].end_time, overlap_minutes: 15 }] });
  }
  const items = ["empty", "load", "error", "unknown"].includes(name) ? [] : rows;
  const editor = ["create", "edit", "work", "remove", "saving", "failed", "keyboard", "midnight"].includes(name);
  const editing = ["edit", "remove"].includes(name);
  const context = { childId: child.id, canWrite, active: true, revision: 1, today: home, completed: [], suggestions: [] };
  const panel = { context, childId: child.id, canWrite, selectedDay: day, todayKey: home,
    monthLabel: "2026 年 12 月", weekKicker: "12 月 7 日 – 12 月 13 日", dayTitle: label,
    week: week(day, home, name === "empty"), weekEmpty: false, items, itemCount: items.length,
    expanded: !["folded", "unknown", "daily-open", "daily-complete", "daily-folded"].includes(name),
    countKnown: !["load", "error", "unknown"].includes(name),
    summary: ["load", "unknown"].includes(name) ? "今天 加载中" : name === "error" ? "今天 加载失败" : `今天 ${items.length} 项`,
    conflictCount: name === "clash" ? 2 : 0, loading: name === "load",
    error: name === "error" ? "日程加载失败，请重试" : "",
    workdayWarning: name === "warning" ? "工作日安排待更新" : "", suggestions: [],
    showEditor: editor, editingId: editing ? "reading" : "", eventName: name === "create" ? "" : editing ? "绘本共读" : "放学后图书馆阅读",
    eventKind: editing ? "other" : "class", eventDate: day, startTime: "18:00", endTime: "18:40",
    repeatWeekly: name !== "work", workdayOnly: name === "work", saving: name === "saving",
    eventKey: "synthetic-key", endError: "", eventError: name === "failed" ? "保存失败，已保留你的输入。请重试。" : "",
    editorNotice: name === "midnight" ? "已跨日，请核对日期和时间。" : "" };
  const page = { loading: false, error: name === "review" ? "复习加载失败，请重试" : "", children: [child], child, childId: child.id,
    childIndex: 0, multiChild: false, canWrite, isManager: canWrite, dayLabel: "12 月 12 日 星期六",
    scheduleContext: context, scheduleOverlay: editor, showLearningSheet: false,
    gradeConfirmationVisible: false, gradeConfirmation: null, stablePlan: true,
    dashboard: { day: today, show_guide: false, todo_count: 2, required_todo_count: 2, pending_confirmation_count: 0,
      daily_tasks: { day: today, total_count: 1, remaining_count: 1, items: [] }, daily_summary: { record_count: 1, subjects: [] },
      schedule_items: [], optional_activity_suggestions: [] },
    hero: { total: 2, required: 2, minutes: 15, ticks: [], note: "按自己的节奏，一点点来" },
    sections: { review: false, daily: name === "daily-open" },
    sectionMeta: { review: "今天 2 项", daily: name === "daily-complete" ? "1 / 1 已完成" : "0 / 1 已完成" },
    selectedDay: day, weekKicker: panel.weekKicker };
  if (name === "guide-removed") page.dashboard.show_guide = true;
  if (name.startsWith("daily-")) page.dashboard.daily_tasks = { day: today, total_count: 1,
    remaining_count: name === "daily-complete" ? 0 : 1,
    items: [{ id: "reading", name: "读一会儿喜欢的书", target_minutes: 20, completed: name === "daily-complete" }] };
  // The legacy calendar route is a compatibility redirect, not a panel host.
  return { name, route: "pages/today/index", page, panel,
    unverified: name === "remove" ? ["NOT_RUN: native delete confirmation and cancel; capture shows the repeated-series editor"] :
      name === "keyboard" ? ["NOT_RUN: actual native keyboard, focus and keyboard avoidance; capture shows the input editor"] :
        name === "midnight" ? ["NOT_RUN: actual clock transition; cross-day notice and preserved draft are injected"] : [] };
}
const items = cases.map(fixture);
if (process.argv.includes("--check-fixtures")) {
  for (const item of items) {
    if (item.panel.week.length !== 7 || item.panel.items.length !== item.panel.itemCount) throw Error("Invalid fixture: " + item.name);
    if (item.name === "future" && item.panel.items.some((row) => row.can_practice)) throw Error("Future practice fixture is invalid");
    if (item.name === "clash" && item.panel.items.filter((row) => row.has_conflict).length !== 2) throw Error("Invalid conflict pair");
  }
  console.log(JSON.stringify({ status: "PASS", scenes: items.map((item) => item.name), themes: themes.map((theme) => theme.id),
    viewports, source_files: Object.keys(manifest.production_source_sha256).length, native: "NOT_RUN" }));
  process.exit(0);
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
  const p=getCurrentPages().slice(-1)[0],c=p.selectComponent('#schedule'),w=wx.getWindowInfo();
  if(!c)throw Error('Actual schedule component #schedule is missing');
  const selectors=['.page','.theme-header','.theme-heading-row','.child-chip','.pk-hero','.guide','.rowlist','.sec','.sec-bar','.daily-task-section','.daily-task-row','.daily-task-action',
    '.schedule-panel','.schedule-heading','.schedule-toggle','.schedule-fold-toggle','.schedule-summary','.wk-nav','.wk-picker','.week','.wd','.day-bar','.day-title','.back-today',
    '.add-schedule','.tl','.tl-item','.tl-time','.tl-card','.tl-name','.tl-sub','.conflict-line','.calendar-conflict-summary',
    '.workday-status','.schedule-retry','.practice-link','.pk-empty','.sk','.pk-notice','.schedule-mask','.editor-sheet',
    '.sheet-head','.sheet-body','.sheet-foot','.pk-field','.pk-input','.pk-picker','.seg','.seg > view','.btn','.icon-btn',
    '.event-name-input','.err-text','.editor-notice','.del-link','.tabbar'];
  function collect(host,label){return new Promise(done=>{
    const q=label==='schedule'?host.createSelectorQuery():wx.createSelectorQuery().in(host);
    selectors.forEach(selector=>q.selectAll(selector).boundingClientRect());
    q.exec(groups=>done(selectors.flatMap((selector,i)=>(groups[i]||[]).map(
      ({left,right,top,bottom,width,height})=>({host:label,selector,left,right,top,bottom,width,height})))));
  });}
  const hosts=[[p,'page'],[c,'schedule']],bar=p.getTabBar&&p.getTabBar();if(bar)hosts.push([bar,'tab-bar']);
  Promise.all(hosts.map(([host,label])=>collect(host,label))).then(groups=>resolve({route:p.route,theme:p.data.theme.id,
    component_theme:c.data.theme.id,viewport:{width:w.windowWidth,height:w.windowHeight,screenWidth:w.screenWidth,screenHeight:w.screenHeight},
    base_library:wx.getAppBaseInfo().SDKVersion,nodes:[].concat(...groups),fixture_status:getApp().scheduleNativeFixtureStatus(),
    state:{selectedDay:c.data.selectedDay,todayKey:c.data.todayKey,itemCount:c.data.itemCount,expanded:c.data.expanded,countKnown:c.data.countKnown,summary:c.data.summary,showEditor:c.data.showEditor,
      saving:c.data.saving,eventName:c.data.eventName,eventDate:c.data.eventDate,canWrite:c.data.canWrite,
      workdayWarning:c.data.workdayWarning,eventError:c.data.eventError,editorNotice:c.data.editorNotice,
      dashboardDay:p.data.dashboard&&p.data.dashboard.day},
    source:'native component.createSelectorQuery and screenshot; synthetic fixtures; exact production WXML/WXSS; business loading suppressed'}));
})}`;
function validate(measured, item) {
  const errors = [], nodes = (selector) => measured.nodes.filter((node) => node.host === "schedule" && node.selector === selector);
  const expectCount = (selector, count) => { if (nodes(selector).length !== count) errors.push(`${selector}: expected ${count}, got ${nodes(selector).length}`); };
  const visible = item.panel.expanded;
  expectCount(".week", Number(visible)); expectCount(".wd", visible ? 7 : 0); expectCount(".day-title", Number(visible));
  expectCount(".tl-item", visible ? item.panel.items.length : 0); expectCount(".editor-sheet", Number(item.panel.showEditor));
  expectCount(".add-schedule", Number(item.panel.canWrite));
  if (manifest.spec_revision === "UI-INTERACTION-SPEC-06") {
    expectCount(".schedule-fold-toggle", 1);
    const title = nodes(".schedule-toggle")[0], add = nodes(".add-schedule")[0];
    const arrow = nodes(".schedule-fold-toggle")[0], heading = nodes(".schedule-heading")[0];
    if (!arrow || Math.abs(arrow.width - 44) > 1 || Math.abs(arrow.height - 44) > 1)
      errors.push("Trailing fold target must be 44px square");
    if (arrow && (title.right > (add || arrow).left + 1 || (add && add.right > arrow.left + 1) ||
      arrow.right > heading.right + 1)) errors.push("Schedule header controls overlap or differ from title/add/arrow order");
  }
  expectCount(".conflict-line", item.name === "clash" ? 2 : 0);
  expectCount(".workday-status", item.name === "warning" ? 1 : 0);
  if (item.name === "error" && !nodes(".schedule-retry").length) errors.push("Independent schedule retry is absent");
  if (item.name === "load" && !nodes(".sk").length) errors.push("Schedule loading state is absent");
  if (item.name === "empty" && !nodes(".pk-empty").length) errors.push("Schedule empty state is absent");
  if (item.name === "failed" && !nodes(".err-text").length) errors.push("Preserved-draft save error is absent");
  if (["future", "viewer"].includes(item.name)) expectCount(".practice-link", 0);
  if (visible && item.panel.selectedDay !== item.panel.todayKey && !nodes(".back-today").length) errors.push("Return-to-today action is absent");
  if (measured.nodes.some(node => node.host === "page" && [".guide", ".rowlist"].includes(node.selector))) errors.push("Deleted guide or learning summary still renders");
  if (item.name.startsWith("daily-") && measured.nodes.filter(node => node.host === "page" && node.selector === ".daily-task-row").length !== Number(item.name === "daily-open")) errors.push("Daily fold body differs from fixture");
  if (!item.panel.countKnown && /0\s*项/.test(measured.state.summary)) errors.push("Unknown count misreported as zero");
  if (measured.state.selectedDay !== item.panel.selectedDay || measured.state.todayKey !== item.panel.todayKey ||
      (item.route === "pages/today/index" && measured.state.dashboardDay !== today)) errors.push("Schedule/host dates differ from fixture");
  const horizontal = measured.nodes.filter((node) => node.width > 0 && (node.left < -1 || node.right > width + 1));
  const controls = measured.nodes.filter((node) => node.host === "schedule" &&
    [".schedule-toggle", ".schedule-fold-toggle", ".wd", ".icon-btn", ".add-schedule", ".back-today", ".schedule-retry", ".practice-link", ".btn", ".seg > view"].includes(node.selector));
  const small = controls.filter((node) => node.width < 43.5 || node.height < 43.5);
  if (small.length) errors.push("Native touch target below 44px");
  const days = nodes(".wd");
  if (days.length === 7 && (Math.max(...days.map((node) => node.width)) - Math.min(...days.map((node) => node.width)) > 1 ||
      days.slice(1).some((node, index) => node.left < days[index].right - 1))) errors.push("Week targets overlap or differ in width");
  const sheet = nodes(".editor-sheet")[0], foot = nodes(".sheet-foot")[0];
  if (sheet && (sheet.top < -1 || sheet.bottom > measured.viewport.height + 1)) errors.push("Editor exceeds native window");
  if (foot && sheet && (foot.left < sheet.left - 1 || foot.right > sheet.right + 1 || foot.bottom > sheet.bottom + 1)) errors.push("Editor footer exceeds sheet");
  return { validation_errors: errors, horizontal_overflow: horizontal, touch_errors: small };
}
let lastRoute;
async function navigate(route) {
  if (lastRoute === route) return;
  await send("App.callWxMethod", { method: "switchTab", args: [{ url: "/" + route }] });
  lastRoute = route;
}
async function capture(theme, item) {
  await navigate(item.route);
  await call(`async function(id,page,panel){
    const app=getApp();if(!app.scheduleNativeFixtureStatus||app.scheduleNativeFixtureStatus().marker!=='schedule-native-offline-v1')
      throw Error('Connected project is not the prepared offline schedule copy');
    app.theme.setTheme(id);app.themeFixture(page);await new Promise(resolve=>wx.nextTick(resolve));
    const p=getCurrentPages().slice(-1)[0],c=p.selectComponent('#schedule');
    if(!c||!c.applySchedulePresentationFixture)throw Error('Offline schedule fixture adapter is absent');
    c.applySchedulePresentationFixture(JSON.stringify(panel));
    const bar=p.getTabBar&&p.getTabBar();if(bar)bar.setData({selected:0,scheduleOverlayVisible:panel.showEditor});
    await new Promise(resolve=>wx.nextTick(resolve));wx.pageScrollTo({scrollTop:0,duration:0});return true;
  }`, [theme.id, item.page, item.panel]);
  const name = `${theme.id}--${item.name}`, screenshotErrors = [];
  async function screenshot(suffix) {
    try {
      const png = await send("App.captureScreenshot"), bytes = Buffer.from(png.data, "base64");
      if (bytes.length < 24 || bytes.toString("hex", 0, 8) !== "89504e470d0a1a0a") throw Error("Screenshot is not a PNG");
      const pixelWidth = bytes.readUInt32BE(16), pixelHeight = bytes.readUInt32BE(20);
      const scaleX = pixelWidth / width, scaleY = pixelHeight / viewports[width];
      // DevTools rescales captures independently of the simulator's logical
      // viewport. Assert the native viewport above and the PNG aspect here.
      if (!pixelWidth || !pixelHeight || Math.abs(scaleX - scaleY) / scaleX > .02)
        throw Error("Screenshot aspect differs from the verified logical viewport");
      const file = name + suffix + ".png";
      fs.writeFileSync(path.join(out, file), bytes);
      return { file, sha256: crypto.createHash("sha256").update(bytes).digest("hex"),
        pixel_width: pixelWidth, pixel_height: pixelHeight, logical_width: width, logical_height: viewports[width], scale_x: scaleX, scale_y: scaleY };
    } catch (error) { screenshotErrors.push(error.message); return null; }
  }
  // The actual host remains visible in a separate top capture. Main captures
  // scroll the new panel into view so its rows are not hidden below the hero.
  const hostScreenshot = item.name === "today" ? await screenshot("--host-top") : null;
  if (!item.panel.showEditor) await call(`function(){return new Promise(resolve=>{
    const c=getCurrentPages().slice(-1)[0].selectComponent('#schedule');
    c.createSelectorQuery().select('.schedule-panel').boundingClientRect(rect=>{
      if(!rect)throw Error('Schedule root is missing');
      wx.pageScrollTo({scrollTop:Math.max(0,rect.top-12),duration:0,complete:()=>wx.nextTick(()=>resolve(true))});
    }).exec();
  });}`);
  // Wait for rendered nodes instead of an assumed animation duration.
  let measured;
  for (let attempt = 0; attempt < 4; attempt++) {
    measured = await call(geometry);
    if (measured.nodes.some((node) => node.host === "schedule" && node.selector === (item.panel.expanded ? ".week" : ".schedule-toggle"))) break;
    await call("function(){return new Promise(resolve=>wx.nextTick(resolve));}");
  }
  if (measured.route !== item.route || measured.theme !== theme.id || measured.component_theme !== theme.id ||
      measured.viewport.screenWidth !== width || measured.viewport.screenHeight !== viewports[width] || measured.viewport.width !== width)
    throw Error("Unexpected native route/theme/viewport: " + JSON.stringify({ route: measured.route, theme: measured.theme,
      component_theme: measured.component_theme, viewport: measured.viewport }));
  if (measured.fixture_status.useCloud || measured.fixture_status.transportAttempts) throw Error("Offline transport invariant failed");
  Object.assign(measured, validate(measured, item), { fixture: item.name, unverified: item.unverified });
  const mainScreenshot = await screenshot("");
  measured.screenshot = mainScreenshot?.file || null;
  measured.screenshot_sha256 = mainScreenshot?.sha256 || null;
  measured.screenshot_dimensions = mainScreenshot;
  measured.host_screenshot = hostScreenshot;
  measured.screenshot_position = item.panel.showEditor ? "editor at host top" : "schedule panel scrolled into view";
  measured.screenshot_errors = screenshotErrors;
  fs.writeFileSync(path.join(out, name + ".json"), JSON.stringify(measured, null, 2) + "\n");
  console.log("NATIVE_SCHEDULE_CAPTURED " + width + " " + name);
  return { name, route: item.route, nodes: measured.nodes.length, validation_errors: measured.validation_errors,
    horizontal_overflow: measured.horizontal_overflow, touch_errors: measured.touch_errors,
    screenshot_errors: screenshotErrors, screenshot_sha256: measured.screenshot_sha256, unverified: item.unverified };
}
async function run() {
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject;
    setTimeout(() => reject(Error("Native automation bridge connection timed out")), 10000).unref(); });
  const status = await call("function(){const a=getApp();return a.scheduleNativeFixtureStatus&&a.scheduleNativeFixtureStatus();}");
  if (!status || status.marker !== manifest.marker || status.useCloud) throw Error("Refusing a project without the offline fixture marker");
  fs.mkdirSync(out, { recursive: true });
  fs.copyFileSync(manifestFile, path.join(out, "source-manifest.json"));
  if (process.argv.includes("--fold-actions")) {
    const results = [];
    for (const theme of themes) {
      const item = fixture("daily-open");
      await capture(theme, item);
      const result = await call(`async function(){
        const app=getApp(),p=getCurrentPages().slice(-1)[0],c=p.selectComponent('#schedule');
        const before=app.scheduleNativeFixtureStatus();
        c.setData({expanded:true});
        const observe=()=>({schedule:c.data.expanded,daily:p.data.sections.daily,review:p.data.sections.review});
        const start=observe();c.toggleExpanded();await new Promise(r=>wx.nextTick(r));const folded=observe();
        p.toggleSection({currentTarget:{dataset:{section:'daily'}}});await new Promise(r=>wx.nextTick(r));const daily=observe();
        c.toggleExpanded();await new Promise(r=>wx.nextTick(r));const opened=observe();
        p.toggleSection({currentTarget:{dataset:{section:'daily'}}});await new Promise(r=>wx.nextTick(r));const restored=observe();
        return {start,folded,daily,opened,restored,before,after:app.scheduleNativeFixtureStatus(),
          source:'actual production handlers through native bridge; offline synthetic data; not physical touch'};
      }`);
      if (!result.start.schedule || result.folded.schedule || result.daily.daily || !result.opened.schedule ||
          !result.restored.daily || result.start.review !== result.restored.review ||
          result.before.businessRequests !== result.after.businessRequests || result.after.transportAttempts)
        throw Error("Independent fold handler contract failed: " + JSON.stringify(result));
      results.push({theme:theme.id,...result});
    }
    fs.writeFileSync(path.join(out,"fold-actions.json"),JSON.stringify({width,results},null,2)+"\n");
    console.log("NATIVE_FOLD_HANDLERS_PASS " + results.length);return;
  }
  const started = Date.now(), results = [], failures = [];
  const report = path.join(out, "matrix" + (only ? "-" + only : "") + (arg("case") ? "-" + cases.join("-") : "") + ".json");
  const save = () => {
    const completed = new Set([...results.map((result) => result.name), ...failures.map((failure) => failure.name)]);
    const notRun = items.flatMap((item) => themes.map((theme) => `${theme.id}--${item.name}`)).filter((name) => !completed.has(name));
    fs.writeFileSync(report, JSON.stringify({ width, height: viewports[width], themes: themes.map((theme) => theme.id),
      spec_revision: manifest.spec_revision, design_revision: manifest.design_revision,
      expected_groups: items.length * themes.length, groups: results.length, results, failures, not_run: notRun,
      elapsed_ms: Date.now() - started, source_manifest_sha256: crypto.createHash("sha256").update(fs.readFileSync(manifestFile)).digest("hex"),
      native_actions_status: "NOT_RUN", physical_device_status: "NOT_RUN",
      acceptance_scope: "synthetic native presentation; real keyboard/delete dialog/clock transitions, business E2E and physical devices require separate evidence" }, null, 2) + "\n");
  };
  save(); let consecutiveFailures = 0;
  matrix: for (const item of items) for (const theme of themes) {
    try { results.push(await capture(theme, item)); consecutiveFailures = 0; }
    catch (error) { failures.push({ name: `${theme.id}--${item.name}`, error: error.message }); consecutiveFailures++; console.error(error.message); }
    save(); if (consecutiveFailures >= 3) break matrix;
  }
  const bad = results.filter((result) => result.validation_errors.length || result.horizontal_overflow.length || result.screenshot_errors.length);
  console.log(JSON.stringify({ groups: results.length, failed_groups: bad.map((result) => result.name), failures, report }));
  if (failures.length || bad.length || results.length !== items.length * themes.length) process.exitCode = 1;
}
run().catch((error) => { console.error(error); process.exitCode = 1; }).finally(() => socket.close());
