// Copies the production miniapp to an empty directory and uses a synthetic transport.
const fs = require("node:fs");
const path = require("node:path");
const { createHash } = require("node:crypto");

const root = path.resolve(__dirname, "../../..");
const source = path.join(root, "apps/miniprogram");
if (process.argv.length !== 3) throw Error("Pass a new directory for the offline fixture");
const out = path.resolve(process.argv[2]);
if (fs.existsSync(out)) throw Error("The fixture directory must not exist");
fs.cpSync(source, out, { recursive: true, errorOnExist: true, force: false });

function configure(name, update) {
  const file = path.join(out, name);
  const config = JSON.parse(fs.readFileSync(file, "utf8"));
  update(config);
  fs.writeFileSync(file, JSON.stringify(config, null, 2) + "\n");
}

configure("project.config.json", (config) => {
  config.projectname = "push-kids-review-worksheet-offline";
  config.libVersion = "3.17.4";
  config.setting.lazyloadPlaceholderEnable = false;
});
configure("app.json", (config) => {
  config.plugins = {};
  config.pages = ["pages/today/index", ...config.pages.filter((route) => route !== "pages/today/index")];
});
fs.writeFileSync(path.join(out, "config.js"), "module.exports = { useCloud: false, localFamilyId: 'worksheet-fixture' };\n");
fs.copyFileSync(path.join(__dirname, "synthetic-api.cjs"), path.join(out, "utils/api.js"));
const app = path.join(out, "app.js");
const body = fs.readFileSync(app, "utf8");
if (!body.includes("App({")) throw Error("Fixture cannot attach to App");
fs.writeFileSync(app, body.replace("App({", `App({
  worksheetFixtureScene(scene) { return require('./utils/api').worksheetScene(scene); },
  worksheetFixtureCalls() { return require('./utils/api').worksheetCalls(); },
  worksheetFixtureRestartTheme() { return require('./presentation/theme/state').createThemeStore(wx).initialize().id; },`));

const hash = (filename) => createHash("sha256").update(fs.readFileSync(filename)).digest("hex");
const paths = fs.readdirSync(source, { recursive: true }).filter((relative) =>
  fs.statSync(path.join(source, relative)).isFile()).sort();
const overrides = ["app.js", "app.json", "config.js", "project.config.json", "utils/api.js"];
const manifest = { overrides, production: {}, fixtures: {} };
for (const relative of paths) {
  const original = hash(path.join(source, relative));
  const copy = hash(path.join(out, relative));
  if (overrides.includes(relative)) manifest.fixtures[relative] = copy;
  else if (original !== copy) throw Error(`Unexpected fixture change: ${relative}`);
  manifest.production[relative] = original;
}
fs.writeFileSync(path.join(out, "worksheet-source-sha256.json"), JSON.stringify(manifest, null, 2) + "\n");
console.log(out);
