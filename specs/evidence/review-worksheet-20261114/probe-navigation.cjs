// Check native navigation across the existing detail route and the worksheet fixture.
const fs = require("node:fs");

const [, , port, out, theme, target = "worksheet"] = process.argv;
if (!port || !out || !theme) throw Error("Usage: probe-navigation.cjs <port> <out> <theme> [worksheet|record]");
fs.mkdirSync(out, { recursive: true });
const socket = new WebSocket(`ws://127.0.0.1:${port}`);
let sequence = 0;
const pending = new Map();
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = String(++sequence);
    const timer = setTimeout(() => { pending.delete(id); reject(Error(`${method} timed out`)); }, 8000);
    pending.set(id, (result) => { clearTimeout(timer); result.error ? reject(Error(JSON.stringify(result.error))) : resolve(result.result); });
    socket.send(JSON.stringify({ id, method, params }));
  });
}
socket.onmessage = ({ data }) => {
  const response = JSON.parse(data), waiter = pending.get(response.id);
  if (waiter) { pending.delete(response.id); waiter(response); }
};
const call = async (functionDeclaration, ...args) => (await send("App.callFunction", { functionDeclaration, args })).result;
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const routes = { worksheet: "/pages/review-worksheet/index", record: "/pages/record-detail/index" };
const route = routes[target];

socket.onopen = async () => {
  try {
    const init = await call(`async function(theme){ const app = getApp();
      const scope = app.worksheetFixtureScene('ready'); app.theme.setTheme(theme);
      await app.refreshBootstrap(false); return scope; }`, theme);
    await call(`function(){wx.reLaunch({url:'/pages/today/index'});return true;}`);
    await delay(700);
    const status = await call(`function(route,scope){return new Promise(resolve=>wx.navigateTo({url:route
      + '?childId='+scope.child.id+'&day='+scope.day+'&planId='+scope.plan,
      success:()=>resolve('ok'),fail:(error)=>resolve(error.errMsg)}));}`, route, init);
    if (status !== "ok") throw Error(status);
    await delay(850);
    const info = await call(`function(){return new Promise(resolve=>{
      const p=getCurrentPages().slice(-1)[0], q=wx.createSelectorQuery();
      q.select('.worksheet-overview').boundingClientRect();q.exec(([overview])=>resolve({route:p.route,
        theme:p.data.theme.id,screen:wx.getWindowInfo(),capsule:wx.getMenuButtonBoundingClientRect(),overview}));});}`);
    const screenshot = await send("App.captureScreenshot");
    fs.writeFileSync(`${out}/${target}-${theme}.png`, Buffer.from(screenshot.data, "base64"));
    fs.writeFileSync(`${out}/${target}-${theme}.json`, JSON.stringify(info, null, 2) + "\n");
    console.log(JSON.stringify(info));
  } catch (error) {
    console.error(error.message); process.exitCode = 1;
  } finally {
    socket.close();
  }
};
socket.onerror = () => { console.error("DevTools automation unavailable"); process.exitCode = 1; };
