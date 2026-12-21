# 09 · 答辩材料索引

> 本科毕业设计《基于 uni-app 的家庭生活助手系统设计实现》开题答辩材料。
> 当前最新为 **开题论证版（DeepSeek 逐页生成，14 页）**；早期 17 页截图汇报版保留作对照。

## 最新：开题论证版（14 页）

| 内容 | 路径 |
| --- | --- |
| 成品 PPTX（原生可编辑，含逐页备注） | [`答辩PPT_开题论证版_DeepSeek生成.pptx`](答辩PPT_开题论证版_DeepSeek生成.pptx) |
| 逐页预览图（14 张，1280×720） | [`PPT预览图_开题论证版/`](PPT预览图_开题论证版/) |
| 内容底稿：14 页结构、上屏文案、口语讲稿、调研缺口 | [`答辩PPT重新规划_开题论证版.md`](答辩PPT重新规划_开题论证版.md) |
| 生成说明与提示词设计 | [`答辩PPT_DeepSeek生成说明与提示词.md`](答辩PPT_DeepSeek生成说明与提示词.md) |
| 生成工程（逐页提示词、生成脚本、SVG 源、备注、日志、校验报告） | [`PPT生成工程_开题论证版/`](PPT生成工程_开题论证版/) |

### 生成工程里有什么

- `prompts/`：**每页提示词**直接从 `src/deck_spec.py` 导出，含 `00_系统提示词与SVG契约.md` 与 14 页单独文件；`README.md` 说明三层提示词结构与复现命令。
- `src/deck_spec.py`：`SYSTEM_RULES`（视觉系统 + SVG 契约 + 自检清单）与 14 页逐页 `PAGES` 提示词。
- `src/generate.py`：调用 DeepSeek `deepseek-v4-pro` 生成 SVG，带本地 `basic_lint`、截断/质检失败重试；密钥只从环境变量或本地 `.env` 读取，仓库不含任何 Key。
- `prompt_assets/gold_example.svg`：塞进系统提示词的 few-shot 合格样例。
- `svg_output/`：14 页最终 SVG；`notes/`：逐页备注；`preview/`：逐页 PNG。
- `agent_logs/`：模型每次输出与重试记录；`validation/`：SVG 质检与 PPTX 交付检查报告。

### 核验口径

- SVG 质检 14/14 通过，**0 错误**；保留 4 条非阻断 `paragraph-like` 样式警告。
- PPTX 交付检查 `blocking=0, warning=0`；PowerPoint 渲染 14 页逐页目检通过。
- 第 9 页选型文案、第 11 页 ER 图（背景遮挡连线、文字贴边）为导出后人工修正并复检，非模型一次成。
- 调研缺口（问卷 / 访谈 / 竞品实测）尚未补，文档中已标注，答辩时不要口述为已完成。

## 早期：17 页截图汇报版（保留对照）

| 内容 | 路径 |
| --- | --- |
| 成品 PPTX | [`答辩PPT_基于uni-app的家庭生活助手系统设计实现_开题答辩.pptx`](答辩PPT_基于uni-app的家庭生活助手系统设计实现_开题答辩.pptx) |
| 逐页预览图（17 张） | [`PPT预览图/`](PPT预览图/) |
| 规划与演讲稿 | [`答辩PPT规划与演讲稿.md`](答辩PPT规划与演讲稿.md) |
| 上屏文案 | [`答辩PPT文案_供ppt-master输入.md`](答辩PPT文案_供ppt-master输入.md) |
| ppt-master 使用步骤与提示词 | [`ppt-master使用步骤与提示词.md`](ppt-master使用步骤与提示词.md) |
