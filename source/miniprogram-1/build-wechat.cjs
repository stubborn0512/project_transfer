/* Independent WeChat build/post-processing. Never cleans source or user example files. */
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const vm = require("vm");
const { spawnSync } = require("child_process");
const base = __dirname;
const frontend = path.resolve(base, "../frontend/app");
const output = path.join(base, "wechat");
const reportPath = path.join(base, "migration-validation.json");
const hash = (file) => crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const file = path.join(dir, entry.name);
    return entry.isDirectory() ? walk(file) : [file];
  });
}
function snapshot(files) { return Object.fromEntries(files.map((file) => [file, hash(file)])); }
function assertUnchanged(snapshot) {
  for (const [file, before] of Object.entries(snapshot)) {
    if (hash(file) !== before) throw new Error("Protected file changed: " + file);
  }
}
function writeGenerated(relative, content) {
  const file = path.resolve(output, relative);
  if (!file.startsWith(output + path.sep)) throw new Error("Unsafe generated path");
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, content, "utf8");
}
const json = (value) => JSON.stringify(value, null, 2) + "\n";
function run(command, args, cwd, capture = false) {
  const result = spawnSync(command, args, { cwd, encoding: "utf8", stdio: capture ? "pipe" : "inherit" });
  if (result.status !== 0) throw new Error("Command failed: " + command + " " + args.join(" ") + "\n" + (result.stderr || ""));
  return result.stdout;
}
const args = process.argv.slice(2);
if (args.length > 1 || (args.length && args[0] !== "--postprocess")) {
  throw new Error("Usage: node build-wechat.cjs [--postprocess]");
}
const protectedFiles = walk(path.join(frontend, "src"));
for (const name of ["app.js", "app.json", "app.wxss", "sitemap.json", "project.private.config.json", "project.config.json"]) {
  protectedFiles.push(path.join(base, name));
}
for (const name of ["pages", "components", "utils"]) protectedFiles.push(...walk(path.join(base, name)));
const before = snapshot(protectedFiles);
const config = JSON.parse(fs.readFileSync(path.join(base, "project.config.json"), "utf8"));
if (!/^wx[0-9a-f]{16}$/i.test(config.appid)) throw new Error("Existing real AppID is required");
if (config.miniprogramRoot !== "wechat/") throw new Error("Root project must point to wechat/");
if (!args.includes("--postprocess")) {
  run(process.execPath, [path.join(frontend, "node_modules/@dcloudio/vite-plugin-uni/bin/uni.js"),
    "build", "-p", "mp-weixin", "--outDir", output, "--emptyOutDir", "false"], frontend);
}
if (!fs.existsSync(path.join(output, "app.json"))) throw new Error("Missing generated application");
// Vite may skip copying already-existing assets with emptyOutDir:false. Always
// restart optimization from source bytes, avoiding repeated lossy recompression.
for (const asset of walk(path.join(frontend, "src/static"))) {
  const relative = path.relative(path.join(frontend, "src"), asset);
  const target = path.join(output, relative);
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.copyFileSync(asset, target);
}
const rawBytes = walk(output).reduce((sum, file) => sum + fs.statSync(file).size, 0);
const optimization = JSON.parse(run("python", [path.join(base, "optimize-wechat.py")], base, true));

// Vue page-owned navigation remains the only visible bar. This native component
// satisfies WeChat's custom:true entry contract; it deliberately renders no second bar.
writeGenerated("custom-tab-bar/index.js", "Component({ options: { styleIsolation: 'isolated' } });\n");
writeGenerated("custom-tab-bar/index.json", json({ component: true }));
writeGenerated("custom-tab-bar/index.wxml", "<view class=\"native-tabbar-placeholder\" aria-hidden=\"true\"></view>\n");
writeGenerated("custom-tab-bar/index.wxss", ".native-tabbar-placeholder { display: none; width: 0; height: 0; pointer-events: none; }\n");

// Do not depend on a glass filter unsupported by some WebView runtimes.
const barCss = "components/custom-tabbar/custom-tabbar.wxss";
let css = fs.readFileSync(path.join(output, barCss), "utf8");
css = css.split("\n.cust-tabbar { background: #ffffff; bottom: 18rpx;")[0];
css = css.replace(/(?:-webkit-)?backdrop-filter:[^;}]+;?/g, "");
css += "\n.cust-tabbar { background: #ffffff; bottom: 18rpx; bottom: calc(18rpx + env(safe-area-inset-bottom)); }\n";
css += ".ct-indicator { background: #e0ece0; } .ct-pill { gap: 0; } .ct-text { margin-top: 4rpx; }\n";
writeGenerated(barCss, css);

// WeChat WXSS cannot load package-local background images: embed compressed PNGs.
const backgrounds = [];
for (const file of walk(output).filter((file) => file.endsWith(".wxss"))) {
  const text = fs.readFileSync(file, "utf8");
  const updated = text.replace(/url\((["']?)([^)'"\s]+)\1\)/g, (full, quote, value) => {
    if (/^(data:|https?:)/.test(value)) return full;
    const asset = value.startsWith("/") ? path.join(output, value.slice(1)) : path.resolve(path.dirname(file), value);
    if (!asset.startsWith(output + path.sep) || !fs.existsSync(asset)) throw new Error("Missing background: " + value);
    const extension = path.extname(asset).slice(1).toLowerCase();
    if (!["png", "jpg", "jpeg"].includes(extension)) throw new Error("Unrecognized image: " + asset);
    backgrounds.push({ stylesheet: path.relative(output, file).replaceAll("\\", "/"), asset: path.relative(output, asset).replaceAll("\\", "/") });
    return "url(\"data:image/" + (extension === "jpg" ? "jpeg" : extension) + ";base64," + fs.readFileSync(asset).toString("base64") + "\")";
  });
  if (updated !== text) writeGenerated(path.relative(output, file), updated);
}

// The original Skyline example is retained in the root; compiled pages use WebView.
writeGenerated("project.config.json", json({ ...config, miniprogramRoot: "./", libVersion: "3.18.2",
  setting: { ...config.setting, urlCheck: true, bigPackageSizeSupport: false } }));
const app = JSON.parse(fs.readFileSync(path.join(output, "app.json"), "utf8"));
app.renderer = "webview";
// Required by WeChat's component lazy-injection quality check. Keep this in the
// independent pipeline so rebuilding does not silently remove the setting.
app.lazyCodeLoading = "requiredComponents";
writeGenerated("app.json", json(app));

const errors = [];
const checks = [];
function check(name, passed, detail) {
  checks.push({ name, passed: Boolean(passed), detail });
  if (!passed) errors.push(name);
}
const generated = walk(output);
const generatedSet = new Set(generated);
for (const file of generated.filter((file) => file.endsWith(".json"))) JSON.parse(fs.readFileSync(file, "utf8"));
check("JSON syntax", true, generated.filter((file) => file.endsWith(".json")).length);
for (const page of app.pages) {
  check("Page: " + page, [".js", ".json", ".wxml", ".wxss"].every((ext) => generatedSet.has(path.join(output, page + ext))), "four native files");
}
for (const tab of app.tabBar.list) {
  const pageText = fs.readFileSync(path.join(output, tab.pagePath + ".wxml"), "utf8");
  const pageConfig = JSON.parse(fs.readFileSync(path.join(output, tab.pagePath + ".json"), "utf8"));
  check("Single page-owned TabBar: " + tab.pagePath,
    (pageText.match(/<custom-tabbar\b/g) || []).length === 1 && !!pageConfig.usingComponents["custom-tabbar"], "existing Vue navigation preserved");
  for (const icon of [tab.iconPath, tab.selectedIconPath]) check("Tab icon: " + icon, generatedSet.has(path.join(output, icon)), "local PNG");
}
check("Native custom-tab-bar entry", [".js", ".json", ".wxml", ".wxss"].every((ext) => generatedSet.has(path.join(output, "custom-tab-bar/index" + ext))), "empty native entry; no duplicate visual bar");
check("Latest items UI", fs.readFileSync(path.join(output, "pages/items/items.wxml"), "utf8").includes("物品管理") && fs.readFileSync(path.join(output, "pages/items/items.wxml"), "utf8").includes("items-fab"), "new template compiled");
const graphErrors = [];
for (const file of generated.filter((file) => file.endsWith(".json"))) {
  const entry = JSON.parse(fs.readFileSync(file, "utf8"));
  for (const [name, value] of Object.entries(entry.usingComponents || {})) {
    if (value.startsWith("plugin://")) continue;
    const component = value.startsWith("/") ? path.join(output, value.slice(1)) : path.resolve(path.dirname(file), value);
    if (![".js", ".json", ".wxml"].every((ext) => generatedSet.has(component + ext))) graphErrors.push({ file, name, value });
  }
}
check("Local component graph", graphErrors.length === 0, graphErrors);
let browserGlobals = [];
for (const file of generated.filter((file) => file.endsWith(".js"))) {
  const content = fs.readFileSync(file, "utf8");
  new vm.Script(content, { filename: file });
  if (/(?:window|document)\./.test(content) && !file.includes("vendor.js")) browserGlobals.push(path.relative(output, file));
}
check("JavaScript syntax", true, generated.filter((file) => file.endsWith(".js")).length);
check("H5-only business globals removed", browserGlobals.length === 0, browserGlobals);
const cssWarnings = [];
for (const file of generated.filter((file) => file.endsWith(".wxss"))) {
  const text = fs.readFileSync(file, "utf8");
  const urlValues = [...text.matchAll(/url\((["']?)([^)'"\s]+)\1\)/g)].map((match) => match[2]);
  if (urlValues.some((value) => !/^(data:|https?:)/.test(value))) errors.push("Package-local WXSS image: " + file);
  if (/clip-path|gap:|env\(|var\(/.test(text)) cssWarnings.push(path.relative(output, file).replaceAll("\\", "/"));
}
const finalBytes = generated.reduce((sum, file) => sum + fs.statSync(file).size, 0);
check("Single main package below 2 MiB", finalBytes < 2 * 1024 * 1024, finalBytes);
check("WebView isolated from original Skyline example", app.renderer === "webview", "original app.json unchanged");
check("Component lazy injection enabled", app.lazyCodeLoading === "requiredComponents", app.lazyCodeLoading);
const mediaFiles = generated.filter((file) => /\.(png|jpe?g|gif|webp|svg|mp3|wav|aac|m4a|ogg)$/i.test(file));
const mediaBytes = mediaFiles.reduce((sum, file) => sum + fs.statSync(file).size, 0);
const mediaQuality = { totalBytes: mediaBytes, recommendedBudgetBytes: 200 * 1024,
  withinRecommendedBudget: mediaBytes <= 200 * 1024,
  note: "Aggregate media optimization recommendation; not the 2 MiB main-package limit.",
  filesOver200KiB: mediaFiles.filter((file) => fs.statSync(file).size > 200 * 1024).map((file) => path.relative(output, file)) };
assertUnchanged(before);
check("Source and original files unchanged during pipeline", true, protectedFiles.length);
const env = require(path.join(frontend, "node_modules/vite")).loadEnv("production", frontend);
const mode = env.VITE_DEFAULT_MODE || "lan";
const report = { timestamp: new Date().toISOString(), status: errors.length ? "VALIDATION_FAILED" : "BUILD_AND_STATIC_CHECKS_PASSED_RUNTIME_NOT_VERIFIED",
  appid: config.appid, source: "../frontend/app/src", output: "wechat/", renderer: app.renderer,
  pages: app.pages.length, tabs: app.tabBar.list.length, rawBytes, finalBytes,
  packageMiB: finalBytes / 1048576, optimization, embeddedBackgrounds: backgrounds, mediaQuality,
  checks, errors, cssRuntimeChecksNeeded: cssWarnings,
  environment: { mode, lanHost: env.VITE_LAN_HOST || "", productionApiStillPlaceholder: !env.VITE_PROD_API || env.VITE_PROD_API.includes("your-domain.example.com"), domainValidationEnabled: true },
  runtime: { wechatIDECompile: "NOT_RUN", simulator: "NOT_RUN", device: "NOT_RUN", realApiCRUD: "NOT_RUN", visualAcceptance: "NOT_RUN" },
  release: { ready: false, uploaded: false, reasons: ["Current backend mode is LAN, not a public HTTPS endpoint", "Production API remains a placeholder", "WeChat IDE / device testing and account/domain/privacy/review checks are not complete", "Existing backup export generates a server file but does not yet download it to the client"] },
  preservation: { filesChecked: protectedFiles.length, originalExampleRetained: true, rootAppidRetained: true, sourceImagesUnchanged: true, h5ServiceUntouched: true, databaseUntouched: true },
  rebuild: "node source/miniprogram-1/build-wechat.cjs" };
fs.writeFileSync(reportPath, json(report), "utf8");
console.log(json({ status: report.status, pages: report.pages, tabs: report.tabs, rawBytes, finalBytes, packageMiB: report.packageMiB, compressedPngs: optimization.changed, embeddedBackgrounds: backgrounds.length, checks: checks.length, errors }));
if (errors.length) process.exitCode = 1;
