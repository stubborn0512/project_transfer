// M3 H5 真实浏览器验收：登录→逐页访问→截图→收集控制台错误
const puppeteer = require("puppeteer-core");
const fs = require("fs");
const path = require("path");

const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const OUT = path.resolve(__dirname, "../../ui-upgrade/screenshots/m3-h5");
const API = "http://127.0.0.1:5000/api/v1";

async function apiRegister(username, password) {
  const r = await fetch(`${API}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  return r.json();
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const ts = String(Date.now()).slice(-6);
  const U = `m3h5_${ts}`, P = "Passw0rd6";
  const reg = await apiRegister(U, P);
  console.log("register:", reg.code === 0 ? "ok" : JSON.stringify(reg).slice(0, 120));

  const browser = await puppeteer.launch({
    executablePath: CHROME,
    headless: "new",
    args: ["--window-size=430,900", "--disable-features=Translate"],
    defaultViewport: { width: 430, height: 900 },
  });
  const page = await browser.newPage();
  const errors = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 160)); });
  page.on("pageerror", (e) => errors.push("PAGEERROR: " + String(e).slice(0, 160)));

  const shots = [];
  async function shot(name) {
    await new Promise((r) => setTimeout(r, 900));
    await page.screenshot({ path: path.join(OUT, name) });
    shots.push(name);
    console.log("shot:", name, page.url());
  }

  // 登录页
  await page.goto("http://localhost:5173/#/pages/login/login", { waitUntil: "networkidle2", timeout: 60000 });
  await shot("01-login.png");

  // UI 登录
  await page.evaluate(() => {
    const set = (el, v) => {
      const s = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
      s.call(el, v);
      el.dispatchEvent(new Event("input", { bubbles: true }));
    };
    const inputs = document.querySelectorAll("uni-input input");
    set(inputs[0], arguments[2] || "");
  }).catch(() => {});
  // uni-app H5 input 结构：直接用原生 setter
  const typeInto = async (idx, value) => {
    await page.evaluate((idx, value) => {
      const el = document.querySelectorAll("uni-input input")[idx];
      if (!el) return;
      const s = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
      s.call(el, value);
      el.dispatchEvent(new Event("input", { bubbles: true }));
      el.dispatchEvent(new Event("change", { bubbles: true }));
    }, idx, value);
  };
  await typeInto(0, U);
  await typeInto(1, P);
  await page.evaluate(() => {
    const btns = [...document.querySelectorAll("uni-button")];
    const b = btns.find((x) => x.textContent.includes("登 录") || x.textContent.includes("登录"));
    if (b) b.click();
  });
  await new Promise((r) => setTimeout(r, 2500));
  console.log("after login url:", page.url());
  await shot("02-home.png");

  // 逐页访问（tab 页与业务页）
  const pages = [
    ["03-items", "#/pages/items/items"],
    ["04-todos", "#/pages/todos/todos"],
    ["05-ai", "#/pages/ai/ai"],
    ["06-profile", "#/pages/profile/profile"],
    ["07-stats", "#/pages/stats/stats"],
    ["08-history", "#/pages/history/history"],
    ["09-reminders", "#/pages/reminders/reminders"],
    ["10-backup", "#/pages/backup/backup"],
    ["11-item-form", "#/pages/item-form/item-form"],
    ["12-todo-form", "#/pages/todo-form/todo-form"],
  ];
  for (const [name, hash] of pages) {
    await page.goto(`http://localhost:5173/${hash}`, { waitUntil: "networkidle2", timeout: 30000 }).catch(() => {});
    await shot(name + ".png");
  }

  // 登出 → 管理员登录 → 控制台
  await page.goto("http://localhost:5173/#/pages/admin/login", { waitUntil: "networkidle2", timeout: 30000 }).catch(() => {});
  await page.waitForSelector("uni-input input", { timeout: 15000 }).catch(() => {});
  await new Promise((r) => setTimeout(r, 1200));
  await typeInto(0, "admin");
  await typeInto(1, "admin123");
  await page.evaluate(() => {
    const b = [...document.querySelectorAll("uni-button")].find((x) => x.textContent.includes("登"));
    if (b) b.click();
  });
  await new Promise((r) => setTimeout(r, 2500));
  console.log("admin after login url:", page.url());
  await shot("13-admin-dashboard.png");
  for (const [name, hash] of [
    ["14-admin-users", "#/pages/admin/users"],
    ["15-admin-categories", "#/pages/admin/categories"],
    ["16-admin-notices", "#/pages/admin/notices"],
    ["17-admin-system", "#/pages/admin/system"],
  ]) {
    await page.goto(`http://localhost:5173/${hash}`, { waitUntil: "networkidle2", timeout: 30000 }).catch(() => {});
    await shot(name + ".png");
  }

  const report = { user: U, shots, consoleErrors: errors };
  fs.writeFileSync(path.join(OUT, "m3-h5-report.json"), JSON.stringify(report, null, 2));
  console.log("console errors:", errors.length);
  errors.slice(0, 10).forEach((e) => console.log("  ERR:", e));
  await browser.close();
})();
