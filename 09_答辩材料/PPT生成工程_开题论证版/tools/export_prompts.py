# -*- coding: utf-8 -*-
"""Export every page prompt (and the system prompt) from src/deck_spec.py to Markdown.

Run from the repository root:
    python tools/export_prompts.py
Outputs:
    prompts/00_系统提示词与SVG契约.md
    prompts/NN_<name>.md   (one per page)
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from deck_spec import PAGES, SYSTEM_RULES  # noqa: E402

OUT = os.path.join(ROOT, "prompts")
os.makedirs(OUT, exist_ok=True)


def write(path, text):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", os.path.relpath(path, ROOT), len(text), "chars")


def system_doc():
    parts = [
        "# 系统提示词：视觉系统 + SVG 契约 + 自检清单",
        "",
        "> 来源：`src/deck_spec.py` → `SYSTEM_RULES`。",
        "> 实际请求里，系统消息 = 本文件正文 + 一份合格的 few-shot 样例 "
        "`prompt_assets/gold_example.svg`（提示模型只参考契约写法与质感，不照抄内容）。",
        "",
        "## 1. 系统提示词原文",
        "",
        "```text",
        SYSTEM_RULES.strip(),
        "```",
        "",
        "## 2. 用户消息模板（`src/generate.py` → `user_prompt`）",
        "",
        "```text",
        "请输出这份答辩 PPT 的第 {n:02d} 页（{file}，{title}）。",
        "严格按下面的页面说明与坐标执行；只输出 SVG 源码本身。",
        "",
        "<该页 prompt 全文，见 prompts/NN_*.md>",
        "```",
        "",
        "重试时在用户消息前追加自动检查未通过的问题清单：",
        "",
        "```text",
        "上次输出未通过自动检查，问题如下：",
        "- <问题 1>",
        "- <问题 2>",
        "请修正后重新输出完整 SVG 源码（只输出 SVG，不要解释）。",
        "```",
        "",
        "## 3. few-shot 样例",
        "",
        "见 [`prompt_assets/gold_example.svg`](../prompt_assets/gold_example.svg)：",
        "第 05 页「现有办法为什么不够」的最终 SVG（已通过质检），用来示范卡片圆角、",
        "配色对比、页眉页脚与 bounds 写法。",
        "",
    ]
    return "\n".join(parts)


def page_doc(page):
    n = page["n"]
    lines = [
        f"# 第 {n:02d} 页 · {page['title']}（`{page['file']}`）",
        "",
        f"- 页面角色：`{page['role']}`",
        f"- 对应 SVG：[`svg_output/{page['file']}`](../svg_output/{page['file']})",
        f"- 预览图：[`preview/slide_{n:02d}.png`](../preview/slide_{n:02d}.png)",
        f"- 演讲备注：[`notes/{page['file'].replace('.svg', '.md')}`](../notes/{page['file'].replace('.svg', '.md')})",
        f"- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n={n}`",
        "",
        "## 页面提示词（user prompt）",
        "",
        "```text",
        page["prompt"].strip(),
        "```",
        "",
        "## 重新生成这一页",
        "",
        "```bash",
        "export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file",
        f"python src/generate.py --pages {n} --force --concurrency 1 --max-tokens 32000",
        "```",
        "",
    ]
    return "\n".join(lines)


def main():
    write(os.path.join(OUT, "00_系统提示词与SVG契约.md"), system_doc())
    for p in PAGES:
        stem = os.path.splitext(p["file"])[0]
        write(os.path.join(OUT, f"{stem}.md"), page_doc(p))


if __name__ == "__main__":
    main()
