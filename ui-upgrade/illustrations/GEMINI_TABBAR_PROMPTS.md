# Gemini Chat · TabBar 图标提示词（10 个 = 5 图标 × 灰/绿两态）

> 目标：替换当前手绘线性 TabBar 图标（`src/static/tabbar/`，81×81 细线风格），改成参考图那种**实心圆润**风格。
> 配套说明：`GEMINI_HOME_PROMPTS.md`（首页 7 张素材，已用过、流程相同）。

> **执行记录（2026-12-19）**：本批图标已生成并接入。
> - 生图通道：`G:/work_buddy/temp/gen_image.py`（`https://image.a-j.app/v1/images/generations`，模型 `gpt-image-2.6-sunburst`）；
>   该网关 `/v1/models` 只有 `gpt-image-*`，探测 `gemini-2.5-flash-image` 等 5 个 Gemini 名均返回「不支持的图片模型」，故实际用的是 gpt-image-2.6-sunburst。
> - 提示词：按 AI 图像提示词工程师方法论重写为纯文本自主版（主体/风格/几何/构图/技术/负向），存于 `G:/work_buddy/temp/tabbar_prompts.json`；
>   只生成灰态 5 张，绿态由 `#9AA69C → #5E8068` 精确调色生成（形状 100% 一致）。
> - 落盘处理：纯白底→透明（按覆盖率保留抗锯齿）、裁到字形、等比归一到 173px（192×192 画布，字形占 90%）、统一 RGB 为精确主题色，替换 `src/static/tabbar/` 同名 10 个文件。

## 规格

| 项 | 值 |
|---|---|
| 数量 | 5 个图标 × 2 态 = 10 张（**推荐只生成 5 张灰的**，见下） |
| 尺寸 | 1:1 正方形，输出 1024 或 2048 都行（我会缩到 512×512） |
| 背景 | 纯白 `#FFFFFF`（我来去掉白底转透明，不要透明底、不要灰底） |
| 风格 | 扁平实心（solid/filled）、圆角、**单色**，无描边、无渐变、无阴影、无 3D |
| 未选中色 | 灰绿灰 `#9AA69C` |
| 选中色 | 主色鼠尾草绿 `#5E8068` |

5 个图标对应 5 个 tab：**首页（房子）/ 物品（档案盒）/ 待办（勾选日历）/ AI问答（双气泡）/ 我的（人像）**。

## ⚠️ 省一半工作量的建议（推荐）

**只生成 G1~G5 五张（灰色）即可**，绿色版我用脚本把 `#9AA69C` 精确换成 `#5E8068` —— 形状 100% 一致、颜色严格等于主题色，不会出现 AI 两次出图形状有细微差别的问题。H1~H5 的绿色提示词也写在下面，你嫌麻烦可以完全跳过它们。

## 使用要点

1. 在**同一个对话**里逐张发（上下文里有项目和参考图）；每张单独发一条消息，别一次贴多条。
2. 比例选 **1:1**。
3. 如果 Gemini 在图里加了文字/水印，追加一句：`Remove all text and watermark, keep only the icon.`
4. 如果形状走样（变成线框/立体/带底框），追加一句：`Redo it as a flat solid filled single-color glyph on pure white, no outline, no shadow.`
5. 保存时按下面「文件名」列命名，放进 `style-c-tabbar/` 目录，打包发我。

---

## 一、必做 · 未选中态（灰 `#9AA69C`）

### G1 · `home-grey.png`

```text
Using the project I shared in this chat as reference — match the solid filled rounded style of the bottom tab bar icons in the reference screenshot and the theme colors in src/styles/theme.scss.

A single flat 2D mobile app tab-bar icon: a solid filled house. A rounded triangular roof with slightly overhanging eaves sitting on a rounded-corner rectangular body, with a small rounded-arch door cut out in white at the bottom center. Solid single flat color #9AA69C (muted warm grey-green) on a pure solid white background #FFFFFF. Fully filled glyph, rounded corners, no outline stroke, no gradient, no shadow, no texture, no 3D. The icon is centered and occupies about 76% of the canvas with an equal blank margin on all four sides, fully visible and not cropped, optically balanced with a medium-bold filled icon weight like a modern iOS tab bar glyph.

Strictly no text, no letters, no numbers, no label, no background shape or button, no rounded-square tile, no circle background, no badge, no drop shadow, no gradient, no outline-only line art, no second color, no watermark, no logo, no phone frame, no photo, no 3D render. High resolution and crisp edges. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

### G2 · `box-grey.png`

```text
Using the project I shared in this chat as reference — match the solid filled rounded style of the bottom tab bar icons in the reference screenshot and the theme colors in src/styles/theme.scss.

A single flat 2D mobile app tab-bar icon: a solid filled storage box (archive box). A wide rounded lid band across the top, separated by a thin white gap from a rounded-corner rectangular body, with a small rounded handle slot cut out in white at the center of the lid. Solid single flat color #9AA69C (muted warm grey-green) on a pure solid white background #FFFFFF. Fully filled glyph, rounded corners, no outline stroke, no gradient, no shadow, no texture, no 3D. The icon is centered and occupies about 76% of the canvas with an equal blank margin on all four sides, fully visible and not cropped, optically balanced with a medium-bold filled icon weight like a modern iOS tab bar glyph.

Strictly no text, no letters, no numbers, no label, no background shape or button, no rounded-square tile, no circle background, no badge, no drop shadow, no gradient, no outline-only line art, no second color, no watermark, no logo, no phone frame, no photo, no 3D render. High resolution and crisp edges. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

### G3 · `calendar-check-grey.png`

```text
Using the project I shared in this chat as reference — match the solid filled rounded style of the bottom tab bar icons in the reference screenshot and the theme colors in src/styles/theme.scss.

A single flat 2D mobile app tab-bar icon: a solid filled task card / clipboard. A rounded-corner rectangle with a small rounded tab notch at the top center (like a clipboard clip or calendar binding), and a bold check mark cut out in white in the middle of the body. Solid single flat color #9AA69C (muted warm grey-green) on a pure solid white background #FFFFFF. Fully filled glyph, rounded corners, no outline stroke, no gradient, no shadow, no texture, no 3D. The icon is centered and occupies about 76% of the canvas with an equal blank margin on all four sides, fully visible and not cropped, optically balanced with a medium-bold filled icon weight like a modern iOS tab bar glyph.

Strictly no text, no letters, no numbers, no label, no background shape or button, no rounded-square tile, no circle background, no badge, no drop shadow, no gradient, no outline-only line art, no second color, no watermark, no logo, no phone frame, no photo, no 3D render. High resolution and crisp edges. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

### G4 · `chat-grey.png`

```text
Using the project I shared in this chat as reference — match the solid filled rounded style of the bottom tab bar icons in the reference screenshot and the theme colors in src/styles/theme.scss.

A single flat 2D mobile app tab-bar icon: two overlapping speech bubbles. A larger rounded speech bubble in front with a short tail at the bottom right, and a smaller speech bubble tucked behind it on the upper right; the front bubble has a bold question mark cut out in white in its center. Solid single flat color #9AA69C (muted warm grey-green) on a pure solid white background #FFFFFF. Fully filled glyph, rounded corners, no outline stroke, no gradient, no shadow, no texture, no 3D. The icon is centered and occupies about 76% of the canvas with an equal blank margin on all four sides, fully visible and not cropped, optically balanced with a medium-bold filled icon weight like a modern iOS tab bar glyph.

Strictly no text, no letters, no numbers, no label, no background shape or button, no rounded-square tile, no circle background, no badge, no drop shadow, no gradient, no outline-only line art, no second color, no watermark, no logo, no phone frame, no photo, no 3D render. High resolution and crisp edges. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

### G5 · `user-grey.png`

```text
Using the project I shared in this chat as reference — match the solid filled rounded style of the bottom tab bar icons in the reference screenshot and the theme colors in src/styles/theme.scss.

A single flat 2D mobile app tab-bar icon: a solid filled person silhouette. A round head above a rounded shoulders-and-torso shape with a soft curved top and flat rounded bottom, the head and torso separated by a thin white gap. Solid single flat color #9AA69C (muted warm grey-green) on a pure solid white background #FFFFFF. Fully filled glyph, rounded corners, no outline stroke, no gradient, no shadow, no texture, no 3D. The icon is centered and occupies about 76% of the canvas with an equal blank margin on all four sides, fully visible and not cropped, optically balanced with a medium-bold filled icon weight like a modern iOS tab bar glyph.

Strictly no text, no letters, no numbers, no label, no background shape or button, no rounded-square tile, no circle background, no badge, no drop shadow, no gradient, no outline-only line art, no second color, no watermark, no logo, no phone frame, no photo, no 3D render. High resolution and crisp edges. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

---

## 二、可选 · 选中态（绿 `#5E8068`）

> **推荐跳过这一节**：G1~G5 到位后我直接调色生成绿版（形状完全一致）。只有你觉得调色版的形状/粗细不合意、想让 AI 单独出绿色版时，才用下面的提示词。

### H1 · `home-primary.png`

```text
Using the project I shared in this chat as reference — match the solid filled rounded style of the bottom tab bar icons in the reference screenshot and the theme colors in src/styles/theme.scss.

A single flat 2D mobile app tab-bar icon: a solid filled house. A rounded triangular roof with slightly overhanging eaves sitting on a rounded-corner rectangular body, with a small rounded-arch door cut out in white at the bottom center. Solid single flat color #5E8068 (sage green) on a pure solid white background #FFFFFF. Fully filled glyph, rounded corners, no outline stroke, no gradient, no shadow, no texture, no 3D. The icon is centered and occupies about 76% of the canvas with an equal blank margin on all four sides, fully visible and not cropped, optically balanced with a medium-bold filled icon weight like a modern iOS tab bar glyph.

Strictly no text, no letters, no numbers, no label, no background shape or button, no rounded-square tile, no circle background, no badge, no drop shadow, no gradient, no outline-only line art, no second color, no watermark, no logo, no phone frame, no photo, no 3D render. High resolution and crisp edges. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

### H2 · `box-primary.png`

```text
Using the project I shared in this chat as reference — match the solid filled rounded style of the bottom tab bar icons in the reference screenshot and the theme colors in src/styles/theme.scss.

A single flat 2D mobile app tab-bar icon: a solid filled storage box (archive box). A wide rounded lid band across the top, separated by a thin white gap from a rounded-corner rectangular body, with a small rounded handle slot cut out in white at the center of the lid. Solid single flat color #5E8068 (sage green) on a pure solid white background #FFFFFF. Fully filled glyph, rounded corners, no outline stroke, no gradient, no shadow, no texture, no 3D. The icon is centered and occupies about 76% of the canvas with an equal blank margin on all four sides, fully visible and not cropped, optically balanced with a medium-bold filled icon weight like a modern iOS tab bar glyph.

Strictly no text, no letters, no numbers, no label, no background shape or button, no rounded-square tile, no circle background, no badge, no drop shadow, no gradient, no outline-only line art, no second color, no watermark, no logo, no phone frame, no photo, no 3D render. High resolution and crisp edges. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

### H3 · `calendar-check-primary.png`

```text
Using the project I shared in this chat as reference — match the solid filled rounded style of the bottom tab bar icons in the reference screenshot and the theme colors in src/styles/theme.scss.

A single flat 2D mobile app tab-bar icon: a solid filled task card / clipboard. A rounded-corner rectangle with a small rounded tab notch at the top center (like a clipboard clip or calendar binding), and a bold check mark cut out in white in the middle of the body. Solid single flat color #5E8068 (sage green) on a pure solid white background #FFFFFF. Fully filled glyph, rounded corners, no outline stroke, no gradient, no shadow, no texture, no 3D. The icon is centered and occupies about 76% of the canvas with an equal blank margin on all four sides, fully visible and not cropped, optically balanced with a medium-bold filled icon weight like a modern iOS tab bar glyph.

Strictly no text, no letters, no numbers, no label, no background shape or button, no rounded-square tile, no circle background, no badge, no drop shadow, no gradient, no outline-only line art, no second color, no watermark, no logo, no phone frame, no photo, no 3D render. High resolution and crisp edges. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

### H4 · `chat-primary.png`

```text
Using the project I shared in this chat as reference — match the solid filled rounded style of the bottom tab bar icons in the reference screenshot and the theme colors in src/styles/theme.scss.

A single flat 2D mobile app tab-bar icon: two overlapping speech bubbles. A larger rounded speech bubble in front with a short tail at the bottom right, and a smaller speech bubble tucked behind it on the upper right; the front bubble has a bold question mark cut out in white in its center. Solid single flat color #5E8068 (sage green) on a pure solid white background #FFFFFF. Fully filled glyph, rounded corners, no outline stroke, no gradient, no shadow, no texture, no 3D. The icon is centered and occupies about 76% of the canvas with an equal blank margin on all four sides, fully visible and not cropped, optically balanced with a medium-bold filled icon weight like a modern iOS tab bar glyph.

Strictly no text, no letters, no numbers, no label, no background shape or button, no rounded-square tile, no circle background, no badge, no drop shadow, no gradient, no outline-only line art, no second color, no watermark, no logo, no phone frame, no photo, no 3D render. High resolution and crisp edges. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

### H5 · `user-primary.png`

```text
Using the project I shared in this chat as reference — match the solid filled rounded style of the bottom tab bar icons in the reference screenshot and the theme colors in src/styles/theme.scss.

A single flat 2D mobile app tab-bar icon: a solid filled person silhouette. A round head above a rounded shoulders-and-torso shape with a soft curved top and flat rounded bottom, the head and torso separated by a thin white gap. Solid single flat color #5E8068 (sage green) on a pure solid white background #FFFFFF. Fully filled glyph, rounded corners, no outline stroke, no gradient, no shadow, no texture, no 3D. The icon is centered and occupies about 76% of the canvas with an equal blank margin on all four sides, fully visible and not cropped, optically balanced with a medium-bold filled icon weight like a modern iOS tab bar glyph.

Strictly no text, no letters, no numbers, no label, no background shape or button, no rounded-square tile, no circle background, no badge, no drop shadow, no gradient, no outline-only line art, no second color, no watermark, no logo, no phone frame, no photo, no 3D render. High resolution and crisp edges. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

---

## 保存与打包

生成后把图片放进 `style-c-tabbar/`，文件名照下面来（我会去白底→透明、缩到 512×512、替换 `src/static/tabbar/` 同名文件）：

| 提示词 | 文件名 | 对应 tab |
|---|---|---|
| G1 / H1 | `home-grey.png` / `home-primary.png` | 首页 |
| G2 / H2 | `box-grey.png` / `box-primary.png` | 物品 |
| G3 / H3 | `calendar-check-grey.png` / `calendar-check-primary.png` | 待办 |
| G4 / H4 | `chat-grey.png` / `chat-primary.png` | AI问答 |
| G5 / H5 | `user-grey.png` / `user-primary.png` | 我的 |

```
style-c-tabbar/
├── home-grey.png   (G1)        ├── home-primary.png   (H1，可省)
├── box-grey.png    (G2)        ├── box-primary.png    (H2，可省)
├── calendar-check-grey.png (G3) ├── calendar-check-primary.png (H3，可省)
├── chat-grey.png   (G4)        ├── chat-primary.png   (H4，可省)
└── user-grey.png   (G5)        └── user-primary.png   (H5，可省)
```

## 我拿到后做的四件事

1. 白底→透明、缩 512×512，替换 `static/tabbar/` 同名文件（旧文件名不动，页面零改动引用）
2. 绿色版按 `#9AA69C → #5E8068` 精确调色（如果只给了灰的 5 张）
3. TabBar 动效：滑动胶囊 indicator（`translateX` 缓动）+ 图标淡入/微缩放 + 按压反馈
4. 修掉遮挡问题（FAB / AI 输入栏 / 各页底部安全间距统一到 TabBar 高度）+ 首页压缩到接近一屏
