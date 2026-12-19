# Gemini Chat · 物品页（Items）效果图提示词（GitHub 参照版 · 2026-12-19）

> 目的：给下一个重点页 **物品页** 出一张效果图作对标，回流后按真实功能审核 → 只复刻布局/层级/间距/组件形态。
> 本版针对 **「让 Gemini 先学习 GitHub 上的项目资源，再出图」** 的流程重写：提示词里直接点名仓库路径与参照文件，并内置配色 hex 兜底（读不到链接也能出对）。

## 0. 先让 Gemini 学习（可选开场，发一次即可）

仓库 `stubborn0512/project_transfer` 目前是**私有**（公开链接返回 404），所以二选一：
- **方式 A（推荐）**：把仓库临时设为 Public（Settings → General → Danger Zone → Change visibility → Public），让 Gemini 直接读链接；出图后想收回再改回 Private。
- **方式 B**：把下面 4 个文件手动上传/粘贴进对话：
  1. `source/frontend/app/src/styles/theme.scss`（配色/圆角/阴影 token）
  2. `ui-upgrade/screenshots/home-redesign/home-v10.png`（首页定稿截图，风格锚点）
  3. `ui-upgrade/screenshots/navbar-unify/items.png`（物品页当前实拍，要改进的原型）
  4. `ui-upgrade/illustrations/mockups/items-mockup-v1.png`（上一版样机，版式可沿用，瑕疵见下）

**开场白（整段复制发一条）**：

```text
请先学习我提供的这套项目设计规范，它会作为本对话后续所有页面设计的唯一视觉标准：
- GitHub 仓库：github.com/stubborn0512/project_transfer（main 分支）
- 设计 token：source/frontend/app/src/styles/theme.scss
- 首页定稿截图（风格锚点）：ui-upgrade/screenshots/home-redesign/home-v10.png
- 物品页当前实拍：ui-upgrade/screenshots/navbar-unify/items.png
- 首页 CSS：source/frontend/app/src/pages/home/home.vue
- 物品页真实代码：source/frontend/app/src/pages/items/items.vue
请记住其中的配色（页面底 #F7F5F1、卡片 #FFFFFF、主绿 #5E8068、深绿 #486653、浅绿底 #EEF2EC、墨字 #2F3A33、次字 #7A867C、暖金 #C99A5B、警示红 #C5655A）、圆角与柔和阴影、悬浮玻璃胶囊 TabBar、实心圆润图标。只回复「已学习」，不要生成图片。
```

## 1. 使用要点

1. 学完后，在**同一个对话**里**整段复制**下面第 4 节的提示词，只发这一条。
2. 比例选 **9:19.5 竖屏**（或 2:3）；提示词已声明「无手机壳、无状态栏、平铺全屏」，方便直接对照。
3. 出图后存 `items-mockup.png` 发我，我按真实功能审核并复刻。
4. 纠偏追加句：
   - 文字乱码 → `Fix all Chinese text to be crisp and correctly spelled; keep the layout identical.`
   - 偏暖发黄 → `Remove any warm/yellow color cast and vignette; use flat even lighting with page background #F7F5F1 exactly.`
   - 多出模块 → `Remove any element not listed in the prompt; keep only the listed sections.`
   - 图标又变线描 → `Use solid filled rounded icons like the homepage screenshot, not thin outline icons.`

## 2. 硬约束（已写进提示词）

- 只画**本页真实有的功能**：大标题「物品」+ 计数副标题 + 右上回收站圆按钮、搜索框+搜索按钮、分类胶囊、正常物品/回收站 tab、物品卡（封面/名/分类/位置/数量·金额·有效期/删除）、右下绿色 FAB、底部 5 项玻璃悬浮 TabBar（「物品」选中）。
- **不要**：手机壳、状态栏（时间/电量）、AI 助手横幅、公告栏、重复导航、相机透视、暖黄滤镜/暗角、真实照片、人物。
- 配色只用项目 token：页面底 `#F7F5F1`、卡 `#FFFFFF`、主绿 `#5E8068`、深绿 `#486653`、浅绿底 `#EEF2EC`、墨字 `#2F3A33`、次字 `#7A867C`、暖金 `#C99A5B`、警示红 `#C5655A`。
- 真数据参照：物品「鲜牛奶、土鸡蛋、抽纸、洗洁精」，计数「共 16 件 · 4 件临期」。

## 3. 已知样机瑕疵（v1 的坑，提示词里已加约束）

| v1 样机问题 | 本版约束 |
|---|---|
| TabBar 图标被画成线描 | 明确要求「实心圆润图标，同首页截图」 |
| 第 4 张卡被 FAB 压住 | 要求「列表在 FAB 上方结束，留出底部空间」 |
| 背景偏奶油黄 | 明确 #F7F5F1，NOT cream, NOT yellow |

---

## 4. 提示词（整段复制）

```text
Read these project resources first as strict visual reference:
- GitHub repo github.com/stubborn0512/project_transfer, branch main
- Design tokens: source/frontend/app/src/styles/theme.scss
- Homepage final screenshot (style anchor): ui-upgrade/screenshots/home-redesign/home-v10.png
- Current Items page screenshot (structure to improve): ui-upgrade/screenshots/navbar-unify/items.png
- Existing mockup draft to refine: ui-upgrade/illustrations/mockups/items-mockup-v1.png
Match the design system exactly: primary sage green #5E8068, deep green #486653, pale sage #EEF2EC, page background #F7F5F1, pure white cards #FFFFFF, ink text #2F3A33, secondary text #7A867C, warm golden #C99A5B, muted danger #C5655A, soft rounded 20-24px corners, gentle diffuse shadows, solid filled rounded icons, and the floating glass capsule tab bar from the homepage. If any link cannot be read, follow the tokens written in this prompt. Now design the "物品" (Items) management screen of the same app in this exact same style.

Flat 2D mobile app UI screen, portrait 9:19.5, edge-to-edge screen fill, completely flat even lighting, no warm/yellow color cast, no vignette, no camera perspective, no phone bezel, no status bar (no clock, no battery icons), no decorative props. Simplified Chinese UI text, crisp and correctly spelled, PingFang SC / modern geometric sans-serif.

Screen background is exactly #F7F5F1 (light neutral off-white, NOT cream, NOT yellow).

LAYOUT, strictly these sections from top to bottom only:

1) Minimal custom header row: on the left a large bold title "物品" in ink #2F3A33; directly under it a small secondary line "共 16 件 · 4 件临期" in #7A867C; on the right one small white circular icon button with a soft shadow containing a grey trash-can glyph. No colored title bar, no back arrow.

2) Search row: a long white (#FFFFFF) rounded pill input field with a small grey magnifier icon and grey placeholder text "搜索名称/型号/备注/位置"; to its right a solid sage green (#5E8068) rounded pill button with white text "搜索".

3) Horizontal single-row category filter chips (show exactly five, cut off naturally at the right edge): "全部" selected as a solid sage green (#5E8068) pill with white text; then white pills with ink text and a very light border: "食品饮品", "电子产品", "家用电器", "清洁用品". Rounded full pills, 12px gaps.

4) Small status tabs row: "正常物品" in deep green #486653 with a short thick rounded underline below it (active), and "回收站" in muted grey #7A867C (inactive), left aligned. Thin hairline divider under this row.

5) A single-column list of 4 item cards, ending above the floating action button with clear bottom breathing room (no card is covered by the FAB), each card is a white #FFFFFF rounded rectangle (about 20px radius) with a very soft diffuse neutral shadow, composed of:
   - LEFT: a 64x64 rounded-square tile with pale sage background #EEF2EC holding a small soft matte clay 3D still-life icon (matching the project's /static/illustrations style: a milk carton for milk, an egg for eggs, a tissue pack for tissues, a detergent bottle for detergent).
   - MIDDLE, line 1: item name in bold ink #2F3A33. Use these exact names in order: "鲜牛奶", "土鸡蛋", "抽纸", "洗洁精".
   - MIDDLE, line 2: two small rounded pills side by side: category pill with sage green #5E8068 text on pale sage #EEF2EC background ("食品饮品" / "食品饮品" / "日用品" / "清洁用品"), and location pill with grey #7A867C text on light warm grey #F4F1EA background ("冰箱冷藏室" / "冰箱冷藏室" / "客厅储物柜" / "厨房水槽下").
   - MIDDLE, line 3: small meta line in #7A867C: "数量 2 盒 · ¥39.80 · 有效期至 2026-12-20" for the first card; for the second card highlight the expiry part in warm golden #C99A5B (near-expiry emphasis); the other two cards use regular grey meta text with plausible quantity, price and date ("数量 30 个 · ¥28.50 · 有效期至 2026-12-23", "数量 12 包 · ¥36.90 · 有效期至 2027-06-30", "数量 2 瓶 · ¥24.90 · 有效期至 2027-03-15").
   - RIGHT: a small soft pill "删除" with muted danger text #C5655A on very light pink #FBEEEC background.

6) Floating action button at the lower right, above the tab bar: a round sage green #5E8068 circle with a clean white plus sign and a soft shadow.

7) Bottom floating capsule tab bar identical to the homepage anchor: a rounded glass-like white bar floating with side margins, 5 items with solid filled rounded icons and small labels "首页", "物品", "待办", "AI问答", "我的"; the "物品" item is active with a pale sage (#E0ECE0) capsule behind it and sage green icon and label; the other four are neutral grey #9AA69C. Icons must be solid filled rounded shapes (same as the homepage screenshot), never thin outlines.

Spacing rhythm: 16px outer margins, 12px between cards, 16px between sections, generous breathing room, calm and orderly. All cards and pills perfectly aligned on the same column grid. Icons solid, filled, rounded, consistent weight.

Strictly avoid: anything not listed above; extra banners; announcement bar; AI assistant banner; second navigation bar; duplicate tab bars; photos; people; leaves or props outside the 64px icon tiles; gradients other than the subtle glass tab bar; glossy highlights; heavy shadows; perspective tilt; mockup device frames; watermarks; garbled or English-only text; warm sepia or yellow filter; cream beige background; dark green full-width title bar; thin outline icon style.

Generate exactly one image, portrait 9:19.5. Do not output any explanatory text.
```
