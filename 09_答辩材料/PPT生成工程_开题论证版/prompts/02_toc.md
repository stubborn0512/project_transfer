# 第 02 页 · 汇报路线（`02_toc.svg`）

- 页面角色：`toc`
- 对应 SVG：[`svg_output/02_toc.svg`](../svg_output/02_toc.svg)
- 预览图：[`preview/slide_02.png`](../preview/slide_02.png)
- 演讲备注：[`notes/02_toc.md`](../notes/02_toc.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=2`

## 页面提示词（user prompt）

```text
页面 02 / 14｜汇报路线（自定义版式，不使用通用页眉页脚；保留底部 page 信息可省略，本页不放 footer）
根节点 data-pptx-page-role="toc"，背景 #FAF8F3。

分区：
1) 组 id="toc-panel"，data-pptx-bounds="72 88 348 556"：深色大面板 <rect x="72" y="92" width="348" height="548" rx="18" fill="#23382D" />
   面板内文字（都在本组内）：
   - x=100 y=152 font-size=15 fill=#8FB39A font-weight=bold letter-spacing=2："汇报路线"
   - 两行大标题，font-size=36 font-weight=bold fill=#FAF8F3：x=100 y=222 "今天讲六件事"，x=100 y=268 "从值得做，到怎么交付"（第二行 8 字×36=288 宽，100+288=388 超出面板右缘 420？安全：≤320 可用，8 字 288 可）
   - 细线 <line x1="100" y1="304" x2="392" y2="304" stroke="#3D5B4B" stroke-width="1.5" />
   - 小字 x=100 y=348 font-size=16 fill=#CFE0D3："先讲清楚为什么值得做，"；x=100 y=380："再讲怎么做、能不能做成"
   - 面板底部小字 x=100 y=592 font-size=14 fill=#A9C1B1："基于 uni-app 的家庭生活助手"；x=100 y=616："系统设计实现 · 开题答辩"
2) 组 id="toc-list"，data-pptx-bounds="456 100 752 540"：六行目录，每行由大编号 + 标题 + 右侧小注组成，行间用细线分隔：
   行结构：编号 x=470 y=行基线+8，font-size=28 font-weight=bold fill=#8FB39A；标题 x=548 y=行基线，font-size=22 font-weight=bold fill=#24302A；右侧小注 x=1208 y=行基线，font-size=15 fill=#65756B text-anchor="end"；行底分隔线 x1=456 x2=1208 stroke=#D8E2D9 stroke-width=1（最后一行不画）。
   六行基线 y 分别为 152、232、312、392、472、552（每行 80 高）：
   01｜为什么值得做｜生活里的麻烦，和调研看到的空档
   02｜别人做到哪一步｜文献、现有方案、目标人群
   03｜我们做什么｜目标、12 个功能域与取舍
   04｜打算怎么做｜业务闭环、架构、关键机制
   05｜能不能做成｜可行性、风险与创新点
   06｜后面怎么安排｜进度、开发计划与预期成果
不要添加其他文字或图标。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 2 --force --concurrency 1 --max-tokens 32000
```
