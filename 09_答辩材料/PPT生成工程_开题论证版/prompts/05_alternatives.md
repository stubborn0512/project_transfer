# 第 05 页 · 现有办法为什么不够，我们面向谁（`05_alternatives.svg`）

- 页面角色：`content`
- 对应 SVG：[`svg_output/05_alternatives.svg`](../svg_output/05_alternatives.svg)
- 预览图：[`preview/slide_05.png`](../preview/slide_05.png)
- 演讲备注：[`notes/05_alternatives.md`](../notes/05_alternatives.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=5`

## 页面提示词（user prompt）

```text
content 页：使用通用页眉页脚（见契约第三节）。
页面 05 / 14｜kicker："01 · 为什么值得做"；title："现有办法为什么不够，我们面向谁"
根节点 role="content"，背景 #FAF8F3。

分区：
1) 组 id="alt-table"，data-pptx-bounds="72 142 1136 300"：四行对比表 + 表头。
   表头：<rect x="72" y="142" width="1136" height="42" rx="10" fill="#23382D" />；表头三列文字 font-size=15 font-weight=bold fill=#FAF8F3：
     x=96 y=170 "现在的办法"；x=346 y=170 "能解决"；x=676 y=170 "解决不了"（三列起始 x：72..320、320..650、650..1208）
   四个数据行，y 起点 188，每行高 62、间隔 0：行背景白/浅交替（第1、3行 #FFFFFF，第2、4行 #F2F6F1），最外框线用 <rect x="72" y="188" width="1136" height="248" rx="12" fill="none" stroke="#D8E2D9" stroke-width="1.5" /> 包住？不要用 fill=none 的复杂圆角，直接四行各自 <rect x="72" y="行y" width="1136" height="62" fill="行底" />，并在行间画细线 <line x1="72" x2="1208" y1="行底" y2="行底" stroke="#D8E2D9" stroke-width="1" />。
   每行三列文字：第一列 x=96 y=行y+38 font-size=16 font-weight=bold fill=#24302A；第二列 x=346 y=行y+38 font-size=15 fill=#24302A；第三列 x=676 y=行y+38 font-size=15 fill=#4A5A50。
   行1（y=188）："纸笔 / 手机备忘录"｜"随手记"｜"不分类、不提醒，查不到也算不清"
   行2（y=250）："待办提醒 App"｜"给事务定时提醒"｜"只管事不管物：保质期、保修、耗材不提醒"
   行3（y=312）："物品管理 App"｜"记物品、记位置"｜"缺事务、缺期限提醒，没有自然语言入口"
   行4（y=374）："智能药箱 / 冰箱等硬件"｜"自动提醒、自动识别"｜"依赖专用设备、成本高，只管单一品类"
   （第三列最宽 532px，行2文字 23 字×15=345，安全；第一列最大 12 字×16=192，安全）
2) 组 id="gap-band"，data-pptx-bounds="72 452 1136 76"：
   <rect x="72" y="452" width="1136" height="76" rx="14" fill="#23382D" />
   <text x="100" y="484" font-size="17" font-weight="bold" fill="#FAF8F3">空档：以家庭为单位，把物品 + 事务 + 期限 + 提醒 + 查询 + 统计放在一起</text>
   <text x="100" y="510" font-size="14.5" fill="#CFE0D3">手机就能用 · 说一句话就能录 · 数据留在自己的空间里</text>
   （第一行 38 字×17≈646，100+646=746，安全）
3) 组 id="target-users"，data-pptx-bounds="72 540 1136 80"：
   左侧标签：x=72 y=586 font-size=15 font-weight=bold fill=#3F6B52："面向谁"
   三张浅色卡，x 分别 156、506、856（宽 334，高 72，y=544），<rect ... rx="14" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />：
   卡内：标题 x=卡x+22 y=576 font-size=17 font-weight=bold fill=#24302A；说明 x=卡x+22 y=600 font-size=14 fill=#4A5A50
   卡1："独居青年"｜"东西不多但常忘，搬家换季容易乱"
   卡2："双职工小家庭"｜"两个人各记各的，期限和待办总漏"
   卡3："有老人小孩的家庭"｜"吃药、换耗材、保修、缴费的事多"
   （说明 17 字×14=238，卡内宽 290，安全）
4) footer 组。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 5 --force --concurrency 1 --max-tokens 32000
```
