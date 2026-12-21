# 第 14 页 · 结束页（`14_ending.svg`）

- 页面角色：`ending`
- 对应 SVG：[`svg_output/14_ending.svg`](../svg_output/14_ending.svg)
- 预览图：[`preview/slide_14.png`](../preview/slide_14.png)
- 演讲备注：[`notes/14_ending.md`](../notes/14_ending.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=14`

## 页面提示词（user prompt）

```text
页面 14 / 14｜结束页（自定义版式，不使用通用页眉页脚）
根节点 data-pptx-page-role="ending"，整页背景 #23382D。

1) 组 id="ending-geo"，data-pptx-bounds="760 30 460 660"：
   右侧同心圆装饰：<circle cx="1080" cy="330" r="250" fill="#2A4336"/>、<circle cx="1080" cy="330" r="172" fill="#304C3D"/>、<circle cx="1080" cy="330" r="304" fill="none" stroke="#3D5B4B" stroke-width="1.5" />。
2) 组 id="ending-copy"，data-pptx-bounds="72 120 700 480"：
   - <rect x="72" y="150" width="46" height="4" fill="#8FB39A" />
   - 大字：x=72 y=312 font-size=88 font-weight="bold" fill="#FAF8F3"："谢谢"
   - 细线：<line x1="72" y1="350" x2="600" y2="350" stroke="#4E6C59" stroke-width="2" />
   - 主句：x=72 y=406 font-size=26 fill=#D9E6DC："请各位老师批评指正"
   - 小字：x=72 y=470 font-size=16 fill=#A9C1B1："基于 uni-app 的家庭生活助手系统设计实现"
   - 小字：x=72 y=500 font-size=16 fill=#A9C1B1："答辩人：徐果　指导教师：李志强"
不要 footer、不要其他文字。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 14 --force --concurrency 1 --max-tokens 32000
```
