// 首页贴近预览图重做 - 专项浏览器验证
const puppeteer = require("puppeteer-core");
const fs = require("fs");
const path = require("path");

const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const OUT = path.resolve(__dirname, "../../../../ui-upgrade/screenshots/home-redesign");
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

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const login = await apiLogin("testuser1", "123456");
  const data = (login && login.data) || {};
  const token = data.access_token;
  const user = data.user;
  console.log("login code:", login && login.code, "token?", !!token);

  const browser = await puppeteer.launch({
    executablePath: CHROME,
    headless: "new",
    args: ["--window-size=430,932", "--disable-features=Translate"],
    defaultViewport: { width: 430, height: 932 },
  });

  const page = await browser.newPage();
  const errors = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => errors.push("PAGEERROR: " + String(e).slice(0, 200)));

  await page.evaluateOnNewDocument((token, user) => {
    localStorage.setItem("access_token", token || "");
    localStorage.setItem("user_info", JSON.stringify(user || {}));
  }, token, user);

  await page.goto(`${BASE}/#/pages/home/home`, { waitUntil: "networkidle2", timeout: 30000 });
  await new Promise((r) => setTimeout(r, 1500));

  const result = await page.evaluate(() => {
    const q = (s) => document.querySelector(s);
    const qa = (s) => Array.from(document.querySelectorAll(s));
    const hero = q(".hero");
    const caps = qa(".hero-caps .cap").map((e) => e.textContent.trim());
    const cats = qa(".cat-item").map((e) => ({
      label: (e.querySelector(".cat-label") || {}).textContent,
      img: (e.querySelector(".cat-img") || {}).src,
    }));
    const tabbar = q(".cust-tabbar");
    const pills = qa(".ct-pill").map((e) => e.className);
    const activePill = q(".ct-pill.active");
    const avatar = q(".avatar");
    const broken = qa("img").filter((img) => img.complete && img.naturalWidth === 0).map((img) => img.src);
    return {
      heroTitle: hero ? (hero.querySelector(".hero-title") || {}).innerText : null,
      heroBg: hero ? getComputedStyle(hero).backgroundImage : null,
      caps,
      catCount: cats.length,
      cats,
      tabbarExists: !!tabbar,
      pillCount: pills.length,
      activePill: activePill ? activePill.textContent.trim() : null,
      activeBg: activePill ? getComputedStyle(activePill).backgroundColor : null,
      avatarSrc: avatar ? avatar.src : null,
      searchPh: q(".search-ph") ? q(".search-ph").textContent.trim() : null,
      aiBanner: q(".ai-banner") ? q(".ai-title").textContent.trim() : null,
      broken,
      bodyText: (document.body.innerText || "").slice(0, 500),
    };
  });

  await page.screenshot({ path: path.join(OUT, "home-viewport.png"), fullPage: false });
  console.log(JSON.stringify(result, null, 2));
  console.log("console errors:", errors.length, errors);
  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
