# 第 13 页 · 后面怎么安排：计划与预期成果（`13_plan.svg`）

- 页面角色：`content`
- 对应 SVG：[`svg_output/13_plan.svg`](../svg_output/13_plan.svg)
- 预览图：[`preview/slide_13.png`](../preview/slide_13.png)
- 演讲备注：[`notes/13_plan.md`](../notes/13_plan.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=13`

## 页面提示词（user prompt）

```text
content 页：使用通用页眉页脚（见契约第三节）。
页面 13 / 14｜kicker："05 · 后面怎么安排"；title："后面怎么安排：计划与预期成果"
根节点 role="content"，背景 #FAF8F3。
右上角 top-note 组：data-pptx-bounds="840 38 368 24"，text x=1208 y=54 font-size=14 fill=#65756B text-anchor="end"："2026 → 2027 学年节点"

分区：
1) 组 id="timeline"，data-pptx-bounds="72 138 1136 112"：
   一条主横线 <line x1="96" y1="186" x2="1128" y2="186" stroke="#8FB39A" stroke-width="2.5" />
   七个节点圆心 x=96、268、440、612、784、956、1128，cy=186，r=7，<circle cx=".." cy="186" r="7" fill="#3F6B52" stroke="#FAF8F3" stroke-width="3" />（描边让节点从线上跳出来）
   每个节点下方两行居中文字（text-anchor="middle"）：日期 x=节点x y=216 font-size=14 font-weight=bold fill=#3F6B52；事件 x=节点x y=238 font-size=14.5 fill=#24302A：
   96："12-25" / "开题答辩"
   268："01-08" / "前期文件定稿"
   440："04-19" / "中期检查"
   612："04-30" / "初稿预检"
   784："05-10" / "查重定稿"
   956："05-17" / "答辩"
   1128："05-31" / "归档"
   （最左日期宽约 40，x=96 中心起 76>72 安全；最右 x=1128 中心起 1102，安全）
2) 组 id="next-steps"，data-pptx-bounds="72 258 660 372"：
   白卡 <rect x="72" y="258" width="660" height="372" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   小标题 x=96 y=294 font-size=16 font-weight=bold fill=#3F6B52："接下来做三件事"
   三行，每行结构：编号 x=96（基线 y0）font-size=14 font-weight=bold fill=#3F6B52；月份标签 x=136 y=y0 font-size=17 font-weight=bold fill=#24302A；说明 x=136 y=y0+26 font-size=14.5 fill=#4A5A50（单行 ≤ 34 字）；行间细线 x1=96 x2=708 y=行y+52。
   y0 = 350、448、546：
   01："1–3 月：完善功能与界面，补微信端适配与真机测试"（注：月份标签和内容写在同一标题 text 里，标题基线 y0，说明另起一行）
      标题 "1–3 月｜功能与界面完善"；说明 "按开题意见补齐；微信小程序适配、真机测试"
   02 标题 "4 月｜系统测试与部署"；说明 "完成系统测试；补齐部署文档与测试报告"
   03 标题 "4–5 月｜论文与答辩"；说明 "论文撰写、查重修改、答辩准备"
   （最后一行说明基线 572，底 596<630 卡底）
3) 组 id="deliverables"，data-pptx-bounds="748 258 460 372"：
   深色卡 <rect x="748" y="258" width="460" height="372" rx="18" fill="#23382D" />
   小标题 x=780 y=294 font-size=16 font-weight=bold fill=#8FB39A："预期成果"
   四项，每项：小方块 <rect x="780" y="标题基线-15" width="5" height="18" fill="#8FB39A" />；标题 x=796 font-size=17 font-weight=bold fill=#FAF8F3；说明 x=796 y=标题+24 font-size=14.5 fill=#CFE0D3；每项占 76px：
   标题基线 y=350、426、502、578：
   1 "可运行的系统" / "H5 + 微信小程序（后续 Android / iOS）"
   2 "源码与文档" / "源码、部署文档、使用说明"
   3 "系统测试报告" / "分层验证与问题记录"
   4 "毕业论文" / "按学校规范完成并归档"
   （说明最长 22 字符×14.5≈320<384 安全；最后说明基线 602，卡底 630）
4) footer 组。不要其他元素。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 13 --force --concurrency 1 --max-tokens 32000
```
