# 第 01 页 · 封面（`01_cover.svg`）

- 页面角色：`cover`
- 对应 SVG：[`svg_output/01_cover.svg`](../svg_output/01_cover.svg)
- 预览图：[`preview/slide_01.png`](../preview/slide_01.png)
- 演讲备注：[`notes/01_cover.md`](../notes/01_cover.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=1`

## 页面提示词（user prompt）

```text
页面 01 / 14｜封面（自定义版式，不使用通用页眉页脚，不要放 footer）
根节点 data-pptx-page-role="cover"，背景整页 #23382D。

分区（严格按坐标）：
1) 组 id="cover-geo"，data-pptx-bounds="820 20 440 660"：右侧抽象几何——两个同心圆：<circle cx="1120" cy="300" r="250" fill="#2A4336"/> 和 <circle cx="1120" cy="300" r="178" fill="#304C3D"/>；可再加一个细圆环：<circle cx="1120" cy="300" r="306" fill="none" stroke="#3D5B4B" stroke-width="1.5"/>。不要压到左侧文字（文字最右不超过 x=800）。
2) 组 id="cover-brand"，data-pptx-bounds="72 86 720 70"：
   <rect x="72" y="92" width="46" height="4" fill="#8FB39A" />
   文字 x=72 y=136 font-size=16 fill=#CFE0D3 letter-spacing=2："郑州经贸学院 · 大数据与人工智能学院"
3) 组 id="cover-title"，data-pptx-bounds="72 196 760 300"：三行大标题，每行单独 <text>，font-size=52 font-weight="bold" fill="#FAF8F3"：
   x=72 y=246："基于 uni-app 的"
   x=72 y=322："家庭生活助手系统"
   x=72 y=398："设计实现"
   组内再放一行副标题：x=72 y=452 font-size=22 fill=#D9E6DC："本科毕业设计（论文）开题答辩"
4) 组 id="cover-rule"，data-pptx-bounds="72 474 560 24"：
   <line x1="72" y1="486" x2="620" y2="486" stroke="#4E6C59" stroke-width="2" />
5) 组 id="cover-meta"，data-pptx-bounds="72 512 740 170"：三行信息，标签 font-size=15 fill=#A9C1B1，值 font-size=18 fill=#FAF8F3 font-weight="bold"：
   第一行 y=544：标签 x=72 "答辩人"，值 x=150 "徐果"；标签 x=300 "指导教师"，值 x=390 "李志强"
   第二行 y=588：标签 x=72 "专业班级"，值 x=150 "计算机科学与技术 ZB 计科 257 班"
   第三行 y=632：标签 x=72 "答辩时间"，值 x=150 "2026 年 12 月"
   （第二行值长度约 19 字符×18≈342，x=150 → 492，安全）
不要添加任何截图、图标、校徽、拼音。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 1 --force --concurrency 1 --max-tokens 32000
```
