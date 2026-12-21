# 答辩PPT（开题论证版）DeepSeek 生成说明与提示词设计

> 生成日期：2026-12-21　｜　项目目录：`G:/work_buddy/ppt-master/projects/答辩PPT_开题论证_DeepSeek_ppt169_20261221/`
> 说明：本文件只记录“怎么用 DeepSeek 按开题论证思路把 PPT 做出来”的提示词与流程，不替代论文正文，也不改动任何调研结论。

## 1. 最终交付物

| 文件 | 说明 |
| --- | --- |
| `09_答辩材料/答辩PPT_开题论证版_DeepSeek生成.pptx` | 14 页原生可编辑 PPTX，由 DeepSeek 逐页写 SVG，再经 ppt-master 导出；每页带演讲备注 |
| `09_答辩材料/PPT预览图_开题论证版/slide_01..14.png` | PowerPoint 渲染的逐页预览图（1280×720），用于核对版式 |
| `09_答辩材料/答辩PPT重新规划_开题论证版.md` | 上屏文案、14 页结构、口语稿、待补调研事项（内容底稿） |
| `ppt-master/projects/答辩PPT_开题论证_DeepSeek_ppt169_20261221/deck_spec.py` | 逐页提示词脚本（最值钱的资产） |
| `.../generate.py` | 调用 DeepSeek API 生成 SVG + 自动校验 + 失败重试的脚本 |

质检与交付结果：SVG 质量检查 **0 错误**（4 条非阻断的 `paragraph-like` 样式警告）；PPTX 交付检查 `blocking=0, warning=0`；14 页全部经 PowerPoint 渲染目检，第 11 页 ER 图遮挡与第 9 页选型措辞已人工修正后复检。

## 2. 为什么能换成 DeepSeek

ppt-master 的 Quick Generate 模式并不锁定模型：模型只负责“按契约写出 `svg_output/NN_name.svg`”，后续的规范化、质检、转 PPTX 全部由本地脚本完成。因此，只要模型能稳定输出合规 SVG，用 DeepSeek 完全可行。

本机实测过几条线路：anyrouter、Claude Code 中继、claude-haha 均有 403/503/超时，**只有项目 `source/backend/.env` 里的 DeepSeek Key 可用**，模型选 `deepseek-v4-pro`（`deepseek-chat` 为 flash 别名）。单页耗时约 40–190 秒，第 11 页 ER 图曾因输出被截断重试 1 次（`max-tokens 32000` 后一次通过）。

## 3. 提示词怎么设计（三层结构）

**第一层：系统提示词 `SYSTEM_RULES` —— 把“审美”写成硬约束**

DeepSeek 写 SVG 最容易出三类问题：擅自改配色、越界、写出 PPT 解析不了的语法。所以系统提示词不讲“请做得高级一点”，而是直接给可执行的规格：

- 视觉变量：奶白底 `#FAF8F3`、白卡 `#FFFFFF`、浅绿块 `#F2F6F1`、主深绿 `#23382D / #2F4A3C`、正文 `#24302A / #4A5A50 / #65756B`、点缀 `#3F6B52`，并规定“文字与背景对比度不够就换深一档的绿”；
- 版式纪律：画布 1280×720、统一页眉（kicker `y=54, 14px`、标题 `y=98, 32px`）与页脚（线 `y=662`、页码 `NN / 14`），正文区 `y=140–640`，左右各留 72；
- 字号下限 14px、字体只用 `Microsoft YaHei`，不写字号 12 的“小字注释”；
- SVG 契约：`viewBox`、第一个子元素必须是背景 rect、所有可见元素放进有唯一 `id` 和 `data-pptx-bounds` 的顶层 `<g>`、禁止 `<style>/class/filter/gradient/mask/opacity`、多行文字用同一个 `<text>` 加 `<tspan>`；
- 末尾附“交付前自查清单”：编号、坐标、bounds、对比度逐条自检。

**第二层：gold 样例（few-shot）**

把我上一版已经通过质检的 `05_research_status.svg` 整份塞进提示词，并注明“只示范契约写法和质感，不要照抄它的版式与内容”。这一步解决的问题很实际：只给规则，模型会写出“语法对但很平”的页面；给一份同色系的合格样例，卡片圆角、留白、层级很快就对齐了。

**第三层：逐页提示词 —— 像给设计师写标注稿**

每页的 prompt 不是一句“帮我画一页”，而是把这一页当施工图来写：

- 标题、kicker 文案，这一页的“主张句”是什么；
- 每个区块的 `id`、`bounds`、坐标、字号、颜色、框宽；
- 文案精确到字，行宽按“14px 中文 ≈ 14px/字”提前算好，防止文字溢框；
- 结构特殊页单独给画法：第 11 页写清 ER 图的框、连线端点、1—1/1—N 标注位置；第 13 页写清 7 个时间节点在 `y=196` 的水平轴上如何等距分布；第 12 页写清底部“创新点”五列深色带。

**自动闸门：**

`generate.py` 拿到输出后先剥代码围栏、截 `<svg>…</svg>`，再跑 `basic_lint`：XML 可解析、viewBox、页角色、语言、字体、背景 rect 在首位、顶层 g 有 id 与 bounds、无禁用特性、id 唯一、字号 ≥14、无占位符残留（`NN / 14`、`行y`、`卡x`）。不通过就把“错在哪几条”回传重试（默认 3 次）；`finish_reason == length` 时追加提示“输出被截断，请精简装饰元素再输出”。最后一次成功的结果和每次失败原文都留在 `agent_logs/`，方便回看是哪句提示词没写清楚。

## 4. 从 ppt-master 仓库和社区学到的几条提示词经验

1. **先锁死再生成**：页数、画布比例、配色、模式（Quick Generate 无模板）一次定好，不要边生成边改；改主意就整页重跑。
2. **给规格，不给形容词**：“简洁大气”没有信息量，“正文字号 14–18、卡片圆角 14、区块间距 20”才能落地。
3. **让模型做确认而不是创作**：页面内容由 `答辩PPT重新规划_开题论证版.md` 定稿，模型只负责把定稿变成合规画面，不让它在生成时“顺手补内容”，避免编数据。
4. **模型不锁，流程兜底**：官方示例既有 Claude 生成的也有 DeepSeek-Flash 生成的；差距主要在版式精度，把质检、规范化、人工目检留在流程里，换模型只换 `generate.py` 的 base_url/model。
5. **大图页/复杂图页单独加预算**：ER 图、时间轴这类元素多的页，`max-tokens` 调大、并发降到 1，比全套统一参数更稳。

## 5. 怎么改一页重新生成

```bash
cd G:/work_buddy/ppt-master
P=projects/答辩PPT_开题论证_DeepSeek_ppt169_20261221
# 改 deck_spec.py 里对应页的 prompt，然后只重跑该页
python "$P/generate.py" --pages 11 --force --concurrency 1 --max-tokens 32000
# 规范化 -> 质检 -> 导出
python skills/ppt-master/scripts/compact_svg_styles.py "$P/svg_output" --inplace
python skills/ppt-master/scripts/svg_quality_checker.py "$P" --quick-generate --canonical-authoring --stage final --receipt json
python skills/ppt-master/scripts/svg_to_pptx.py "$P" --quick-generate --no-animations
python skills/ppt-master/scripts/pptx_delivery_check.py "$P/exports/<最新>.pptx" --json
```

## 6. 需要如实说明的边界

- 这一版是“内容+版式”的重做，**没有新增任何调研数据**；问卷/访谈/竞品实测仍是待补项，文档中已标注，不能在答辩时口述为已完成。
- 14 页画面由 DeepSeek 出初稿，其中第 9 页文案、第 11 页 ER 图位置是**人工修正**过的，不是模型一次成。
- `paragraph-like` 警告不影响 PPTX 导出和放映；若后续要求“0 警告”，把封面三行大标题等改成单个 `<text>` + `<tspan>` 即可。
- 仍属“PPT 文件 + 静态渲染”层面的验证，不等于已试讲或已按学院最新模板核对字号规范。
