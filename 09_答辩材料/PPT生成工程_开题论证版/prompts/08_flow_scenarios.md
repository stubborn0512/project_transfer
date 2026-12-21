# 第 08 页 · 从买回来到月底对账，一条线走完（`08_flow_scenarios.svg`）

- 页面角色：`content`
- 对应 SVG：[`svg_output/08_flow_scenarios.svg`](../svg_output/08_flow_scenarios.svg)
- 预览图：[`preview/slide_08.png`](../preview/slide_08.png)
- 演讲备注：[`notes/08_flow_scenarios.md`](../notes/08_flow_scenarios.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=8`

## 页面提示词（user prompt）

```text
content 页：使用通用页眉页脚（见契约第三节）。
页面 08 / 14｜kicker："03 · 打算怎么做"；title："从买回来到月底对账，一条线走完"
根节点 role="content"，背景 #FAF8F3。

分区：
1) 组 id="main-flow"，data-pptx-bounds="72 136 1136 100"：
   六个横向流程节点，节点宽 170、高 52、y=152；x 依次 = 72、265、458、651、844、1037（间隔 23，节点间空隙 23 放小箭头）。
   节点 <rect x=".." y="152" width="170" height="52" rx="12" fill=... />：第 1、3、5 个白底 stroke #D8E2D9；第 2、4、6 个浅绿 #F2F6F1 不描边。
   节点文字居中：x=节点x+85，y=184，font-size=15，fill=#24302A，font-weight="bold"（节点文字 ≤8 字）。
   六个节点：注册 / 登录｜建家庭空间｜物品 / 待办｜提醒扫描｜提醒中心｜历史 / 统计
   相邻节点之间画小箭头：<line x1="节点右+4" y1="178" x2="下一节点x-8" y2="178" stroke="#3F6B52" stroke-width="1.8" /> 和 <polygon points=".." /> 小三角（如 points="下一节点x-8,178 下一节点x-16,173 下一节点x-16,183"）。
   流程下方小注（组内）x=72 y=228 font-size=14 fill=#65756B："随时可问 AI、可导出备份；每一步都围绕同一个家庭空间"
2) 组 id="scenario-cards"，data-pptx-bounds="72 252 1136 376"：
   三张白卡：x=72、456、840，宽 368，y=252，高 376，<rect ... rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />。
   每卡结构：
   - 场景编号 x=卡x+28 y=292 font-size=14 font-weight=bold fill=#3F6B52 letter-spacing=1："场景 01"（依次 02、03）
   - 标题 x=卡x+28 y=334 font-size=20 font-weight=bold fill=#24302A
   - 四个要点：每个要点前有一个小绿点 <circle cx="卡x+34" cy="y-5" r="3" fill="#8FB39A"/>；文字 x=卡x+48，font-size=15，fill=#4A5A50；每行 ≤ 21 字（21×15=315，卡内宽 368-48-24=296 → 实际 ≤ 19 字！请按 ≤ 18 字/行控制，需要时用 tspan 换行）
   - 底部一个浅绿标签底 <rect x="卡x+28" y="卡y+298" width="280" height="34" rx="10" fill="#E8F0E9" />，标签文字 x=卡x+42 y="卡y+320" font-size=14 font-weight=bold fill=#3F6B52
   （每个要点 y 基线：卡1 y=376 起，行距 30：376、406、436、466；需要两行的要点在此基础上占两行，自行顺延，确保最后一个要点底 ≤ 卡y+286，再把 tag 放卡y+300 起）
   卡1（x=72）标题 "一句话记药"；要点：
     "说：布洛芬两盒，放客厅药箱，" / "明年 3 月过期"（同一 text 两行 tspan，第一行 y=376，第二行 dy=24）
     "系统先出一张待确认表单"
     "核对无误点确认，才真正入库"
     "临近过期自动进提醒"
     标签："解析不写库 · 确认才入库"
   卡2（x=456）标题 "换滤芯的待办"；要点：
     "建一条带截止时间的待办"
     "到期由提醒任务扫出来"
     "做完点完成：记时间、留历史"（14 字×15=210 安全）
     "关联提醒自动取消"
     标签："完成即留痕"
   卡3（x=840）标题 "月底对账与问答"；要点：
     "统计页看分类支出、待办完成率"
     "问 AI：牛奶还有几盒、放哪了"
     "只根据我的数据回答，并给来源"
     "一键导出备份"
     标签："按自然月对账 · 数据可带走"
3) footer 组。不要其他元素。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 8 --force --concurrency 1 --max-tokens 32000
```
