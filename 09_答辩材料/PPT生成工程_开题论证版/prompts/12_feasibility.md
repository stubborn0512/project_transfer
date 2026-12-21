# 第 12 页 · 能不能做成，值在哪（`12_feasibility.svg`）

- 页面角色：`content`
- 对应 SVG：[`svg_output/12_feasibility.svg`](../svg_output/12_feasibility.svg)
- 预览图：[`preview/slide_12.png`](../preview/slide_12.png)
- 演讲备注：[`notes/12_feasibility.md`](../notes/12_feasibility.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=12`

## 页面提示词（user prompt）

```text
content 页：使用通用页眉页脚（见契约第三节）。
页面 12 / 14｜kicker："04 · 能不能做成"；title："能不能做成，值在哪"
根节点 role="content"，背景 #FAF8F3。

分区：
1) 组 id="feasibility"，data-pptx-bounds="72 138 520 324"：
   白卡 <rect x="72" y="138" width="520" height="324" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   小标题 x=96 y=172 font-size=16 font-weight=bold fill=#3F6B52："可行性：四条都过得去"
   四条，每条：小绿点 <circle cx="102" cy="y-5" r="3" fill="#8FB39A"/>；标题+破折号行 x=118 y=208、266、324、382，font-size=16 fill=#24302A（整行一个 text，含“技术可行 — 技术栈成熟，原型已在隔离库跑通 208 项测试”这种合并写法，太长会溢出；改为两行结构：）
   每条只用一个 <text x="118" font-size="15" fill="#4A5A50">，其中开头加粗词用单独的 tspan 不可以（tspan 限制）→ 改为两个 text：标题 x=118 y=y0 font-size=16 font-weight="bold" fill="#24302A"；说明 x=118 y=y0+22 font-size=14.5 fill="#4A5A50"。
   y0 依次 208、266、324、382（说明底 404，卡底 462，安全）：
   1 标题 "技术可行"；说明 "技术栈成熟；原型已在隔离库跑通 208 项测试"
   2 标题 "经济可行"；说明 "框架开源、接口按量计费，不用买专用硬件"
   3 标题 "操作可行"；说明 "手机就能用，说一句话就能录入"
   4 标题 "时间可行"；说明 "分阶段开发，每一阶段都能单独验收"
2) 组 id="risks"，data-pptx-bounds="608 138 600 324"：
   白卡 <rect x="608" y="138" width="600" height="324" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   小标题 x=632 y=172 font-size=16 font-weight=bold fill="#3F6B52"："主要风险与对策"
   表头 <rect x="632" y="186" width="552" height="34" rx="8" fill="#F2F6F1" />；表头文字 x=648 y=208 "风险"、x=862 y=208 "对策"，font-size=14 font-weight=bold fill=#3F6B52
   五行，行高 40，起始基线 y=246、286、326、366、406；每行两列文字：风险 x=648 font-size=14.5 fill=#24302A；对策 x=862 font-size=14.5 fill=#4A5A50；行底细线 x=632..1184，y=行基线+11（最后一行不画）。
   1 风险 "AI 接口超时或不稳"｜对策 "超时重试 + 兜底回复，不写库"
   2 "多端表现不一致"｜"H5 先跑通，微信小程序差异单独适配"
   3 "数据串户或误删"｜"空间 ID 服务端推导 + 对象校验 + 备份事务"
   4 "需求越做越大"｜"12 项范围决策提前锁死"
   5 "缺一手用户调研"｜"后续补小样本访谈与可用性测试"
   （对策最长 22 字×14.5=319，862+319=1181<1184 安全）
3) 组 id="innovation"，data-pptx-bounds="72 474 1136 154"：
   <rect x="72" y="474" width="1136" height="154" rx="16" fill="#23382D" />
   标题 x=100 y=506 font-size=15 font-weight=bold fill=#8FB39A letter-spacing=1："创新点：应用集成与工程机制（不宣称算法创新）"
   五列，列宽 200，起点 x=100、320、540、760、980；每列：
   编号 x=列x y=534 font-size=14 font-weight=bold fill=#8FB39A；小标题 x=列x y=560 font-size=16 font-weight=bold fill=#FAF8F3；说明 <text x="列x" font-size="14" fill="#CFE0D3"> 两行 tspan：第一行 y=584，第二行 dy=20；每行 ≤ 13 字（13×14=182<200 安全）：
   1 编号 "01"，标题 "一体化闭环"；说明 "物品、待办、提醒、统计" / "与 AI 放进一个空间"
   2 标题 "私有数据受控问答"；说明 "白名单、条数上限、" / "来源校验与越权拒答"
   3 标题 "两阶段可信录入"；说明 "解析只出草稿，" / "确认后才写库"
   4 标题 "细粒度数据隔离"；说明 "单空间 + 对象级校验" / "+ 令牌失效"
   5 标题 "备份事务与单源多端"；说明 "ID 映射、单事务回滚；" / "一套代码多端"
   （标题最长 9 字×16=144<200 安全）
4) footer 组。不要其他元素。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 12 --force --concurrency 1 --max-tokens 32000
```
