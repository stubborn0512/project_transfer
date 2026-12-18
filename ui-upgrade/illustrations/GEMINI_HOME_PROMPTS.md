# Gemini Chat · 主页素材提示词（依赖项目上下文 · 严格版）

> 配套：`HOME_PREVIEW_ASSETS.md`（元素拆解、为什么需要这 7 张）
> 目标：把 AI 生成的首页效果图尽量还原，补齐效果图里"项目没有对应素材"的 7 张图。

## 前提：项目已在 Gemini 上下文里

你已把项目发给 Gemini，它能参照项目的 `src/styles/theme.scss`（配色）和 `src/static/illustrations/`（24 张风格C插画）。**利用这个上下文**：提示词已经显式要求它参照项目风格，让生成结果和项目现有视觉一致。

## 使用要点（4 条）

1. **在同一个对话里逐张发，不要新开对话**。上下文里有项目，新开会丢失参照；每张单独发一条消息即可。
2. **比例**：横幅选 `16:9`，分类图标选 `1:1`（Gemini 里设好比例再生成，或让它按提示里的比例出）。
3. 若 Gemini 回复带了说明文字，忽略文字直接存图即可；若**图里出现文字/水印**，追加一句 `Remove all text and watermark, keep only the illustration.` 让它重出。
4. 若某张风格跑偏（不像项目），追加一句 `Match the art style of the project's existing illustrations and theme.scss colors more closely.` 让它往项目靠。

生成后按下面文件名保存，打包 `style-c-home-extra/` 发我。

## 提示词里的上下文引用（已写进每张，不用单独发）

每张开头都有这句：
> `Using the project I shared in this chat as visual reference — match its theme colors in src/styles/theme.scss and the soft matte clay 3D still-life style of the existing illustrations in src/static/illustrations/.`

这样 Gemini 会主动去对齐项目的配色和插画风格，而不是凭它自己的默认审美发挥。

---

## A1 · `home-banner-scene.png` · 16:9 横幅

```text
Using the project I shared in this chat as visual reference — match its theme colors in src/styles/theme.scss (primary sage green #5E8068, deep green #486653, light sage #7FA088, pale sage #EEF2EC, warm off-white #F7F5F1, warm golden #C99A5B) and the soft matte clay 3D still-life style of the existing illustrations in src/static/illustrations/.

Wide 16:9 banner illustration for the homepage header of a home-life management app, warm off-white background #F7F5F1. On the RIGHT 55% of the frame, a small group of low-saturation matte 3D clay still-life objects: a light natural-wood low bookshelf holding a few books, a terracotta pot with a small green plant, a vintage round wall clock, a ceramic kettle, and a small storage box. Soft matte clay texture with gentle natural shadows, softly 3D with rounded shapes, thin edges and no highlights. The LEFT 45% of the frame must be completely empty blank space with no objects and no text, reserved for overlay title text. Style: soft matte clay / frosted miniature, rounded forms, diffused soft natural light, low-saturation Morandi palette, calm and clean home-living mood. Color palette strictly limited to: sage green #5E8068, deep green #486653, light sage #7FA088, pale sage #EEF2EC, warm off-white #F7F5F1, warm golden #C99A5B, and natural light wood beige. Strictly no text, no letters, no numbers, no logo, no watermark, no phone frame, no people, no cartoon faces, no harsh highlights, no mirror reflection, no complex texture, no photorealistic photo, no clutter. High detail, crisp edges, high resolution. Generate exactly one image in 16:9 landscape. Do not output any explanatory text.
```

---

## A2 · `cat-kitchen.png` · 1:1

```text
Using the project I shared in this chat as visual reference — match its theme colors in src/styles/theme.scss and the soft matte clay 3D still-life style of the existing illustrations in src/static/illustrations/.

1:1 square category icon for a home-life management app, pure solid white background #FFFFFF. A single light-colored ceramic lidded stew pot (casserole) centered, warm off-white ceramic, a round knob on the lid, two small side handles, soft matte clay 3D texture with gentle natural shadow, rounded shapes, soft diffused light, low-saturation Morandi palette. Color palette strictly limited to: sage green #5E8068, light sage #7FA088, warm off-white #F7F5F1, warm golden #C99A5B, and natural light wood beige. The subject centered and large, with about 12% blank margin on all four sides, fully visible and not cropped. Style: soft matte clay 3D, gently shaded, not photorealistic, no harsh highlights, no glossy reflection. Strictly no text, no letters, no numbers, no logo, no watermark, no phone frame, no flame, no people, no faces, no photo. High detail, crisp edges, high resolution. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

---

## A3 · `cat-clothing.png` · 1:1

```text
Using the project I shared in this chat as visual reference — match its theme colors in src/styles/theme.scss and the soft matte clay 3D still-life style of the existing illustrations in src/static/illustrations/.

1:1 square category icon for a home-life management app, pure solid white background #FFFFFF. A single neatly folded khaki shirt centered, with a folded collar and two buttons, soft matte clay fabric texture with gentle natural shadow, rounded shapes, soft diffused light, low-saturation Morandi palette. Color palette strictly limited to: warm golden #C99A5B, sage green #5E8068, light sage #7FA088, warm off-white #F7F5F1, and natural light wood beige. The subject centered and large, with about 12% blank margin on all four sides, fully visible and not cropped. Style: soft matte clay 3D, gently shaded, not photorealistic, no harsh highlights. Strictly no text, no letters, no numbers, no logo, no watermark, no phone frame, no hanger, no people, no faces, no photo. High detail, crisp edges, high resolution. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

---

## A4 · `cat-medicine.png` · 1:1

```text
Using the project I shared in this chat as visual reference — match its theme colors in src/styles/theme.scss and the soft matte clay 3D still-life style of the existing illustrations in src/static/illustrations/.

1:1 square category icon for a home-life management app, pure solid white background #FFFFFF. A single cream-white first-aid medicine box, rounded rectangular body, a handle on top, a sage-green cross symbol centered on the front, soft matte clay 3D texture with gentle natural shadow, rounded shapes, soft diffused light, low-saturation Morandi palette. Color palette strictly limited to: sage green #5E8068, light sage #7FA088, warm off-white #F7F5F1, and warm golden #C99A5B. The subject centered and large, with about 12% blank margin on all four sides, fully visible and not cropped. Style: soft matte clay 3D, gently shaded, not photorealistic, no harsh highlights, no glossy reflection. Strictly no text, no letters, no numbers, no logo, no watermark, no phone frame, no scattered pills, no needles, no blood, no people, no faces, no photo. High detail, crisp edges, high resolution. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

---

## A5 · `cat-tools.png` · 1:1

```text
Using the project I shared in this chat as visual reference — match its theme colors in src/styles/theme.scss and the soft matte clay 3D still-life style of the existing illustrations in src/static/illustrations/.

1:1 square category icon for a home-life management app, pure solid white background #FFFFFF. A single set of a wrench and a screwdriver crossed in an X shape centered; the wrench is matte silver-grey, the screwdriver has a sage-green handle, the metal parts are softly matte with no strong reflections; soft matte clay 3D texture and gentle natural shadow, rounded shapes, soft diffused light, low-saturation Morandi palette. Color palette strictly limited to: sage green #5E8068, light sage #7FA088, warm off-white #F7F5F1, and matte light grey. The subject centered and large, with about 12% blank margin on all four sides, fully visible and not cropped. Style: soft matte clay 3D, gently shaded, not photorealistic, no harsh highlights. Strictly no text, no letters, no numbers, no logo, no watermark, no phone frame, no drill, no sparks, no people, no faces, no mirror reflection, no photo. High detail, crisp edges, high resolution. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

---

## A6 · `cat-documents.png` · 1:1

```text
Using the project I shared in this chat as visual reference — match its theme colors in src/styles/theme.scss and the soft matte clay 3D still-life style of the existing illustrations in src/static/illustrations/.

1:1 square category icon for a home-life management app, pure solid white background #FFFFFF. A single brown leather folder / archive pouch with rounded corners centered, standing slightly upright, with a simple blank label frame on the front (no text), soft matte clay 3D texture with gentle natural shadow, rounded shapes, soft diffused light, low-saturation Morandi palette. Color palette strictly limited to: natural light wood brown, warm golden #C99A5B, sage green #5E8068, light sage #7FA088, and warm off-white #F7F5F1. The subject centered and large, with about 12% blank margin on all four sides, fully visible and not cropped. Style: soft matte clay 3D, gently shaded, not photorealistic, no harsh highlights. Strictly no text, no letters, no numbers, no logo, no watermark, no phone frame, no paper text, no people, no faces, no photo. High detail, crisp edges, high resolution. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

---

## A7 · `cat-food.png` · 1:1

```text
Using the project I shared in this chat as visual reference — match its theme colors in src/styles/theme.scss and the soft matte clay 3D still-life style of the existing illustrations in src/static/illustrations/.

1:1 square category icon for a home-life management app, pure solid white background #FFFFFF. A single lidded frosted-glass storage jar centered, holding a small amount of pale-yellow grain inside, with a light natural-wood lid, soft matte clay and frosted-glass texture with gentle natural shadow, rounded shapes, soft diffused light, low-saturation Morandi palette. Color palette strictly limited to: sage green #5E8068, light sage #7FA088, warm off-white #F7F5F1, warm golden #C99A5B, and natural light wood beige. The subject centered and large, with about 12% blank margin on all four sides, fully visible and not cropped. Style: soft matte clay 3D, gently shaded, not photorealistic, no harsh highlights, no mirror reflection. Strictly no text, no letters, no numbers, no logo, no watermark, no phone frame, no brand label, no people, no faces, no photo. High detail, crisp edges, high resolution. Generate exactly one image in 1:1 square. Do not output any explanatory text.
```

---

## A8（可选）· `ai-helper-bubble.png` · 1:1

> 这一张优先级低，可先不做。AI 横幅用现有素材 + CSS 也能实现。

```text
Using the project I shared in this chat as visual reference — match its theme colors in src/styles/theme.scss and the soft matte clay 3D still-life style of the existing illustrations in src/static/illustrations/.

1:1 square decorative icon for a home-life management app, transparent background. A single sage-green rounded speech bubble centered, with a simple white four-point sparkle symbol inside, and a tiny light-green check dot at the bottom-right corner of the bubble, soft matte clay 3D texture with gentle natural shadow, rounded shapes, soft diffused light, low-saturation Morandi palette. Color palette strictly limited to: sage green #5E8068, deep green #486653, light sage #7FA088, and warm off-white #F7F5F1. The subject centered and complete, not cropped. Style: soft matte clay 3D, gently shaded, not photorealistic, no harsh highlights. Strictly no text, no letters, no numbers, no logo, no watermark, no phone frame, no people, no faces, no photo. High detail, crisp edges, high resolution. Generate exactly one image in 1:1 square with transparent background. Do not output any explanatory text.
```

---

## 保存命名对照

| 提示词 | 文件名 | 比例 | 备注 |
|---|---|---|---|
| A1 | `home-banner-scene.png` | 16:9 | 首页大横幅 |
| A2 | `cat-kitchen.png` | 1:1 | 厨房用品 |
| A3 | `cat-clothing.png` | 1:1 | 衣服服饰 |
| A4 | `cat-medicine.png` | 1:1 | 医药急救 |
| A5 | `cat-tools.png` | 1:1 | 五金工具 |
| A6 | `cat-documents.png` | 1:1 | 证件档案 |
| A7 | `cat-food.png` | 1:1 | 食品干货 |
| A8 | `ai-helper-bubble.png` | 1:1 | 可选，透明背景 |

打包结构（发我后我直接替换接入）：

```
style-c-home-extra/
├── home-banner-scene.png
├── cat-kitchen.png
├── cat-clothing.png
├── cat-medicine.png
├── cat-tools.png
├── cat-documents.png
└── cat-food.png
```
