# 第 04 页 · 这件事，我是怎么确认值得做的（`04_research.svg`）

- 页面角色：`content`
- 对应 SVG：[`svg_output/04_research.svg`](../svg_output/04_research.svg)
- 预览图：[`preview/slide_04.png`](../preview/slide_04.png)
- 演讲备注：[`notes/04_research.md`](../notes/04_research.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=4`

## 页面提示词（user prompt）

```text
content 页：使用通用页眉页脚（见契约第三节）。
页面 04 / 14｜kicker："01 · 为什么值得做"；title："这件事，我是怎么确认值得做的"
根节点 role="content"，背景 #FAF8F3。

分区：
1) 左组 id="research-methods"，data-pptx-bounds="72 142 468 464"：
   白卡 <rect x="72" y="142" width="468" height="464" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   卡内小标题 x=96 y=182 font-size=16 fill=#3F6B52 font-weight=bold："调研做了三步"
   三个步骤纵向排列，每步：编号 x=96 font-size=14 fill=#3F6B52 font-weight=bold；标题 x=132 font-size=18 fill=#24302A font-weight=bold；说明用同一个 <text x="132" font-size="15" fill="#4A5A50"> 多行 tspan，每行 ≤ 22 字：
   第1步 y=232（编号基线 y=230 "01"；标题 "读文献"；说明 x=132 第一行 y=258："11 篇文献，覆盖家庭物品管理、"；tspan dy=24："uni-app 跨端开发、大模型问答"；再 dy=24："三条线"）→ 行止 306
   第2步 标题基线 y=344，编号 y=342 "02"；标题 "拆方案"；说明第一行 y=370："备忘录、待办提醒、物品管理 App、"；tspan dy=24："智能药箱 / 冰箱等硬件"
   第3步 标题基线 y=456，编号 y=454 "03"；标题 "走场景"；说明第一行 y=482："按“买回来—记下来—快到期—处理"；tspan dy=24："—再买”逐条走查，"；tspan dy=24："把需求归成功能清单"
   注意：说明文字与标题左对齐 x=132，说明第一行 y = 标题基线 + 26；该块底约 540，卡底 606，安全。
2) 右组 id="research-findings"，data-pptx-bounds="564 142 644 464"：
   先放小标题 text x=568 y=170 font-size=16 fill=#3F6B52 font-weight=bold："三个发现"
   三张白卡，x=564 width=644 height=118，y 分别为 186、320、454（间隔 16）：
   每张：<rect x="564" y=".." width="644" height="118" rx="14" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   左侧竖条 <rect x="564" y=".." width="6" height="118" rx="3" fill="#8FB39A" />（或简化为 rect x=564 y=.. width=6 height=118 fill #8FB39A，不带 rx）
   卡内第一行：编号 "发现 1" x=596 y=卡y+32 font-size=14 fill=#3F6B52 font-weight=bold；标题紧跟其后或下一行：标题 x=596 y=卡y+62 font-size=19 font-weight=bold fill=#24302A；说明同一 <text x="596" font-size="14.5" fill="#4A5A50"> 两行 tspan，第一行 y=卡y+90，第二行 dy=22：
   卡1（y=186）标题："物品和事务，本来是连着的"；说明："药→有效期→服药提醒，滤芯→耗材→更换日；" / "现有产品大多把它们分开做。"
   卡2（y=320）标题："做得智能的方案，多数靠专用硬件"；说明："智能药箱、智能冰箱依赖专用设备，" / "普通家庭不一定愿意多买一个。"
   卡3（y=454）标题："大模型问答有落地，但少碰家庭私有数据"；说明："现有研究面向公开文档；家庭数据怎么用、" / "能不能放心用，做得还少。"
3) 组 id="research-note"，data-pptx-bounds="72 622 1136 24"：
   文字 x=72 y=640 font-size=14 fill=#65756B："说明：目前以文献、方案对比和场景走查为主；问卷与访谈待补。"
4) footer 组。注意右卡最后一张底 454+118=572，note 在 640，不冲突。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 4 --force --concurrency 1 --max-tokens 32000
```
