# 第 06 页 · 想做的多，不等于都该现在做（`06_scope.svg`）

- 页面角色：`content`
- 对应 SVG：[`svg_output/06_scope.svg`](../svg_output/06_scope.svg)
- 预览图：[`preview/slide_06.png`](../preview/slide_06.png)
- 演讲备注：[`notes/06_scope.md`](../notes/06_scope.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=6`

## 页面提示词（user prompt）

```text
content 页：使用通用页眉页脚（见契约第三节）。
页面 06 / 14｜kicker："02 · 我们做什么"；title："想做的多，不等于都该现在做"
根节点 role="content"，背景 #FAF8F3。

分区：
1) 组 id="scope-top"，data-pptx-bounds="72 138 1136 112"：
   - 左卡 <rect x="72" y="142" width="360" height="96" rx="14" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />：
     小标签 x=96 y=170 font-size=14 font-weight=bold fill=#3F6B52："我的原始需求清单"；两行正文 15px #24302A：x=96 y=198 "8 条：物品、待办、提醒、历史、统计、"；tspan x=96 dy=24 "AI 问答、AI 录入、备份恢复"
   - 箭头：<line x1="444" y1="190" x2="516" y2="190" stroke="#3F6B52" stroke-width="2" /> + <polygon points="516,190 502,182 502,198" fill="#3F6B52" />
   - 中卡 <rect x="532" y="142" width="360" height="96" rx="14" fill="#23382D" />：
     小标签 x=556 y=170 font-size=14 font-weight=bold fill=#8FB39A："整理后"；大字 x=556 y=202 font-size=26 font-weight=bold fill=#FAF8F3："12 个功能域"；右侧小字 x=556 y=226 font-size=14 fill=#CFE0D3："用户端 9 个 + 管理端 3 个"
   - 右侧说明（无框）：x=924 y=184 font-size=15 fill=#24302A："补充了账户登录、管理员端等 4 项"（17 字×15=255，924+255=1179 安全）；x=924 y=210 font-size=14 fill=#65756B："取舍共 12 项，写进需求决策表"
2) 组 id="tradeoffs"，data-pptx-bounds="72 262 1136 360"：五行取舍，每行白卡高 62、间隔 10：
   行 y = 262、334、406、478、550（每个卡 <rect x="72" y="行y" width="1136" height="62" rx="12" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />）
   每行内容：编号 x=96 y=行y+38 font-size=14 font-weight=bold fill=#3F6B52（"01"…"05"）；取舍标题 x=140 y=行y+38 font-size=17 font-weight=bold fill=#24302A；理由 x=486 y=行y+38 font-size=15 fill=#4A5A50；
   01："只做单人家庭空间，不做成员共享"｜"先把一个人的闭环做扎实，协作与权限复杂度高"
   02："AI 录入分两阶段：草稿确认后入库"｜"宁可多点一下，也不让模型写错数据"
   03："提醒只做站内，不接短信与推送"｜"毕设周期内能落地、能验收"
   04："导入默认跳过冲突，覆盖要显式确认"｜"防止误操作把已有数据覆盖"
   05："耗材作为物品属性，不单独做子系统"｜"够用、不膨胀，把精力留给主流程"
   （标题最长 17 字×17=289，140+289=429<486 安全；理由最长 22 字×15=330，486+330=816 安全）
   最后一行底 y=612，footer 在 660，安全。
3) footer 组。不要其他元素。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 6 --force --concurrency 1 --max-tokens 32000
```
