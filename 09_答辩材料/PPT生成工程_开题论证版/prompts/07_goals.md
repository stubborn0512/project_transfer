# 第 07 页 · 要做成一个什么样的助手（`07_goals.svg`）

- 页面角色：`content`
- 对应 SVG：[`svg_output/07_goals.svg`](../svg_output/07_goals.svg)
- 预览图：[`preview/slide_07.png`](../preview/slide_07.png)
- 演讲备注：[`notes/07_goals.md`](../notes/07_goals.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=7`

## 页面提示词（user prompt）

```text
content 页：使用通用页眉页脚（见契约第三节）。
页面 07 / 14（重点页）｜kicker："02 · 我们做什么"；title："要做成一个什么样的助手"
根节点 role="content"，背景 #FAF8F3。
右上角加 top-note 组：data-pptx-bounds="800 38 408 24"，文字 x=1208 y=54 font-size=14 fill=#65756B text-anchor="end"："规模参考：15 张表 · 50+ 接口 · 20 个核心页面"

分区：
1) 组 id="goal-banner"，data-pptx-bounds="72 132 1136 82"：
   <rect x="72" y="132" width="1136" height="82" rx="16" fill="#23382D" />
   小标签 x=100 y=162 font-size=14 font-weight=bold fill=#8FB39A letter-spacing=1.5："总体目标"
   目标句 x=100 y=196 font-size=20 font-weight=bold fill=#FAF8F3："面向普通家庭的家庭生活助手：东西记得住，到期会提醒，想问能答，月底能看。"
   （38 字×20=760，100+760=860<1180 安全）
2) 组 id="user-domains"，data-pptx-bounds="72 228 736 236"：
   白卡 <rect x="72" y="228" width="736" height="236" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   小标题 x=96 y=262 font-size=16 font-weight=bold fill=#3F6B52："用户端 · 9 个功能域"
   九个浅底胶囊：3 列 × 3 行，宽 218、高 44、横向起点 x=96、326、556（列间距 12），纵向 y=278、332、386；每个 <rect x=".." y=".." width="218" height="44" rx="10" fill="#F2F6F1" />，文字在胶囊中心：x=列x+109，y=行y+28，font-size=16 fill=#24302A text-anchor="middle"。
   排列：
   第一行：账户注册登录｜家庭物品管理｜日常待办管理
   第二行：生活提醒管理｜历史记录管理｜数据统计分析
   第三行：AI 智能问答｜AI 辅助录入｜数据备份恢复
   （9 个短标签最长 6 字×16=96<218 安全；最后一行底 430<464 卡底）
3) 组 id="admin-domains"，data-pptx-bounds="828 228 380 236"：
   白卡 <rect x="828" y="228" width="380" height="236" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   小标题 x=852 y=262 font-size=16 font-weight=bold fill=#3F6B52："管理端 · 3 个功能域"
   三个胶囊，x=852 width=332 height=44，y=278、332、386，<rect ... rx="10" fill="#F2F6F1" />；文字 x=852+16=868，y=行y+28，font-size=16 fill=#24302A（左对齐）：
   "用户信息管理" / "物品分类管理" / "系统数据管理与基础信息维护"
   （最长 11 字×16=176<300 安全）
4) 组 id="key-questions"，data-pptx-bounds="72 482 1136 140"：
   三张白卡，x=72、456、840，宽 368，y=482，高 140；<rect ... rx="14" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />。
   每卡：
   - 标签 x=卡x+24 y=514 font-size=14 font-weight=bold fill=#3F6B52 letter-spacing=1："关键问题 01"（依次 02、03）
   - 标题 x=卡x+24 y=546 font-size=17 font-weight=bold fill=#24302A（单行，≤16 字）
   - 说明 <text x=卡x+24 y=574 font-size=14.5 fill=#4A5A50> 两行，第二行用 tspan x=同一 x dy=21；每行 ≤ 16 字：
   卡1 标签 "关键问题 01"；标题 "数据：物品、待办、提醒怎么联动"（15 字×17=255<320）；说明 "用空间内互相关联的数据模型，" / "而不是几个孤立功能"
   卡2 标签 "关键问题 02"；标题 "一致与隔离：多端下怎么不串数据"（15 字×17=255）；说明 "空间 ID 服务端推导，对象级校验，" / "待办状态统一流转"
   卡3 标签 "关键问题 03"；标题 "AI 接入：能查能录，但不乱来"（14 字×17=238）；说明 "问答只读并校验来源；" / "录入只出草稿，确认后才入库"
5) footer 组。不要其他元素。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 7 --force --concurrency 1 --max-tokens 32000
```
