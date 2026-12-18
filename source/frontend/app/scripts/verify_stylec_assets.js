// 风格C资源替换后的真实浏览器验证：逐页检查图片加载 + 控制台错误
// 关键：用 evaluateOnNewDocument 预置登录态，确保每次 goto 都是全新页面、真实渲染目标路由
const puppeteer = require("puppeteer-core");
const fs = require("fs");
const path = require("path");

const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const OUT = path.resolve(__dirname, "../../../../ui-upgrade/screenshots/stylec-assets");
const API = "http://127.0.0.1:5000/api/v1";
const BASE = "http://localhost:5173";

async function apiLogin(username, password) {
  const r = await fetch(`${API}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  return r.json();
}

const PAGES = [
  ["login", "pages/login/login"],
  ["register", "pages/register/register"],
  ["admin-login", "pages/admin/login"],
  ["home", "pages/home/home"],
  ["items", "pages/items/items"],
  ["todos", "pages/todos/todos"],
  ["reminders", "pages/reminders/reminders"],
  ["ai", "pages/ai/ai"],
  ["history", "pages/history/history"],
  ["stats", "pages/stats/stats"],
  ["backup", "pages/backup/backup"],
  ["space", "pages/space/space"],
  ["profile", "pages/profile/profile"],
  ["item-form", "pages/item-form/item-form"],
  ["todo-form", "pages/todo-form/todo-form"],
];

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const login = await apiLogin("testuser1", "123456");
  console.log("login code:", login.code);
  const token = login.data.access_token;
  const user = login.data.user;

  const browser = await puppeteer.launch({
    executablePath: CHROME,
    headless: "new",
    args: ["--window-size=430,900", "--disable-features=Translate"],
    defaultViewport: { width: 430, height: 900 },
  });

  let totalErrors = 0, totalBrokenImages = 0;
  const report = [];

  for (const [name, route] of PAGES) {
    const page = await browser.newPage();
    const errors = [];
    page.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 180)); });
    page.on("pageerror", (e) => errors.push("PAGEERROR: " + String(e).slice(0, 180)));

    // 在每个文档加载前注入登录态，保证守卫判定为已登录
    await page.evaluateOnNewDocument((d) => {
      try {
        localStorage.setItem("access_token", d.token);
        localStorage.setItem("user_info", JSON.stringify(d.user));
      } catch (e) {}
    }, { token, user });

    const url = `${BASE}/#/${route}`;
    await page.goto(url, { waitUntil: "networkidle2", timeout: 60000 });
    await new Promise((r) => setTimeout(r, 1500));

    const state = await page.evaluate(() => {
      const imgs = Array.from(document.querySelectorAll("img"));
      const staticImgs = imgs.filter((i) => (i.currentSrc || i.src || "").includes("/static/"));
      const broken = staticImgs.filter((i) => i.complete && i.naturalWidth === 0).map((i) => i.currentSrc || i.src);
      const bodyText = (document.body.innerText || "").replace(/\n+/g, " ").slice(0, 90);
      return { hash: location.hash, staticCount: staticImgs.length, broken, bodyText };
    });

    const shot = path.join(OUT, `${name}.png`);
    await page.screenshot({ path: shot });
    const hasErr = errors.length > 0, hasBroken = state.broken.length > 0;
    totalErrors += errors.length;
    totalBrokenImages += state.broken.length;
    report.push({ page: name, hash: state.hash, staticImgs: state.staticCount, broken: state.broken.length, consoleErrors: errors.length, bodyText: state.bodyText });
    console.log(`${hasErr || hasBroken ? "FAIL" : "OK  "} ${name.padEnd(12)} hash=${state.hash} static图=${state.staticCount} 破图=${state.broken.length} err=${errors.length} | ${state.bodyText.slice(0, 40)}`);
    if (state.broken.length) console.log("    broken:", state.broken.slice(0, 3));
    if (errors.length) console.log("    errors:", errors.slice(0, 2));
    await page.close();
  }

  await browser.close();
  console.log("\n==== 汇总 ====");
  console.log("页面数:", PAGES.length, "| 破图总数:", totalBrokenImages, "| 控制台错误总数:", totalErrors);
  fs.writeFileSync(path.join(OUT, "report.json"), JSON.stringify(report, null, 2));
  // 校验截图确实各不相同（防止假通过）
  const files = fs.readdirSync(OUT).filter((f) => f.endsWith(".png"));
  const sizes = files.map((f) => fs.statSync(path.join(OUT, f)).size);
  const uniq = new Set(sizes).size;
  console.log("截图数:", files.length, "| 不同大小数:", uniq, uniq >= files.length * 0.7 ? "(多样性OK)" : "(警告：截图高度重复，可能导航未生效)");
  process.exit(totalBrokenImages === 0 && totalErrors === 0 ? 0 : 1);
})().catch((e) => { console.error("FATAL:", e); process.exit(2); });
