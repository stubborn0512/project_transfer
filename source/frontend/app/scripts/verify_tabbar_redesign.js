/**
 * TabBar 改版 + 首页压缩专项验证
 * 检查：图标渲染/破图、滑动胶囊动效（采样 left 变化）、首页高度与首屏覆盖、
 *      FAB / AI输入栏是否被悬浮 TabBar 遮挡、5 个 tab 页切换后选中态正确。
 * 用法：node scripts/verify_tabbar_redesign.js
 */
const puppeteer = require("puppeteer-core");
const path = require("path");
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const API = "http://127.0.0.1:5000/api/v1";
const BASE = "http://localhost:5173";
const SHOT_DIR = path.resolve(__dirname, "../../../../ui-upgrade/screenshots/home-redesign");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  const login = await (await fetch(`${API}/auth/login`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: "testuser1", password: "123456" }),
  })).json();
  const token = login.data.access_token, user = login.data.user;
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: "new", defaultViewport: { width: 430, height: 932 } });

  const open = async (route) => {
    const page = await browser.newPage();
    const errs = [];
    page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 120)); });
    page.on("pageerror", (e) => errs.push("PAGEERR:" + String(e).slice(0, 120)));
    await page.evaluateOnNewDocument((t, u) => {
      localStorage.setItem("access_token", t || "");
      localStorage.setItem("user_info", JSON.stringify(u || {}));
    }, token, user);
    await page.goto(`${BASE}/#/${route}`, { waitUntil: "networkidle2", timeout: 30000 });
    await sleep(1100);
    return { page, errs };
  };

  // ---------- 1) 首页：高度 / 首屏 / 图标 / 胶囊 ----------
  let { page, errs } = await open("pages/home/home");
  const home = await page.evaluate(() => {
    const rect = (sel) => { const e = document.querySelector(sel); if (!e) return null; const b = e.getBoundingClientRect(); return { top: Math.round(b.top + scrollY), bottom: Math.round(b.bottom + scrollY), h: Math.round(b.height) }; };
    const bar = document.querySelector(".cust-tabbar");
    const ind = document.querySelector(".ct-indicator");
    const cs = ind ? getComputedStyle(ind) : null;
    const barImgs = Array.from(document.querySelectorAll(".cust-tabbar img"));
    const icons = { total: barImgs.length, loaded: barImgs.filter((i) => i.naturalWidth > 0).length, srcs: Array.from(new Set(barImgs.map((i) => (i.getAttribute("src") || "").split("/").pop()))) };
    const brokenImgs = Array.from(document.querySelectorAll("img")).filter((i) => i.complete && i.naturalWidth === 0).map((i) => i.src);
    return {
      vh: innerHeight,
      scrollH: document.documentElement.scrollHeight,
      notice: rect(".notice-bar"), ai: rect(".ai-banner"), tabbar: rect(".cust-tabbar"),
      indLeft: ind ? ind.getBoundingClientRect().left : null,
      indW: ind ? Math.round(ind.getBoundingClientRect().width) : null,
      indBg: cs ? cs.backgroundColor : null,
      indTransition: cs ? cs.transitionProperty + " " + cs.transitionDuration : null,
      icons, brokenImgs,
      barBottom: bar ? Math.round(innerHeight - bar.getBoundingClientRect().bottom) : null,
    };
  });
  console.log("HOME", JSON.stringify(home, null, 1));
  await page.screenshot({ path: path.join(SHOT_DIR, "home-v10.png") });

  // ---------- 2) 动效：点“物品”，按时间采样胶囊 left 是否平滑移动 ----------
  const sampleLefts = async (label, clickText) => {
    await page.evaluate((txt) => {
      const el = Array.from(document.querySelectorAll(".ct-item")).find((e) => e.textContent.includes(txt));
      if (el) el.click();
    }, clickText);
    const out = [];
    const t0 = Date.now();
    for (let k = 0; k < 16; k++) {
      const v = await page.evaluate(() => {
        const i = document.querySelector(".ct-indicator");
        return i ? Math.round(i.getBoundingClientRect().left) : null;
      });
      out.push([Date.now() - t0, v]);
      await sleep(40);
    }
    const vals = out.map((x) => x[1]).filter((x) => x !== null);
    const distinct = new Set(vals).size;
    console.log("ANIM-" + label, JSON.stringify({ hash: await page.evaluate(() => location.hash), distinct, first: vals[0], last: vals[vals.length - 1], series: vals.slice(0, 12) }));
    return distinct;
  };
  const d1 = await sampleLefts("first", "物品");
  const d2 = await sampleLefts("second", "待办");
  const d3 = await sampleLefts("revisit", "物品");
  const activeNow = await page.evaluate(() => (document.querySelector(".ct-text.active") || {}).textContent);
  console.log("ACTIVE after 3 switches:", activeNow, "distinct:", d1, d2, d3);
  console.log("HOME errs:", errs.length, errs.slice(0, 3));

  // ---------- 3) 物品页：FAB 是否被 TabBar 压住 ----------
  await sleep(700);
  const items = await page.evaluate(() => {
    const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom) }; };
    return { vh: innerHeight, fab: r(".fab"), bar: r(".cust-tabbar"), active: (document.querySelector(".ct-text.active") || {}).textContent, broken: Array.from(document.querySelectorAll("img")).filter((i) => i.complete && i.naturalWidth === 0).length };
  });
  console.log("ITEMS", JSON.stringify(items));
  await page.screenshot({ path: path.join(SHOT_DIR, "items-v10.png") });
  await page.close();

  // ---------- 4) 待办 / AI / 我的 ----------
  for (const [name, route, sel, expect] of [
    ["todos", "pages/todos/todos", ".fab", "待办"],
    ["ai", "pages/ai/ai", ".input-bar", "AI问答"],
    ["profile", "pages/profile/profile", null, "我的"],
  ]) {
    const r = await open(route);
    const info = await r.page.evaluate((selector) => {
      const rect = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom) }; };
      return {
        vh: innerHeight, target: selector ? rect(selector) : null, bar: rect(".cust-tabbar"),
        active: (document.querySelector(".ct-text.active") || {}).textContent,
        broken: Array.from(document.querySelectorAll("img")).filter((i) => i.complete && i.naturalWidth === 0).length,
      };
    }, sel);
    console.log(name.toUpperCase(), JSON.stringify(info), "expect:", expect, "errs:", r.errs.length);
    if (name === "ai" || name === "todos") await r.page.screenshot({ path: path.join(SHOT_DIR, `${name}-v10.png`) });
    await r.page.close();
  }

  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
