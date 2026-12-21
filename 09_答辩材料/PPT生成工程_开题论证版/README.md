# 家庭生活助手 · 开题答辩 PPT 生成工程（DeepSeek 逐页提示词）

本科毕业设计《基于 uni-app 的家庭生活助手系统设计实现》**开题答辩 PPT** 的完整生成记录：
每一页的提示词、DeepSeek 生成的 SVG 源文件、演讲备注、导出的原生可编辑 PPTX，以及逐页预览图。

- 成品：[`deck/答辩PPT_开题论证版_DeepSeek生成.pptx`](deck/答辩PPT_开题论证版_DeepSeek生成.pptx)（14 页，16:9，带演讲备注）
- 生成模型：`deepseek-v4-pro`（DeepSeek API）
- 工作流：手写逐页提示词 → DeepSeek 输出 SVG → 本地校验/重试 → [ppt-master](https://github.com/hugohe3/ppt-master) 质检并导出 PPTX → PowerPoint 渲染逐页目检

> 叙事定位：开题阶段讲清「为什么值得做、打算怎么做」，不提前放运行截图；已跑通的原型只作为可行性依据一句话带过。

---

## 预览

| 01 封面 | 02 汇报路线 | 03 日常小麻烦 | 04 怎么确认值得做 |
| --- | --- | --- | --- |
| ![01](preview/slide_01.png) | ![02](preview/slide_02.png) | ![03](preview/slide_03.png) | ![04](preview/slide_04.png) |
| **05 现有办法为什么不够** | **06 需求取舍** | **07 要做成什么样的助手** | **08 一条线走完** |
| ![05](preview/slide_05.png) | ![06](preview/slide_06.png) | ![07](preview/slide_07.png) | ![08](preview/slide_08.png) |
| **09 技术选型** | **10 关键处理机制** | **11 15 张表与 ER** | **12 可行性与风险** |
| ![09](preview/slide_09.png) | ![10](preview/slide_10.png) | ![11](preview/slide_11.png) | ![12](preview/slide_12.png) |
| **13 计划与预期成果** | **14 结束页** | | |
| ![13](preview/slide_13.png) | ![14](preview/slide_14.png) | | |

---

## 仓库结构

```text
.
├─ deck/                     导出的原生可编辑 PPTX（14 页，含逐页备注）
├─ prompts/                  ★ 每页提示词（从 deck_spec.py 自动导出，方便直接阅读）
│  ├─ 00_系统提示词与SVG契约.md
│  └─ 01_cover.md … 14_ending.md
├─ src/
│  ├─ deck_spec.py           ★ 提示词源文件：SYSTEM_RULES + 14 页 PAGES
│  └─ generate.py            调 DeepSeek 生成 SVG：自动校验、截断/质检重试
├─ prompt_assets/
│  └─ gold_example.svg       塞进系统提示词的 few-shot 合格样例
├─ svg_output/               模型产出并经质检的 14 页 SVG 源
├─ notes/                    逐页演讲备注（口语稿）
├─ preview/                  PowerPoint 渲染的逐页 PNG（1280×720）
├─ docs/
│  ├─ 答辩PPT_DeepSeek生成说明与提示词.md
│  └─ 答辩PPT重新规划_开题论证版.md    内容底稿（14 页结构、上屏文案、讲稿、调研缺口）
├─ agent_logs/               模型每次原始输出与重试摘要（含截断、lint 失败记录）
├─ validation/               SVG 质检与 PPTX 交付检查报告
└─ tools/export_prompts.py   把 deck_spec.py 的提示词导出为 prompts/*.md
```

## 14 页对应关系

| 页 | 文件 | 页面标题 | 提示词 | SVG | 预览 |
| --- | --- | --- | --- | --- | --- |
| 01 | `01_cover` | 封面 | [prompt](prompts/01_cover.md) | [svg](svg_output/01_cover.svg) | [png](preview/slide_01.png) |
| 02 | `02_toc` | 汇报路线 | [prompt](prompts/02_toc.md) | [svg](svg_output/02_toc.svg) | [png](preview/slide_02.png) |
| 03 | `03_background` | 一个普通家庭的日常小麻烦 | [prompt](prompts/03_background.md) | [svg](svg_output/03_background.svg) | [png](preview/slide_03.png) |
| 04 | `04_research` | 这件事，我是怎么确认值得做的 | [prompt](prompts/04_research.md) | [svg](svg_output/04_research.svg) | [png](preview/slide_04.png) |
| 05 | `05_alternatives` | 现有办法为什么不够，我们面向谁 | [prompt](prompts/05_alternatives.md) | [svg](svg_output/05_alternatives.svg) | [png](preview/slide_05.png) |
| 06 | `06_scope` | 想做的多，不等于都该现在做 | [prompt](prompts/06_scope.md) | [svg](svg_output/06_scope.svg) | [png](preview/slide_06.png) |
| 07 | `07_goals` | 要做成一个什么样的助手 | [prompt](prompts/07_goals.md) | [svg](svg_output/07_goals.svg) | [png](preview/slide_07.png) |
| 08 | `08_flow_scenarios` | 从买回来到月底对账，一条线走完 | [prompt](prompts/08_flow_scenarios.md) | [svg](svg_output/08_flow_scenarios.svg) | [png](preview/slide_08.png) |
| 09 | `09_architecture` | 用什么做，为什么这么选 | [prompt](prompts/09_architecture.md) | [svg](svg_output/09_architecture.svg) | [png](preview/slide_09.png) |
| 10 | `10_key_tech` | 关键技术与核心处理机制 | [prompt](prompts/10_key_tech.md) | [svg](svg_output/10_key_tech.svg) | [png](preview/slide_10.png) |
| 11 | `11_database` | 15 张表，核心是一个空间装下所有东西 | [prompt](prompts/11_database.md) | [svg](svg_output/11_database.svg) | [png](preview/slide_11.png) |
| 12 | `12_feasibility` | 能不能做成，值在哪 | [prompt](prompts/12_feasibility.md) | [svg](svg_output/12_feasibility.svg) | [png](preview/slide_12.png) |
| 13 | `13_plan` | 后面怎么安排：计划与预期成果 | [prompt](prompts/13_plan.md) | [svg](svg_output/13_plan.svg) | [png](preview/slide_13.png) |
| 14 | `14_ending` | 结束页 | [prompt](prompts/14_ending.md) | [svg](svg_output/14_ending.svg) | [png](preview/slide_14.png) |

---

## 提示词是怎么设计的（三层）

**第一层 · 系统提示词把审美写成硬规格**（[`prompts/00_系统提示词与SVG契约.md`](prompts/00_系统提示词与SVG契约.md)）

DeepSeek 写 SVG 常见的三类问题是乱改配色、文字越界、写出 PPT 解析不了的语法。所以系统提示词不给"高级大气"这类形容词，只给可核对的约束：

- 配色白名单：奶白底 `#FAF8F3`、白卡 `#FFFFFF`、浅绿 `#F2F6F1`、深墨绿 `#23382D / #2F4A3C`、正文 `#24302A / #4A5A50 / #65756B`、松绿强调 `#3F6B52`，并规定"文字与背景对比度不够就换深一档的绿"；
- 版式坐标：画布 1280×720，统一页眉（kicker `y=54, 14px`、标题 `y=98, 32px`）与页脚（线 `y=662`、文字 `y=688`、页码 `NN / 14`），正文区 `y=140–632`，左右边距 72；
- 字号下限 14，字体只用 `Microsoft YaHei`，卡片圆角与描边统一；
- SVG 语法契约：`viewBox`、第一个子元素必须是背景 rect、所有可见元素放进带唯一 `id` 与 `data-pptx-bounds` 的顶层 `<g>`、禁止 `<style>/class/filter/gradient/mask/opacity`、多行文字用同一个 `<text>` + `<tspan>`；
- 文末附"输出前逐条默检"清单（字号、对比度、逐行字宽公式、转义、bounds）。

**第二层 · few-shot 样例**

把一页已通过质检的 SVG（[`prompt_assets/gold_example.svg`](prompt_assets/gold_example.svg)）整份附在系统提示词后面，并注明"只用来示范契约写法、配色与质感，不要照抄它的版式与内容"。只给规则时模型容易写出"语法对但很平"的页面；给一份合格样例后，卡片、留白、层级很快对齐。

**第三层 · 逐页提示词写成施工图**

[`src/deck_spec.py`](src/deck_spec.py) 里每页的 `prompt` 不是一句"帮我画一页"，而是：

- 标题、kicker、这一页的主张句；
- 每个区块的组 `id`、`data-pptx-bounds`、坐标、字号、颜色、框宽；
- 文案精确到字，并按"14px 中文 ≈ 14px/字、英文 ≈ 0.58×字号"提前算好行宽，防止溢框；
- 结构特殊页单独写画法：第 11 页 ER 图的框、连线端点、`1—1 / 1—N` 标注位置；第 13 页 7 个时间节点沿 `y=196` 等距分布；第 12 页底部"创新点"五列深色带。

**自动闸门**

`src/generate.py` 拿到模型输出后剥掉代码围栏、截取 `<svg>…</svg>`，再跑 `basic_lint`：XML 可解析、viewBox、页角色、`lang`、字体、背景 rect 在首位、顶层 g 有 id 与 bounds、无禁用特性、id 唯一、字号 ≥14、无占位符残留。不通过就把"错在哪几条"回传重试（默认 3 次）；`finish_reason == length` 时追加提示"输出被截断，请精简装饰元素"。每次原始输出与重试摘要写入 `agent_logs/`。

---

## 复现 / 改一页

```bash
git clone https://github.com/stubborn0512/family-assistant-defense-ppt.git
cd family-assistant-defense-ppt

export DEEPSEEK_API_KEY=sk-...      # 或复制 .env.example 为 .env 后填入；也可 --env-file 指定
python tools/export_prompts.py      # 可选：改完 deck_spec.py 后刷新 prompts/*.md

# 只重生成第 11 页（ER 图这类元素多的页：并发 1、放大 max-tokens）
python src/generate.py --pages 11 --force --concurrency 1 --max-tokens 32000
```

SVG 质检与导出依赖 [ppt-master](https://github.com/hugohe3/ppt-master)（MIT）。把本仓库的 `svg_output/`、`notes/total.md` 放入一个 ppt-master Quick Generate 项目后：

```bash
python skills/ppt-master/scripts/compact_svg_styles.py <project>/svg_output --inplace
python skills/ppt-master/scripts/svg_quality_checker.py <project> --quick-generate --canonical-authoring --stage final --receipt json
python skills/ppt-master/scripts/svg_to_pptx.py <project> --quick-generate --no-animations
python skills/ppt-master/scripts/pptx_delivery_check.py <project>/exports/<最新>.pptx --json
```

## 实测记录（如实）

| 项目 | 结果 |
| --- | --- |
| 模型与耗时 | `deepseek-v4-pro`，单页约 40–190 秒；14 页由脚本并发 3 分批生成 |
| 截断重试 | 第 11 页（ER 图）连续 3 次 `finish_reason=length`，单独 `--pages 11 --force --concurrency 1 --max-tokens 32000` 一次通过 |
| 质检修复 | 第 02 页标题字号 36→28 解决 bounds 越界；第 11 页 header bounds 高 78→92；第 02 页编号对比度改 `#3F6B52`；第 13 页 timeline 组 bounds 左扩到 58 |
| 最终 SVG 质检 | 14/14 通过，**0 错误**；保留 4 条非阻断 `paragraph-like` 样式警告（封面标题、目录面板、表名列、结束页小字） |
| 导出与交付检查 | `POSTFLIGHT passed-with-warnings`；`pptx_delivery_check` blocking=0、warning=0 |
| 人工修正（非模型一次成） | 第 11 页：ER 图白色底卡盖住连线 → 把背景 rect 移到 `db-er` 组首；底部四框加宽到 148、文字 14px 居中；分类框加宽到 172。第 09 页：选型理由措辞改为"轻量，适合快速搭起 RESTful 接口""表关系多、需要事务，关系型数据库更合适" |
| 渲染目检 | PowerPoint COM 逐页导出 1280×720 PNG，14 页逐页查看（重点 01/07/09/11/12/13） |

## 提示词经验小结

1. **先锁死再生成**：页数、比例、配色、模式（Quick Generate 无模板）一次定好，不要边生成边改；改主意就整页重跑。
2. **给规格，不给形容词**："简洁大气"没有信息量，"正文字号 14–18、卡片圆角 14、区块间距 20"才能落地。
3. **让模型做排版而不是创作**：页面内容由 `docs/答辩PPT重新规划_开题论证版.md` 定稿，模型只负责把定稿变成合规画面，不让它顺手补内容，避免编数据。
4. **模型不锁，流程兜底**：质检、规范化、人工目检留在流程里，换模型只改 `--model` 与密钥。
5. **复杂图页单独加预算**：ER 图、时间轴这类元素多的页，调大 `max-tokens`、并发降到 1，比全套统一参数更稳。

## 说明与边界

- 本仓库是个人毕业设计的答辩材料与提示词记录，不是 ppt-master 官方项目；ppt-master 本身见其原仓库。
- 封面与讲稿中含真实姓名、学校、班级信息，仓库默认设为 **Private**；如需公开请自行在仓库 Settings 中修改可见性，或先脱敏。
- 这是开题阶段的论证版：调研以文献阅读、现有方案对比、场景走查为主，**问卷 / 访谈 / 竞品实测尚未完成**，文档中已标注为待补，答辩时不要口述为已完成。
- 已跑通的原型（隔离 MySQL 库全链路测试）只作为可行性依据引用，未在本 PPT 中展示运行截图。
