# -*- coding: utf-8 -*-
"""Generate slide SVGs with the DeepSeek API using the ppt-master SVG contract.

Usage (from the repository root):
    export DEEPSEEK_API_KEY=sk-...        # or put it in .env / pass --env-file
    python src/generate.py --pages 11 --force --concurrency 1 --max-tokens 32000

Per-page prompt = SYSTEM_RULES + gold example (system) and PAGES[i]['prompt'] (user).
Each raw output and retry summary is written to agent_logs/.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from deck_spec import SYSTEM_RULES, PAGES  # noqa: E402

OUT_DIR = os.path.join(HERE, "svg_output")
LOG_DIR = os.path.join(HERE, "agent_logs")
GOLD_PATH = os.path.join(HERE, "prompt_assets", "gold_example.svg")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)


def read_key(env_file=None):
    """Read DEEPSEEK_API_KEY from the environment, or from a local .env file.

    Priority: environment variable > --env-file > <repo>/.env > <repo>/.env.example? (no)
    """
    key = (os.environ.get("DEEPSEEK_API_KEY") or "").strip()
    if key:
        return key
    path = env_file or os.path.join(HERE, ".env")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    if k.strip() == "DEEPSEEK_API_KEY" and v.strip():
                        return v.strip()
    raise SystemExit(
        "DEEPSEEK_API_KEY not found. Set the environment variable, "
        "or pass --env-file /path/to/.env containing DEEPSEEK_API_KEY=..."
    )


def system_prompt():
    gold = open(GOLD_PATH, encoding="utf-8").read().strip()
    return (
        SYSTEM_RULES.strip()
        + "\n\n═══ 五、参考样例（已通过质检的页面，只用来示范契约、配色和质感；不要照抄它的版式与内容）═══\n"
        + gold
    )


def user_prompt(page, feedback=None, prev_svg=None):
    msg = (
        f"请输出这份答辩 PPT 的第 {page['n']:02d} 页（{page['file']}，{page['title']}）。\n"
        "严格按下面的页面说明与坐标执行；只输出 SVG 源码本身。\n\n"
        + page["prompt"].strip()
        + "\n"
    )
    if prev_svg and feedback:
        msg = (
            f"这是第 {page['n']:02d} 页（{page['file']}）的当前 SVG，请按审查意见重做这一页，仍只输出完整 SVG 源码。\n\n"
            "【审查意见（必须逐条解决）】\n" + feedback.strip() + "\n\n"
            "【当前 SVG】\n" + prev_svg.strip() + "\n\n"
            "【页面原说明（保留全部内容，不改口径）】\n" + page["prompt"].strip() + "\n"
        )
    return msg


def extract_svg(text):
    if not text:
        return ""
    t = text.strip()
    t = re.sub(r"^```(?:svg|xml|html)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    i = t.find("<svg")
    j = t.rfind("</svg>")
    if i >= 0 and j > i:
        return t[i : j + 6].strip()
    return ""


def basic_lint(svg):
    issues = []
    if not svg.startswith("<svg"):
        issues.append("输出不是以 <svg 开头")
    if not svg.endswith("</svg>"):
        issues.append("输出没有以 </svg> 结束")
    try:
        root = ET.fromstring(svg)
    except Exception as e:
        return issues + [f"XML 解析失败: {e}"]
    ns = "{http://www.w3.org/2000/svg}"
    tag = root.tag.replace(ns, "")
    if tag != "svg":
        issues.append(f"根元素不是 svg: {tag}")
    if root.get("viewBox") != "0 0 1280 720":
        issues.append(f"viewBox 不是 0 0 1280 720: {root.get('viewBox')}")
    if not root.get("data-pptx-page-role"):
        issues.append("根节点缺少 data-pptx-page-role")
    if not root.get("lang"):
        issues.append("根节点缺少 lang")
    if not root.get("font-family"):
        issues.append("根节点缺少 font-family")
    # background first child
    children = list(root)
    if not children:
        issues.append("没有子元素")
    else:
        first = children[0]
        if first.tag.replace(ns, "") != "rect" or first.get("data-pptx-role") != "background":
            issues.append("第一个子元素不是 data-pptx-role=background 的整页 rect")
    # top-level groups
    raw_allowed = {"rect", "line", "circle", "polygon", "text"}
    for ch in children:
        t = ch.tag.replace(ns, "")
        if t == "g":
            if not ch.get("id"):
                issues.append("存在没有 id 的顶层 g")
            if not ch.get("data-pptx-bounds"):
                issues.append(f"顶层 g#{ch.get('id')} 缺少 data-pptx-bounds")
        elif t == "rect" and ch.get("data-pptx-role") == "background":
            continue
        else:
            issues.append(f"根节点下存在裸元素 <{t}>（应放入顶层 g）")
    # forbidden
    for bad in ["<style", "class=", "style=", "<defs", "<mask", "clip-path", "<filter", "<image", "<use", "<symbol", "foreignObject", "<script", "<animate", "<set ", "marker-", "gradient", "opacity="]:
        if bad in svg:
            issues.append(f"出现禁用特性: {bad}")
    # ids unique & valid
    ids = re.findall(r'\bid="([^"]+)"', svg)
    seen = set()
    for i in ids:
        if i in seen:
            issues.append(f"id 重复: {i}")
        seen.add(i)
        if not re.match(r"^[A-Za-z][A-Za-z0-9_-]*$", i):
            issues.append(f"id 不合规: {i}")
    # font sizes
    for m in re.finditer(r'font-size="([0-9.]+)"', svg):
        if float(m.group(1)) < 14:
            issues.append(f"字号小于 14: {m.group(1)}")
            break
    # placeholder check
    if "NN / 14" in svg or "行y" in svg or "卡x" in svg or ".." in re.sub(r"https?://", "", svg):
        issues.append("出现疑似占位符或未填坐标（NN / 14, 行y, 卡x, ..）")
    return issues


def call_api(key, model, sys_msg, usr_msg, max_tokens, temperature=0.35):
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": usr_msg},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": False,
    }
    req = urllib.request.Request(
        "https://api.deepseek.com/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=360) as r:
        return json.loads(r.read().decode("utf-8"))


def generate_one(page, args, key, sys_msg):
    target = os.path.join(OUT_DIR, page["file"])
    feedback = None
    prev_svg = None
    if args.feedback:
        fb = json.load(open(args.feedback, encoding="utf-8"))
        if page["file"] in fb:
            feedback = fb[page["file"]]
    if feedback and os.path.exists(target):
        prev_svg = open(target, encoding="utf-8").read()
    if os.path.exists(target) and not args.force and not feedback:
        print(f"[skip] {page['file']} exists (use --force to regenerate)", flush=True)
        return True

    usr = user_prompt(page, feedback, prev_svg)
    max_tokens = args.max_tokens
    attempt_log = []
    ok = False
    final_issues = []
    for attempt in range(1, args.attempts + 1):
        t0 = time.time()
        try:
            resp = call_api(key, args.model, sys_msg, usr, max_tokens, args.temperature)
        except urllib.error.HTTPError as e:
            err = e.read().decode("utf-8", "replace")[:300]
            print(f"[ERR ] {page['file']} attempt{attempt} HTTP {e.code}: {err}", flush=True)
            time.sleep(3)
            continue
        except Exception as e:
            print(f"[ERR ] {page['file']} attempt{attempt} {type(e).__name__}: {e}", flush=True)
            time.sleep(3)
            continue
        dt = round(time.time() - t0, 1)
        ch = resp.get("choices", [{}])[0]
        content = ch.get("message", {}).get("content", "")
        finish = ch.get("finish_reason")
        usage = resp.get("usage", {})
        svg = extract_svg(content)
        issues = basic_lint(svg)
        if finish == "length":
            issues.append("输出因长度被截断，请减少装饰元素、精简代码")
        attempt_log.append(dict(attempt=attempt, sec=dt, finish=finish, usage=usage, issues=issues, content_len=len(content)))
        # save raw
        with open(os.path.join(LOG_DIR, f"{page['n']:02d}_attempt{attempt}.txt"), "w", encoding="utf-8") as f:
            f.write(content or "")
        if not issues:
            with open(target, "w", encoding="utf-8", newline="\n") as f:
                f.write(svg + "\n")
            ok = True
            print(f"[ OK ] {page['file']} {dt}s finish={finish} tokens={usage.get('completion_tokens')} len={len(svg)}", flush=True)
            break
        final_issues = issues
        print(f"[lint] {page['file']} attempt{attempt} {dt}s issues={issues[:4]}", flush=True)
        # retry prompt with issues
        usr = (
            "上次输出未通过自动检查，问题如下：\n- " + "\n- ".join(issues)
            + "\n请修正后重新输出完整 SVG 源码（只输出 SVG，不要解释）。\n\n"
            + user_prompt(page, feedback, prev_svg)
        )
        time.sleep(1)
    with open(os.path.join(LOG_DIR, f"{page['n']:02d}_summary.json"), "w", encoding="utf-8") as f:
        json.dump(dict(file=page["file"], ok=ok, issues=final_issues, attempts=attempt_log), f, ensure_ascii=False, indent=1)
    if not ok:
        print(f"[FAIL] {page['file']} {final_issues}", flush=True)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", default="", help="comma separated page numbers, e.g. 1,3,7; empty=all")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--model", default="deepseek-v4-pro")
    ap.add_argument("--env-file", default="", help="optional .env path containing DEEPSEEK_API_KEY")
    ap.add_argument("--feedback", default="", help="JSON file: {filename: feedback text}")
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--attempts", type=int, default=3)
    ap.add_argument("--max-tokens", dest="max_tokens", type=int, default=16000)
    ap.add_argument("--temperature", type=float, default=0.35)
    args = ap.parse_args()

    key = read_key(args.env_file or None)
    sys_msg = system_prompt()
    want = set()
    if args.pages:
        want = {int(x) for x in args.pages.split(",") if x.strip()}
    pages = [p for p in PAGES if not want or p["n"] in want]
    print(f"model={args.model} pages={[p['n'] for p in pages]} sys_chars={len(sys_msg)}", flush=True)
    ok_all = True
    if args.concurrency <= 1 or len(pages) == 1:
        for p in pages:
            ok_all &= generate_one(p, args, key, sys_msg)
    else:
        with cf.ThreadPoolExecutor(max_workers=args.concurrency) as ex:
            futs = {ex.submit(generate_one, p, args, key, sys_msg): p for p in pages}
            for fut in cf.as_completed(futs):
                ok_all &= fut.result()
    print("ALL_OK" if ok_all else "SOME_FAILED")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
