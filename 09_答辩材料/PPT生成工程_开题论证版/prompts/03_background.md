# 第 03 页 · 一个普通家庭的日常小麻烦（`03_background.svg`）

- 页面角色：`content`
- 对应 SVG：[`svg_output/03_background.svg`](../svg_output/03_background.svg)
- 预览图：[`preview/slide_03.png`](../preview/slide_03.png)
- 演讲备注：[`notes/03_background.md`](../notes/03_background.md)
- 提示词来源：`src/deck_spec.py` → `PAGES` 中 `n=3`

## 页面提示词（user prompt）

```text
content 页：使用通用页眉页脚（见契约第三节）。
页面 03 / 14｜kicker："01 · 为什么值得做"；title："先从一个很常见的周末说起"
根节点 role="content"，背景 #FAF8F3。

分区：
1) 左组 id="life-fragments"，data-pptx-bounds="72 146 644 470"：
   白卡 <rect x="72" y="146" width="644" height="470" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   卡内小标签：x=100 y=184 font-size=15 fill=#3F6B52 font-weight=bold letter-spacing=1："几个常见瞬间"
   五行片段，每行左侧一个小圆点（<circle cx="106" cy="基线-5" r="3" fill="#8FB39A"/>），右侧 text x=128 font-size=17 fill=#24302A（每行单独 <text>）：
   y=240："牛奶和药塞进冰箱，过两周才想起来，已经过期"
   y=310："小家电的保修卡，不知道塞哪儿了"
   y=380："净水器滤芯该换的日子，早就过了"
   y=450："备忘录里几件要办的事，没设提醒，又拖了一周"
   y=520："想看看这个月日用品花了多少，只能翻支付记录"
   行间距 70；五行结束于 520，卡底 616 留白。行间不加横线。
2) 右组 id="three-problems"，data-pptx-bounds="744 146 464 470"：
   深色卡 <rect x="744" y="146" width="464" height="470" rx="18" fill="#23382D" />
   卡内：
   - 小标签 x=776 y=186 font-size=15 fill=#8FB39A font-weight=bold letter-spacing=1.5："问题归纳"
   - 三个问题，每个一行标题（18px bold cream）+ 一行说明（15px #CFE0D3），三组基线：
     组1 标题 x=776 y=246 "信息散"；说明 x=776 y=276 "记下来了，却散在各处"
     组2 标题 x=776 y=336 "期限没人管"；说明 x=776 y=366 "快到期、该办的事没有提醒"
     组3 标题 x=776 y=426 "查不到、算不清"；说明 x=776 y=456 "想找、想算的时候没有依据"
     每个标题左边放一个小方块 <rect x="776" y="标题基线-16" width="4" height="18" fill="#8FB39A" />，标题文字改为 x=792（三组都改）：组1 x=792 y=246；说明 x=776 y=276；其余同构，说明均 x=776。
   - 分隔线 <line x1="776" y1="492" x2="1176" y2="492" stroke="#3D5B4B" stroke-width="1.5" />
   - 底部结论：一个 <text x="776" y="532" font-size="17" font-weight="bold" fill="#FAF8F3">，用 <tspan x="776" dy="26"> 换行，共三行：
     第一行（直接文本）："缺的不是一个记事本，而是能把"
     第二行："「买回来、什么时候到期、"
     第三行："该处理、花了多少」串起来的东西。"
     每行约 13–16 字×17≈270，宽 400 内安全；第三行 16 字≈272 安全。
3) footer 组。不要其他元素。
```

## 重新生成这一页

```bash
export DEEPSEEK_API_KEY=sk-...   # 或写进仓库根目录 .env，或加 --env-file
python src/generate.py --pages 3 --force --concurrency 1 --max-tokens 32000
```
