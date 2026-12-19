# Gemini Chat · 物品页（Items）效果图提示词

> 目的：为下一个重点页 **物品页** 生成一张「效果图」作为对标，产出后我按真实功能审核 → 只复刻可行部分（布局 / 层级 / 间距 / 组件形态）。
> 前置：与首页同一套用法 —— 在**同一个 Gemini 对话**里发（上下文里有项目 + 首页定稿参考图）。

## 使用要点

1. 同一对话（已分享项目、已看过首页定稿图）里，**整段复制**下面这个提示词，只发这一条。
2. 比例选 **9:19.5 竖屏**（或 2:3）；提示词已声明"无手机壳、无状态栏、平铺全屏"，方便我直接对照。
3. 出图后发我，存 `items-mockup.png` 即可。
4. 如果：文字乱码 → 追加 `Fix all Chinese text to be crisp and correctly spelled; keep the layout identical.`；整体又偏暖发黄 → 追加 `Remove any warm/yellow color cast and vignette; use flat even lighting with page background #F7F5F1 exactly.`；多出没要的模块 → 追加 `Remove any element not listed in the prompt; keep only the listed sections.`

## 硬约束（写进提示词里了，别让 AI 自由发挥）

- 只画**本页真实有的功能**：标题计数、搜索、分类胶囊、正常物品/回收站 tab、物品卡（图/名/分类/位置/数量金额有效期/删除）、绿色 FAB、底部 5 项玻璃 TabBar（「物品」选中）。
- **不要出现**：手机壳、状态栏（时间/电量）、AI 助手横幅、公告栏、底部重复导航、相机透视、暖黄滤镜/暗角、真实照片、人物。
- 配色只用项目 token：页面底 `#F7F5F1`、卡 `#FFFFFF`、主绿 `#5E8068`、深绿 `#486653`、浅绿底 `#EEF2EC`、墨字 `#2F3A33`、次要字 `#7A867C`、暖金 `#C99A5B`、警示红 `#C5655A`。

---

## 提示词（整段复制）

```text
Using the project I shared in this chat as visual reference — match its design system in src/styles/theme.scss (primary sage green #5E8068, deep green #486653, pale sage #EEF2EC, warm off-white page background #F7F5F1, pure white cards #FFFFFF, ink text #2F3A33, secondary text #7A867C, warm golden #C99A5B, muted danger #C5655A, soft rounded 24–32rpx corners, gentle diffuse shadows) and the final homepage mockup I shared in this chat as the style anchor (same rounded cards, floating glass capsule tab bar, soft matte clay 3D icons on pale sage tiles). Now design the "物品" (Items) management screen of the same app in this exact same style.

Flat 2D mobile app UI screen, portrait 9:19.5, edge-to-edge screen fill, completely flat even lighting, no warm/yellow color cast, no vignette, no camera perspective, no phone bezel, no status bar (no clock, no battery icons), no drop-decor props. Simplified Chinese UI text, crisp and correctly spelled, PingFang SC / modern geometric sans-serif.

Screen background is exactly #F7F5F1 (light neutral warm-white, NOT cream, NOT yellow).

LAYOUT, strictly these sections from top to bottom only:

1) Minimal header row: on the left a large bold title "物品" in ink #2F3A33; directly under it a small secondary line "共 16 件 · 4 件临期" in #7A867C; on the right one small white circular icon button containing a thin trash-can glyph. No colored title bar.

2) Search row: a long white (#FFFFFF) rounded pill input field with a small magnifier icon and grey placeholder text "搜索名称/型号/备注/位置"; to its right a solid sage green (#5E8068) rounded pill button with white text "搜索".

3) Horizontal single-row category filter chips (show exactly five, cut off naturally at the right edge): "全部" selected as a solid sage green (#5E8068) pill with white text; then white pills with ink text and a very light border: "食品饮品", "电子产品", "家用电器", "清洁用品". Rounded full pills, 12px gaps.

4) Small status tabs row: "正常物品" in deep green #486653 with a short thick rounded underline below it (active), and "回收站" in muted grey #7A867C (inactive), left aligned. Thin hairline divider under this row.

5) A single-column list of 4 item cards (the 4th card partially visible at the bottom), each card is a white #FFFFFF rounded rectangle (about 20px radius) with a very soft diffuse neutral shadow, composed of:
   - LEFT: a 64x64 rounded-square tile with pale sage background #EEF2EC holding a small soft matte clay 3D still-life icon (e.g. a milk carton for milk, an egg, a tissue pack, a detergent bottle), consistent with the soft matte clay 3D illustration style of the homepage banner and category icons.
   - MIDDLE, line 1: item name in bold ink #2F3A33. Use these exact names in order: "鲜牛奶", "土鸡蛋", "抽纸", "洗洁精".
   - MIDDLE, line 2: two small rounded pills side by side — category pill with sage green #5E8068 text on pale sage #EEF2EC background ("食品饮品" / "食品饮品" / "日用品" / "清洁用品"), and location pill with grey #7A867C text on light warm grey #F4F1EA background ("冰箱冷藏室" / "冰箱冷藏室" / "客厅储物柜" / "厨房水槽下").
   - MIDDLE, line 3: small meta line: "数量 2 盒 · ¥39.80 · 有效期至 2026-12-20" for the first card; for the second card make the expiry part warm golden #C99A5B (near-expiry emphasis); other cards use regular grey #7A867C meta text with their own plausible quantity, price and date.
   - RIGHT: a small soft pill "删除" with muted danger text #C5655A on very light pink #FBEEEC background.

6) Floating action button at the lower right, above the tab bar: a round sage green #5E8068 circle with a clean white plus sign and a soft shadow.

7) Bottom floating capsule tab bar (same as the homepage anchor): a rounded glass-like white bar floating with side margins, 5 items with solid rounded filled icons and small labels "首页", "物品", "待办", "AI问答", "我的"; the "物品" item is active with a pale sage (#E0ECE0) capsule behind it and sage green icon and label; the other four are neutral grey #9AA69C.

Spacing rhythm: 16px outer margins, 12px between cards, 16px between sections, generous breathing room, calm and orderly. All cards and pills perfectly aligned on the same column grid. Icons crisp and consistent stroke weight.

Strictly avoid: anything not listed above; extra banners; announcement bar; AI assistant banner; second navigation bar; duplicate tab bars; photos; people; leaves or props outside the 64px clay icon tiles; gradients other than the subtle glass tab bar; glossy highlights; heavy shadows; perspective tilt; mockup device frames; watermarks; garbled or English-only text; warm sepia or yellow filter; cream beige background; dark green full-width title bar.

Generate exactly one image, portrait 9:19.5. Do not output any explanatory text.
```
