/**
 * 全站顶栏统一专项验证（2026-12-19）
 * 期望：所有使用原生导航栏的页面 → 顶栏背景 rgb(247,245,241)、字色 rgb(47,58,51)、标题字重 600；
 *       首页（自定义顶区）不出现 uni-page-head 绿底；全页破图 0、控制台错误 0。
 * 用法：node scripts/verify_navbar_unify.js
 */
const puppeteer = require("puppeteer-core");
const path = require("path"); const fs = require("fs");
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const API = "http://127.0.0.1:5000/api/v1", BASE = "http://localhost:5173";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const OUT = path.resolve(__dirname, "../../../../ui-upgrade/screenshots/navbar-unify");
const ROUTES = [
  ["home", "pages/home/home", "custom"],
  ["items", "pages/items/items", "native"],
  ["todos", "pages/todos/todos", "native"],
  ["ai", "pages/ai/ai", "native"],
  ["profile", "pages/profile/profile", "native"],
  ["stats", "pages/stats/stats", "native"],
  ["reminders", "pages/reminders/reminders", "native"],
  ["space", "pages/space/space", "native"],
  ["item-detail", "pages/item-detail/item-detail?id=1", "native"],
  ["backup", "pages/backup/backup", "native"],
];
const SHOT = new Set(["home", "items", "todos", "stats", "profile", "space"]);
(async () => {
  const login = await (await fetch(`${API}/auth/login`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ username: "testuser1", password: "123456" }) })).json();
  const token = login.data.access_token, user = login.data.user;
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: "new", defaultViewport: { width: 430, height: 932 } });
  let failed = 0;
  for (const [name, route, expect] of ROUTES) {
    const page = await browser.newPage();
    const errs = [];
    page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 100)); });
    page.on("pageerror", (e) => errs.push("PAGEERR:" + String(e).slice(0, 100)));
    await page.evaluateOnNewDocument((t, u) => { localStorage.setItem("access_token", t || ""); localStorage.setItem("user_info", JSON.stringify(u || {})); }, token, user);
    await page.goto(`${BASE}/#/${route}`, { waitUntil: "networkidle2", timeout: 30000 });
    await sleep(1000);
    const info = await page.evaluate(() => {
      const bar = document.querySelector("uni-page-head .uni-page-head");
      const bd = document.querySelector("uni-page-head .uni-page-head-bd");
      const cs = bar ? getComputedStyle(bar) : null;
      const bs = bd ? getComputedStyle(bd) : null;
      return {
        hasHead: !!bar,
        bg: cs ? cs.backgroundColor : null,
        color: cs ? cs.color : null,
        weight: bs ? bs.fontWeight : null,
        title: bd ? bd.innerText.trim() : null,
        broken: Array.from(document.querySelectorAll("img")).filter((i) => i.complete && i.naturalWidth === 0).length,
        statusBar: !!document.querySelector(".home"),
      };
    });
    const okBg = expect === "custom" ? !info.hasHead : (info.hasHead && info.bg === "rgb(247, 245, 241)");
    const okColor = expect === "custom" ? true : info.color === "rgb(47, 58, 51)";
    const okWeight = expect === "custom" ? true : info.weight === "600";
    const pass = okBg && okColor && okWeight && info.broken === 0 && errs.length === 0;
    if (!pass) failed++;
    console.log(`${pass ? "PASS" : "FAIL"} ${name.padEnd(12)} ${expect.padEnd(6)} bg=${info.bg} color=${info.color} weight=${info.weight} title=${info.title} broken=${info.broken} errs=${errs.length}`);
    if (SHOT.has(name)) await page.screenshot({ path: path.join(OUT, `${name}.png`) });
    await page.close();
  }
  console.log(`\nRESULT: ${ROUTES.length - failed}/${ROUTES.length} passed`);
  await browser.close();
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
