# 第 11 页 · 15 张表，核心是一个空间装下所有东西（`11_database.svg`）

- 页面角色：`content`
- 对应 SVG：[`svg_output/11_database.svg`](../svg_output/11_database.svg)
- 预览图：[`preview/slide_11.png`](../preview/slide_11.png)
- 演讲备注：[`notes/11_database.md`](../notes/11_database.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=11`

## 页面提示词（user prompt）

```text
content 页：使用通用页眉页脚（见契约第三节）。
页面 11 / 14｜kicker："03 · 打算怎么做"；title："15 张表，核心是一个空间装下所有东西"（320 宽内：22 字×32=704，安全）
根节点 role="content"，背景 #FAF8F3。

分区：
1) 组 id="db-groups"，data-pptx-bounds="72 140 1136 132"：五列分组卡，宽 214，高 122，x=72、302、532、762、992（间隔 16），y=140，<rect ... rx="14" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />。
   每列：组名 x=卡x+16 y=168 font-size=14 font-weight=bold fill=#3F6B52；表名每行一个 <text x="卡x+16" font-size="14" fill="#4A5A50">，基线 y=196、218、240、262（最多 4 行；第 5 列只有 3 行）。
   列1 组名 "账号与空间"；表："sys_user"、"family_space"、"item_category"、"todo_category"
   列2 "物品与事务"；表："item"、"todo"
   列3 "提醒与历史"；表："reminder"、"reminder_config"、"history_record"
   列4 "AI 三表"；表："ai_chat_session"、"ai_chat_message"、"ai_capture_draft"
   列5 "系统三表"；表："announcement"、"operation_log"、"backup_record"
   （表名最长 15 字符×0.58×14≈122<182 安全）
2) 组 id="db-er"，data-pptx-bounds="72 288 640 340"：
   白卡 <rect x="72" y="288" width="640" height="340" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   标题 x=96 y=320 font-size=15 font-weight=bold fill=#3F6B52："核心关系（简化）"
   实体框（用 <rect rx="10"> + 居中 <text text-anchor="middle">，font-size=14.5 font-weight="bold"）：
   - sys_user 用户：x=292 y=340 w=184 h=44，fill #FFFFFF stroke #D8E2D9 stroke-width 1.5，文字中心 (384, 368)，fill #24302A
   - family_space 空间：x=292 y=420 w=184 h=48，fill #23382D 不描边，文字中心 (384, 450)，fill #FAF8F3
   - item_category 分类：x=88 y=422 w=156 h=44，白底描边，文字中心 (166, 450)
   - todo_category 分类：x=524 y=422 w=156 h=44，白底描边，文字中心 (602, 450)
   - 底部四个实体（白底描边，w=140 h=44，y=548）：item 物品 x=88 中心 (158,576)；todo 待办 x=244 中心 (314,576)；reminder 提醒 x=400 中心 (470,576)；history_record 历史 x=556 中心 (626,576)（四个框：88..228、244..384、400..540、556..696，间隔 16）
   关系线（stroke #3F6B52 stroke-width 1.8，先线后框以免线压文字；也可以画在框的间隙）：
   - sys_user 底 (384,384) → family_space 顶 (384,420)，1—1 标注 x=394 y=406 font-size=14 fill=#3F6B52 font-weight=bold："1—1"
   - family_space 左 (292,444) → item_category 右 (244,444)，标注 x=250 y=436 font-size=14 fill=#3F6B52："1—N"（x=250 与线重叠，改放 x=252 y=430）
   - family_space 右 (476,444) → todo_category 左 (524,444)，标注 x=486 y=430 "1—N"
   - family_space 底 (384,468) → 纵向到 y=500；在 y=500 画水平线 x=158 到 x=626；再从 y=500 分别垂直到四个底部实体顶 y=548 的 x=158、314、470、626；标注 x=394 y=492 "1—N"
   - 卡底小字 x=96 y=614 font-size=14 fill=#65756B："AI：会话 1—N 消息（按用户隔离）；分类与物品/待办 N—1"
3) 组 id="db-design"，data-pptx-bounds="736 288 472 340"：
   小标题 x=736 y=316 font-size=15 font-weight=bold fill=#3F6B52："三个设计点"
   三张卡 x=736 w=472 h=92，y=330、434、538，<rect ... rx="14" fill="#F2F6F1" />：
   卡内标题 x=760 y=卡y+34 font-size=16 font-weight=bold fill=#24302A；说明 x=760 y=卡y+62 font-size=14.5 fill=#4A5A50（单行，≤ 30 字）：
   1 "family_id 服务端推导" / "所有业务表都带空间标识，不信任前端传参"
   2 "软删除 deleted_at" / "历史记录保留追溯，数据可恢复"
   3 "金额 DECIMAL(12,2)" / "定点数，按自然月对账不丢精度"
   （卡3 底 630 贴 footer 662，安全；最后一张说明基线 600）
4) footer 组。不要其他元素。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 11 --force --concurrency 1 --max-tokens 32000
```
