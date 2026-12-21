# 第 09 页 · 用什么做，为什么这么选（`09_architecture.svg`）

- 页面角色：`content`
- 对应 SVG：[`svg_output/09_architecture.svg`](../svg_output/09_architecture.svg)
- 预览图：[`preview/slide_09.png`](../preview/slide_09.png)
- 演讲备注：[`notes/09_architecture.md`](../notes/09_architecture.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=9`

## 页面提示词（user prompt）

```text
content 页：使用通用页眉页脚（见契约第三节）。
页面 09 / 14｜kicker："03 · 打算怎么做"；title："用什么做，为什么这么选"
根节点 role="content"，背景 #FAF8F3。

分区：
1) 组 id="arch-stack"，data-pptx-bounds="72 142 688 486"：
   四个横向层带，x=72，宽 688，左侧 6px 强调竖条，自上而下：
   - 客户端：y=142 h=72，<rect x="72" y="142" width="688" height="72" rx="14" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" /> + <rect x="72" y="142" width="6" height="72" fill="#8FB39A" />
     标题 x=98 y=174 font-size=17 font-weight=bold fill=#24302A："客户端 · uni-app + Vue 3 + JavaScript"（约 24 字符×17≈360 安全）
     说明 x=98 y=200 font-size=14.5 fill=#4A5A50："H5 优先 · 微信小程序同一份源码 · 后续 Android / iOS"（约 31 字符×14.5≈410 安全）
   - 接口层：y=226 h=64，白底同款：标题 x=98 y=254 "接口层 · RESTful API + JSON + JWT"；说明 x=98 y=278 font-size=14.5 fill=#4A5A50："统一响应格式与错误码；客户端只拿登录令牌"
   - 后端（重点深色）：y=302 h=84，<rect x="72" y="302" width="688" height="84" rx="14" fill="#23382D" /> + <rect x="72" y="302" width="6" height="84" fill="#8FB39A" />
     标题 x=98 y=334 font-size=17 font-weight=bold fill=#FAF8F3："后端 · Flask 蓝图 + 服务层"
     说明 x=98 y=362 font-size=14.5 fill=#CFE0D3："业务规则 · 空间归属校验 · 状态机 · 事务"
   - 数据层：y=398 h=64，白底：标题 x=98 y=426 "数据层 · SQLAlchemy ORM → MySQL"；说明 x=98 y=450 font-size=14.5 fill=#4A5A50："15 张业务表；金额 DECIMAL(12,2)"
2) 组 id="arch-side"，data-pptx-bounds="72 474 688 118"：
   两张浅底卡并排：x=72 w=334 h=118（<rect x="72" y="474" width="334" height="118" rx="14" fill="#F2F6F1" stroke="#D8E2D9" stroke-width="1" />）；x=426 w=334 h=118 同款。
   左卡：标题 x=96 y=510 font-size=16 font-weight=bold fill=#24302A："APScheduler 提醒扫描"；说明 <text x="96" font-size="14.5" fill="#4A5A50"> 两行：第一行 y=538 "每日 02:00 全量 + 每 10 分钟增量"；tspan dy=22 "去重键防重复"
   右卡：标题 x=450 y=510 "AI 服务（后端调用）"；说明第一行 y=538 "DeepSeek API：超时重试、兜底"；dy=22 "API Key 不下发客户端"
3) 组 id="arch-note"，data-pptx-bounds="72 604 688 24"：x=72 y=622 font-size=14 fill=#65756B："边界：客户端只拿登录令牌，不接触 API Key"
4) 右组 id="tech-why"，data-pptx-bounds="784 142 424 486"：
   小标题 x=784 y=170 font-size=16 font-weight=bold fill=#3F6B52："为什么选这套"
   四条理由，每条：标题 x=784（基线 y 依次 208、282、356、430）font-size=17 font-weight=bold fill=#24302A；说明 <text x="784" font-size="14.5" fill="#4A5A50"> 两行，第一行 y=标题+24，第二行 dy=21（每行 ≤ 27 字，宽 424-8 安全）：
   1 "uni-app" / "一套 Vue 代码覆盖 H5、小程序、App，" ; "维护成本低"
   2 "Flask" / "轻量，适合快速搭起 RESTful 接口"（单行即可）；如需两行自行补 "与规范响应"
   3 "MySQL" / "表关系多、需要事务，关系型数据库" ; "合适"
   4 "DeepSeek API" / "按量付费，自然语言理解与" ; "结构化提取够用"
   每条之间不放线；四条止于约 y=474。
   下方深色小卡：<rect x="784" y="498" width="424" height="118" rx="14" fill="#23382D" />：
   标签 x=808 y=530 font-size=14 font-weight=bold fill=#8FB39A letter-spacing=1："多端顺序与开发路线"
   第一行 x=808 y=560 font-size=14.5 fill=#FAF8F3："先 H5 跑通 → 微信小程序 → Android / iOS"
   第二行 x=808 y=584 font-size=14.5 fill=#CFE0D3："需求 → 设计 → 主流程 → AI 接入 → 测试"
   （第一行约 28 字符×14.5≈400，808+400=1208 刚好贴边；改为 font-size=14 或缩短为“H5 → 微信小程序 → Android / iOS”，请用缩短版："先 H5 → 微信小程序 → Android / iOS"）
5) footer 组。不要其他元素。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 9 --force --concurrency 1 --max-tokens 32000
```
