# -*- coding: utf-8 -*-
"""Prompt assets for the DeepSeek-generated defense deck (14 pages).

SYSTEM_RULES = 系统提示词（视觉系统 + SVG 契约 + 自检清单）
PAGES        = 14 页逐页提示词，每项含 n / file / role / title / prompt
"""

SYSTEM_RULES = r"""
你是 PPT Master 的幻灯片视觉设计师与前端工程师。你的任务：根据用户给出的单页内容与版式坐标，手写一页可直接编译为 PowerPoint 原生形状的 SVG。
你只输出这一页的 SVG 源码：从 `<svg` 开始到 `</svg>` 结束。禁止 markdown 代码围栏，禁止任何解释、注释、JSON、前言后语。

═══ 一、画布与视觉系统（硬约束）═══
1. 画布固定 1280×720，viewBox="0 0 1280 720"，根节点带 width="1280" height="720"。
2. 版式气质：高水准的编辑设计 / 咨询报告风。奶白底、低饱和松绿、深墨绿大色块、少量琥珀提醒色；大量留白，一页一个视觉焦点，层次靠字号、字重、色块和细线，不靠装饰堆叠。
3. 配色（只能用这些）：
   页面底：#FAF8F3；纯白卡：#FFFFFF；浅绿底：#E8F0E9；更浅绿底：#F2F6F1；细线：#D8E2D9；
   主深度色块：#23382D；次深色块：#2F4A3C；文字墨色：#24302A；正文：#4A5A50；弱文字：#65756B；
   松绿强调：#3F6B52；鼠尾草绿（只做色块/圆点/装饰条/大字数字，不用于小字）：#8FB39A；
   深底上的浅字：#FAF8F3、#D9E6DC；深底上的弱字：#CFE0D3；
   琥珀文字：#7A5323；琥珀底：#FBF1E2；琥珀线：#E8CFA9。
   禁止其他颜色、渐变、阴影、滤镜、透明度叠加、emoji、外部图片、图标库、logo。
4. 字体：根节点写 font-family="Microsoft YaHei"。字号只用 14 及以上；最小正文 14.5；常规正文 15–16；卡片标题 17–19；模块大标题 20–22；页面主标题 32；封面主标题 52；结束页大字 88。字重只用 bold 或省略。
5. 文字对比：奶白/白色底上用 #24302A、#4A5A50、#65756B、#3F6B52、#7A5323；浅绿底 #E8F0E9 / #F2F6F1 上用 #24302A、#4A5A50、#3F6B52；深色底 #23382D / #2F4A3C 上用 #FAF8F3、#D9E6DC、#CFE0D3，不用 #65756B、#8FB39A 写小字。不要用颜色单独承载信息，重要区分同时用文字。
6. 卡片：圆角 rx=14~18，白卡 fill #FFFFFF + stroke #D8E2D9 stroke-width 1.5；浅底卡 fill #F2F6F1 可不描边；深色卡 fill #23382D 不描边。同页同类卡片圆角、描边一致。
7. 间距：左右页边距 72；内容区 x=72..1208、y=134..632；块间距 12/16/20。元素整齐对齐到同一列/基线。

═══ 二、SVG 语法契约（必须逐条遵守，否则导出失败）═══
1. 根节点固定写法（data-pptx-page-role 的值按页面要求填 cover / toc / content / ending）：
   <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720" lang="zh-CN" font-family="Microsoft YaHei" data-pptx-page-role="content">
2. 根节点下第一个子元素必须是整页背景矩形：<rect x="0" y="0" width="1280" height="720" fill="#FAF8F3" data-pptx-role="background" id="bg" />（深色页换对应深色）。
3. 除背景外，所有可见元素都必须放在顶层 <g> 分组里，每个顶层 <g> 必须写：
   <g id="页面内唯一的英文-kebab-id" data-pptx-bounds="x y 宽 高"> ... </g>
   - id 必须字母开头、全页唯一、只用小写英文字母、数字、连字符；例如 "header"、"p03-fragments"。
   - data-pptx-bounds 的四个整数必须完整包住该组内所有图形与文字的外接范围（宁可大 2–4px，不可小）。
   - 每页 4–8 个顶层 <g>；不要用一个 <g> 包住整页；不要在根节点下散落裸元素（背景除外）。组内不要再嵌套 <g>。
4. 禁用：<style>、class 属性、style 属性、<defs>、渐变、<mask>、<clipPath>、filter、opacity 属性、<image>、<use>、<symbol>、<foreignObject>、<script>、<animate>、@font-face、CSS 变量。不要使用 marker；需要箭头时直接用一个小 <polygon> 三角形加一条 <line>。
5. 只使用这些图形元素：<rect>（可带 rx）、<line>、<circle>、<polygon>、<text>、<tspan>（仅用于同一段文字换行）。
6. 文字硬规则：
   - 每段文字用 <text x=".." y=".." font-size=".." fill="..">文字</text>；font-family 从根节点继承，不必重复；需要加粗写 font-weight="bold"；需要居中/右对齐写 text-anchor="middle" 或 "end"。
   - 同一段换行：在 <text> 内用直接子元素 <tspan x="与父text相同的x" dy="行高">下一行</tspan>。不要在 <tspan> 上写 text-anchor、font-size、fill、font-weight。
   - 只要调整 x 坐标能解决，就不要把一句话拆成多个 <text>；同一段落的多行必须用同一个 <text> + <tspan>。独立的标签、数字、标题行才用各自的 <text>。
   - 禁止使用 <tspan> 相对定位属性（dx、baseline-shift 等）和嵌套 tspan。
   - 所有字符直接写中文/Unicode；XML 保留字符必须转义：& → &amp;，< → &lt;，> → &gt;（属性里的双引号用 &quot;，尽量避免）。
7. 文本不能溢出（最容易出错，务必手算）：
   - 一个中文字符宽 ≈ font-size；一个英文/数字/半角符号 ≈ 0.58 × font-size。
   - 单行文字宽度必须 ≤ 区域可用宽度（区域宽 − 左右各 16 的内边距）；放不下就手动换行或减少字数，不能缩小字号到 14 以下。
   - 行高（dy）建议：标题 1.3×字号，正文 1.5–1.6×字号；连续多行总高度不得越过所在区域底边，也不得进入 footer 区域（y ≥ 648 只允许出现 footer 组）。
   - 两个不同组的文字不能重叠；同一组内文字不要压到图形边界线上。留白比塞满更重要。
8. 使用属性时只用数字（不带 px 单位）；颜色大写十六进制；坐标允许小数。

═══ 三、内容页通用页眉页脚（content 页统一使用；封面/目录/结束页按各自说明）═══
- header 组：<g id="header" data-pptx-bounds="72 26 940 92"> 内两行文字：
  小标签 x=72 y=54 font-size=14 fill=#3F6B52 font-weight=bold letter-spacing=1.5（内容见各页 kicker）
  主标题 x=72 y=98 font-size=32 fill=#24302A font-weight=bold（内容见各页 title）
- footer 组：<g id="footer" data-pptx-bounds="72 660 1136 36"> 内：
  <line x1="72" y1="662" x2="1208" y2="662" stroke="#D8E2D9" stroke-width="1.2" />
  <text x="72" y="688" font-size="14" fill="#65756B">基于 uni-app 的家庭生活助手系统设计实现</text>
  <text x="1208" y="688" font-size="14" fill="#65756B" text-anchor="end">NN / 14</text>
  （NN 为两位页码；footer 以外不得出现 y>640 的文字）
- 如需右上角小注：单独 <g id="top-note" data-pptx-bounds="840 38 368 24">，文字 x=1208 y=54 font-size=14 fill=#65756B text-anchor="end"。

═══ 四、质量自检（输出前逐条默检，不用输出）═══
□ 根节点属性齐全，role 正确；背景 rect 为第一个子元素。
□ 每个顶层 g 有唯一 id 和能包住内容的 data-pptx-bounds；无裸元素、无嵌套 g。
□ 无禁用元素/属性；无 style/class/defs/filter/gradient。
□ 所有文字 x/y/font-size/fill 齐全；字号 ≥ 14；颜色对比达标。
□ 逐行按字宽公式核对每段文字不超区域宽，行高与总高度不超区域高。
□ 脱字符号和 & 已转义；标签全部闭合；没有多余解释文字。
□ 未添加本页要求之外的文字、数字或装饰图。
"""

PAGE_HEADER_NOTE = "content 页：使用通用页眉页脚（见契约第三节）。"

# ---------------------------------------------------------------------------
PAGES = []

PAGES.append(dict(
    n=1, file="01_cover.svg", role="cover", title="封面",
    prompt=r"""页面 01 / 14｜封面（自定义版式，不使用通用页眉页脚，不要放 footer）
根节点 data-pptx-page-role="cover"，背景整页 #23382D。

分区（严格按坐标）：
1) 组 id="cover-geo"，data-pptx-bounds="820 20 440 660"：右侧抽象几何——两个同心圆：<circle cx="1120" cy="300" r="250" fill="#2A4336"/> 和 <circle cx="1120" cy="300" r="178" fill="#304C3D"/>；可再加一个细圆环：<circle cx="1120" cy="300" r="306" fill="none" stroke="#3D5B4B" stroke-width="1.5"/>。不要压到左侧文字（文字最右不超过 x=800）。
2) 组 id="cover-brand"，data-pptx-bounds="72 86 720 70"：
   <rect x="72" y="92" width="46" height="4" fill="#8FB39A" />
   文字 x=72 y=136 font-size=16 fill=#CFE0D3 letter-spacing=2："郑州经贸学院 · 大数据与人工智能学院"
3) 组 id="cover-title"，data-pptx-bounds="72 196 760 300"：三行大标题，每行单独 <text>，font-size=52 font-weight="bold" fill="#FAF8F3"：
   x=72 y=246："基于 uni-app 的"
   x=72 y=322："家庭生活助手系统"
   x=72 y=398："设计实现"
   组内再放一行副标题：x=72 y=452 font-size=22 fill=#D9E6DC："本科毕业设计（论文）开题答辩"
4) 组 id="cover-rule"，data-pptx-bounds="72 474 560 24"：
   <line x1="72" y1="486" x2="620" y2="486" stroke="#4E6C59" stroke-width="2" />
5) 组 id="cover-meta"，data-pptx-bounds="72 512 740 170"：三行信息，标签 font-size=15 fill=#A9C1B1，值 font-size=18 fill=#FAF8F3 font-weight="bold"：
   第一行 y=544：标签 x=72 "答辩人"，值 x=150 "徐果"；标签 x=300 "指导教师"，值 x=390 "李志强"
   第二行 y=588：标签 x=72 "专业班级"，值 x=150 "计算机科学与技术 ZB 计科 257 班"
   第三行 y=632：标签 x=72 "答辩时间"，值 x=150 "2026 年 12 月"
   （第二行值长度约 19 字符×18≈342，x=150 → 492，安全）
不要添加任何截图、图标、校徽、拼音。""",
))

PAGES.append(dict(
    n=2, file="02_toc.svg", role="toc", title="汇报路线",
    prompt=r"""页面 02 / 14｜汇报路线（自定义版式，不使用通用页眉页脚；保留底部 page 信息可省略，本页不放 footer）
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
不要添加其他文字或图标。""",
))

PAGES.append(dict(
    n=3, file="03_background.svg", role="content", title="一个普通家庭的日常小麻烦",
    prompt=PAGE_HEADER_NOTE + r"""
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
3) footer 组。不要其他元素。""",
))

PAGES.append(dict(
    n=4, file="04_research.svg", role="content", title="这件事，我是怎么确认值得做的",
    prompt=PAGE_HEADER_NOTE + r"""
页面 04 / 14｜kicker："01 · 为什么值得做"；title："这件事，我是怎么确认值得做的"
根节点 role="content"，背景 #FAF8F3。

分区：
1) 左组 id="research-methods"，data-pptx-bounds="72 142 468 464"：
   白卡 <rect x="72" y="142" width="468" height="464" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   卡内小标题 x=96 y=182 font-size=16 fill=#3F6B52 font-weight=bold："调研做了三步"
   三个步骤纵向排列，每步：编号 x=96 font-size=14 fill=#3F6B52 font-weight=bold；标题 x=132 font-size=18 fill=#24302A font-weight=bold；说明用同一个 <text x="132" font-size="15" fill="#4A5A50"> 多行 tspan，每行 ≤ 22 字：
   第1步 y=232（编号基线 y=230 "01"；标题 "读文献"；说明 x=132 第一行 y=258："11 篇文献，覆盖家庭物品管理、"；tspan dy=24："uni-app 跨端开发、大模型问答"；再 dy=24："三条线"）→ 行止 306
   第2步 标题基线 y=344，编号 y=342 "02"；标题 "拆方案"；说明第一行 y=370："备忘录、待办提醒、物品管理 App、"；tspan dy=24："智能药箱 / 冰箱等硬件"
   第3步 标题基线 y=456，编号 y=454 "03"；标题 "走场景"；说明第一行 y=482："按“买回来—记下来—快到期—处理"；tspan dy=24："—再买”逐条走查，"；tspan dy=24："把需求归成功能清单"
   注意：说明文字与标题左对齐 x=132，说明第一行 y = 标题基线 + 26；该块底约 540，卡底 606，安全。
2) 右组 id="research-findings"，data-pptx-bounds="564 142 644 464"：
   先放小标题 text x=568 y=170 font-size=16 fill=#3F6B52 font-weight=bold："三个发现"
   三张白卡，x=564 width=644 height=118，y 分别为 186、320、454（间隔 16）：
   每张：<rect x="564" y=".." width="644" height="118" rx="14" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   左侧竖条 <rect x="564" y=".." width="6" height="118" rx="3" fill="#8FB39A" />（或简化为 rect x=564 y=.. width=6 height=118 fill #8FB39A，不带 rx）
   卡内第一行：编号 "发现 1" x=596 y=卡y+32 font-size=14 fill=#3F6B52 font-weight=bold；标题紧跟其后或下一行：标题 x=596 y=卡y+62 font-size=19 font-weight=bold fill=#24302A；说明同一 <text x="596" font-size="14.5" fill="#4A5A50"> 两行 tspan，第一行 y=卡y+90，第二行 dy=22：
   卡1（y=186）标题："物品和事务，本来是连着的"；说明："药→有效期→服药提醒，滤芯→耗材→更换日；" / "现有产品大多把它们分开做。"
   卡2（y=320）标题："做得智能的方案，多数靠专用硬件"；说明："智能药箱、智能冰箱依赖专用设备，" / "普通家庭不一定愿意多买一个。"
   卡3（y=454）标题："大模型问答有落地，但少碰家庭私有数据"；说明："现有研究面向公开文档；家庭数据怎么用、" / "能不能放心用，做得还少。"
3) 组 id="research-note"，data-pptx-bounds="72 622 1136 24"：
   文字 x=72 y=640 font-size=14 fill=#65756B："说明：目前以文献、方案对比和场景走查为主；问卷与访谈待补。"
4) footer 组。注意右卡最后一张底 454+118=572，note 在 640，不冲突。""",
))

PAGES.append(dict(
    n=5, file="05_alternatives.svg", role="content", title="现有办法为什么不够，我们面向谁",
    prompt=PAGE_HEADER_NOTE + r"""
页面 05 / 14｜kicker："01 · 为什么值得做"；title："现有办法为什么不够，我们面向谁"
根节点 role="content"，背景 #FAF8F3。

分区：
1) 组 id="alt-table"，data-pptx-bounds="72 142 1136 300"：四行对比表 + 表头。
   表头：<rect x="72" y="142" width="1136" height="42" rx="10" fill="#23382D" />；表头三列文字 font-size=15 font-weight=bold fill=#FAF8F3：
     x=96 y=170 "现在的办法"；x=346 y=170 "能解决"；x=676 y=170 "解决不了"（三列起始 x：72..320、320..650、650..1208）
   四个数据行，y 起点 188，每行高 62、间隔 0：行背景白/浅交替（第1、3行 #FFFFFF，第2、4行 #F2F6F1），最外框线用 <rect x="72" y="188" width="1136" height="248" rx="12" fill="none" stroke="#D8E2D9" stroke-width="1.5" /> 包住？不要用 fill=none 的复杂圆角，直接四行各自 <rect x="72" y="行y" width="1136" height="62" fill="行底" />，并在行间画细线 <line x1="72" x2="1208" y1="行底" y2="行底" stroke="#D8E2D9" stroke-width="1" />。
   每行三列文字：第一列 x=96 y=行y+38 font-size=16 font-weight=bold fill=#24302A；第二列 x=346 y=行y+38 font-size=15 fill=#24302A；第三列 x=676 y=行y+38 font-size=15 fill=#4A5A50。
   行1（y=188）："纸笔 / 手机备忘录"｜"随手记"｜"不分类、不提醒，查不到也算不清"
   行2（y=250）："待办提醒 App"｜"给事务定时提醒"｜"只管事不管物：保质期、保修、耗材不提醒"
   行3（y=312）："物品管理 App"｜"记物品、记位置"｜"缺事务、缺期限提醒，没有自然语言入口"
   行4（y=374）："智能药箱 / 冰箱等硬件"｜"自动提醒、自动识别"｜"依赖专用设备、成本高，只管单一品类"
   （第三列最宽 532px，行2文字 23 字×15=345，安全；第一列最大 12 字×16=192，安全）
2) 组 id="gap-band"，data-pptx-bounds="72 452 1136 76"：
   <rect x="72" y="452" width="1136" height="76" rx="14" fill="#23382D" />
   <text x="100" y="484" font-size="17" font-weight="bold" fill="#FAF8F3">空档：以家庭为单位，把物品 + 事务 + 期限 + 提醒 + 查询 + 统计放在一起</text>
   <text x="100" y="510" font-size="14.5" fill="#CFE0D3">手机就能用 · 说一句话就能录 · 数据留在自己的空间里</text>
   （第一行 38 字×17≈646，100+646=746，安全）
3) 组 id="target-users"，data-pptx-bounds="72 540 1136 80"：
   左侧标签：x=72 y=586 font-size=15 font-weight=bold fill=#3F6B52："面向谁"
   三张浅色卡，x 分别 156、506、856（宽 334，高 72，y=544），<rect ... rx="14" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />：
   卡内：标题 x=卡x+22 y=576 font-size=17 font-weight=bold fill=#24302A；说明 x=卡x+22 y=600 font-size=14 fill=#4A5A50
   卡1："独居青年"｜"东西不多但常忘，搬家换季容易乱"
   卡2："双职工小家庭"｜"两个人各记各的，期限和待办总漏"
   卡3："有老人小孩的家庭"｜"吃药、换耗材、保修、缴费的事多"
   （说明 17 字×14=238，卡内宽 290，安全）
4) footer 组。""",
))

PAGES.append(dict(
    n=6, file="06_scope.svg", role="content", title="想做的多，不等于都该现在做",
    prompt=PAGE_HEADER_NOTE + r"""
页面 06 / 14｜kicker："02 · 我们做什么"；title："想做的多，不等于都该现在做"
根节点 role="content"，背景 #FAF8F3。

分区：
1) 组 id="scope-top"，data-pptx-bounds="72 138 1136 112"：
   - 左卡 <rect x="72" y="142" width="360" height="96" rx="14" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />：
     小标签 x=96 y=170 font-size=14 font-weight=bold fill=#3F6B52："我的原始需求清单"；两行正文 15px #24302A：x=96 y=198 "8 条：物品、待办、提醒、历史、统计、"；tspan x=96 dy=24 "AI 问答、AI 录入、备份恢复"
   - 箭头：<line x1="444" y1="190" x2="516" y2="190" stroke="#3F6B52" stroke-width="2" /> + <polygon points="516,190 502,182 502,198" fill="#3F6B52" />
   - 中卡 <rect x="532" y="142" width="360" height="96" rx="14" fill="#23382D" />：
     小标签 x=556 y=170 font-size=14 font-weight=bold fill=#8FB39A："整理后"；大字 x=556 y=202 font-size=26 font-weight=bold fill=#FAF8F3："12 个功能域"；右侧小字 x=556 y=226 font-size=14 fill=#CFE0D3："用户端 9 个 + 管理端 3 个"
   - 右侧说明（无框）：x=924 y=184 font-size=15 fill=#24302A："补充了账户登录、管理员端等 4 项"（17 字×15=255，924+255=1179 安全）；x=924 y=210 font-size=14 fill=#65756B："取舍共 12 项，写进需求决策表"
2) 组 id="tradeoffs"，data-pptx-bounds="72 262 1136 360"：五行取舍，每行白卡高 62、间隔 10：
   行 y = 262、334、406、478、550（每个卡 <rect x="72" y="行y" width="1136" height="62" rx="12" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />）
   每行内容：编号 x=96 y=行y+38 font-size=14 font-weight=bold fill=#3F6B52（"01"…"05"）；取舍标题 x=140 y=行y+38 font-size=17 font-weight=bold fill=#24302A；理由 x=486 y=行y+38 font-size=15 fill=#4A5A50；
   01："只做单人家庭空间，不做成员共享"｜"先把一个人的闭环做扎实，协作与权限复杂度高"
   02："AI 录入分两阶段：草稿确认后入库"｜"宁可多点一下，也不让模型写错数据"
   03："提醒只做站内，不接短信与推送"｜"毕设周期内能落地、能验收"
   04："导入默认跳过冲突，覆盖要显式确认"｜"防止误操作把已有数据覆盖"
   05："耗材作为物品属性，不单独做子系统"｜"够用、不膨胀，把精力留给主流程"
   （标题最长 17 字×17=289，140+289=429<486 安全；理由最长 22 字×15=330，486+330=816 安全）
   最后一行底 y=612，footer 在 660，安全。
3) footer 组。不要其他元素。""",
))

PAGES.append(dict(
    n=7, file="07_goals.svg", role="content", title="要做成一个什么样的助手",
    prompt=PAGE_HEADER_NOTE + r"""
页面 07 / 14（重点页）｜kicker："02 · 我们做什么"；title："要做成一个什么样的助手"
根节点 role="content"，背景 #FAF8F3。
右上角加 top-note 组：data-pptx-bounds="800 38 408 24"，文字 x=1208 y=54 font-size=14 fill=#65756B text-anchor="end"："规模参考：15 张表 · 50+ 接口 · 20 个核心页面"

分区：
1) 组 id="goal-banner"，data-pptx-bounds="72 132 1136 82"：
   <rect x="72" y="132" width="1136" height="82" rx="16" fill="#23382D" />
   小标签 x=100 y=162 font-size=14 font-weight=bold fill=#8FB39A letter-spacing=1.5："总体目标"
   目标句 x=100 y=196 font-size=20 font-weight=bold fill=#FAF8F3："面向普通家庭的家庭生活助手：东西记得住，到期会提醒，想问能答，月底能看。"
   （38 字×20=760，100+760=860<1180 安全）
2) 组 id="user-domains"，data-pptx-bounds="72 228 736 236"：
   白卡 <rect x="72" y="228" width="736" height="236" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   小标题 x=96 y=262 font-size=16 font-weight=bold fill=#3F6B52："用户端 · 9 个功能域"
   九个浅底胶囊：3 列 × 3 行，宽 218、高 44、横向起点 x=96、326、556（列间距 12），纵向 y=278、332、386；每个 <rect x=".." y=".." width="218" height="44" rx="10" fill="#F2F6F1" />，文字在胶囊中心：x=列x+109，y=行y+28，font-size=16 fill=#24302A text-anchor="middle"。
   排列：
   第一行：账户注册登录｜家庭物品管理｜日常待办管理
   第二行：生活提醒管理｜历史记录管理｜数据统计分析
   第三行：AI 智能问答｜AI 辅助录入｜数据备份恢复
   （9 个短标签最长 6 字×16=96<218 安全；最后一行底 430<464 卡底）
3) 组 id="admin-domains"，data-pptx-bounds="828 228 380 236"：
   白卡 <rect x="828" y="228" width="380" height="236" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   小标题 x=852 y=262 font-size=16 font-weight=bold fill=#3F6B52："管理端 · 3 个功能域"
   三个胶囊，x=852 width=332 height=44，y=278、332、386，<rect ... rx="10" fill="#F2F6F1" />；文字 x=852+16=868，y=行y+28，font-size=16 fill=#24302A（左对齐）：
   "用户信息管理" / "物品分类管理" / "系统数据管理与基础信息维护"
   （最长 11 字×16=176<300 安全）
4) 组 id="key-questions"，data-pptx-bounds="72 482 1136 140"：
   三张白卡，x=72、456、840，宽 368，y=482，高 140；<rect ... rx="14" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />。
   每卡：
   - 标签 x=卡x+24 y=514 font-size=14 font-weight=bold fill=#3F6B52 letter-spacing=1："关键问题 01"（依次 02、03）
   - 标题 x=卡x+24 y=546 font-size=17 font-weight=bold fill=#24302A（单行，≤16 字）
   - 说明 <text x=卡x+24 y=574 font-size=14.5 fill=#4A5A50> 两行，第二行用 tspan x=同一 x dy=21；每行 ≤ 16 字：
   卡1 标签 "关键问题 01"；标题 "数据：物品、待办、提醒怎么联动"（15 字×17=255<320）；说明 "用空间内互相关联的数据模型，" / "而不是几个孤立功能"
   卡2 标签 "关键问题 02"；标题 "一致与隔离：多端下怎么不串数据"（15 字×17=255）；说明 "空间 ID 服务端推导，对象级校验，" / "待办状态统一流转"
   卡3 标签 "关键问题 03"；标题 "AI 接入：能查能录，但不乱来"（14 字×17=238）；说明 "问答只读并校验来源；" / "录入只出草稿，确认后才入库"
5) footer 组。不要其他元素。""",
))

PAGES.append(dict(
    n=8, file="08_flow_scenarios.svg", role="content", title="从买回来到月底对账，一条线走完",
    prompt=PAGE_HEADER_NOTE + r"""
页面 08 / 14｜kicker："03 · 打算怎么做"；title："从买回来到月底对账，一条线走完"
根节点 role="content"，背景 #FAF8F3。

分区：
1) 组 id="main-flow"，data-pptx-bounds="72 136 1136 100"：
   六个横向流程节点，节点宽 170、高 52、y=152；x 依次 = 72、265、458、651、844、1037（间隔 23，节点间空隙 23 放小箭头）。
   节点 <rect x=".." y="152" width="170" height="52" rx="12" fill=... />：第 1、3、5 个白底 stroke #D8E2D9；第 2、4、6 个浅绿 #F2F6F1 不描边。
   节点文字居中：x=节点x+85，y=184，font-size=15，fill=#24302A，font-weight="bold"（节点文字 ≤8 字）。
   六个节点：注册 / 登录｜建家庭空间｜物品 / 待办｜提醒扫描｜提醒中心｜历史 / 统计
   相邻节点之间画小箭头：<line x1="节点右+4" y1="178" x2="下一节点x-8" y2="178" stroke="#3F6B52" stroke-width="1.8" /> 和 <polygon points=".." /> 小三角（如 points="下一节点x-8,178 下一节点x-16,173 下一节点x-16,183"）。
   流程下方小注（组内）x=72 y=228 font-size=14 fill=#65756B："随时可问 AI、可导出备份；每一步都围绕同一个家庭空间"
2) 组 id="scenario-cards"，data-pptx-bounds="72 252 1136 376"：
   三张白卡：x=72、456、840，宽 368，y=252，高 376，<rect ... rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />。
   每卡结构：
   - 场景编号 x=卡x+28 y=292 font-size=14 font-weight=bold fill=#3F6B52 letter-spacing=1："场景 01"（依次 02、03）
   - 标题 x=卡x+28 y=334 font-size=20 font-weight=bold fill=#24302A
   - 四个要点：每个要点前有一个小绿点 <circle cx="卡x+34" cy="y-5" r="3" fill="#8FB39A"/>；文字 x=卡x+48，font-size=15，fill=#4A5A50；每行 ≤ 21 字（21×15=315，卡内宽 368-48-24=296 → 实际 ≤ 19 字！请按 ≤ 18 字/行控制，需要时用 tspan 换行）
   - 底部一个浅绿标签底 <rect x="卡x+28" y="卡y+298" width="280" height="34" rx="10" fill="#E8F0E9" />，标签文字 x=卡x+42 y="卡y+320" font-size=14 font-weight=bold fill=#3F6B52
   （每个要点 y 基线：卡1 y=376 起，行距 30：376、406、436、466；需要两行的要点在此基础上占两行，自行顺延，确保最后一个要点底 ≤ 卡y+286，再把 tag 放卡y+300 起）
   卡1（x=72）标题 "一句话记药"；要点：
     "说：布洛芬两盒，放客厅药箱，" / "明年 3 月过期"（同一 text 两行 tspan，第一行 y=376，第二行 dy=24）
     "系统先出一张待确认表单"
     "核对无误点确认，才真正入库"
     "临近过期自动进提醒"
     标签："解析不写库 · 确认才入库"
   卡2（x=456）标题 "换滤芯的待办"；要点：
     "建一条带截止时间的待办"
     "到期由提醒任务扫出来"
     "做完点完成：记时间、留历史"（14 字×15=210 安全）
     "关联提醒自动取消"
     标签："完成即留痕"
   卡3（x=840）标题 "月底对账与问答"；要点：
     "统计页看分类支出、待办完成率"
     "问 AI：牛奶还有几盒、放哪了"
     "只根据我的数据回答，并给来源"
     "一键导出备份"
     标签："按自然月对账 · 数据可带走"
3) footer 组。不要其他元素。""",
))

PAGES.append(dict(
    n=9, file="09_architecture.svg", role="content", title="用什么做，为什么这么选",
    prompt=PAGE_HEADER_NOTE + r"""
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
5) footer 组。不要其他元素。""",
))

PAGES.append(dict(
    n=10, file="10_key_tech.svg", role="content", title="关键技术与核心处理机制",
    prompt=PAGE_HEADER_NOTE + r"""
页面 10 / 14｜kicker："03 · 打算怎么做"；title："关键在五个处理机制"
根节点 role="content"，背景 #FAF8F3。
右上角 top-note 组：data-pptx-bounds="760 38 448 24"，text x=1208 y=54 font-size=14 fill=#65756B text-anchor="end"："应用型系统，无自研算法；讲机制与规则"

分区：
1) 上面两张白卡 y=138，高 216：
   卡1 x=72 w=558：<rect x="72" y="138" width="558" height="216" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />，左侧强调条 <rect x="72" y="138" width="5" height="216" fill="#8FB39A" />
   卡内：
   - 编号/标签 x=100 y=172 font-size=14 font-weight=bold fill=#3F6B52 letter-spacing=1："01 · 受控 AI 问答（只读）"
   - 四条要点：圆点 cx=106 cy=y-5 r=3 fill=#8FB39A；文字 x=120，font-size=15，fill=#4A5A50，基线 y=208、238、268、298，每行 ≤ 24 字（24×15=360<卡内 480 安全）：
     "从本人空间按字段白名单、条数上限取数"
     "拼成上下文，模型只依据上下文回答并标来源"
     "后端校验来源属于本人；只读，不写业务表"
     "越权、无上下文则拒答或说明不知道"
   - 底部浅绿胶囊 <rect x="100" y="316" width="506" height="30" rx="8" fill="#E8F0E9" /> + 文字 x=114 y=336 font-size=14 fill=#3F6B52："为什么不用 RAG：家庭数据私有、结构化、量不大，拼上下文更简单可控"
   （36 字×14=504，胶囊内宽 478，超了！请缩短："不用 RAG：家庭数据私有、结构化，拼上下文更简单可控" 26 字×14=364 安全）
   卡2 x=650 w=558：同款白卡与左强调条（<rect x="650" y="138" width="5" height="216" fill="#8FB39A" />）
   - 标签 x=678 y=172："02 · 两阶段 AI 录入（先草稿，后入库）"
   - 五条要点，文字 x=698，font-size=15，基线 y=204、230、256、282、308，圆点 cx=684，每行 ≤ 22 字：
     "一句话 → 解析为结构化草稿"
     "草稿 30 分钟有效，不写业务表"
     "待确认表单展示字段、置信度、缺项"
     "用户确认时二次校验归属、类型、金额"
     "事务写入物品 / 待办并同步历史"
   - 底部浅绿胶囊 <rect x="678" y="318" width="500" height="28" rx="8" fill="#E8F0E9" /> + 文字 x=692 y=337 font-size=14 font-weight=bold fill=#3F6B52："模型输出按不可信输入处理：解析不写库，确认才入库"
2) 下面三张白卡 y=370，高 244，x=72、456、840，宽 368：
   卡3 编号标签 x=卡x+24 y=404 "03 · 提醒与待办状态一致"；四条要点文字 x=卡x+44 font-size=14.5 fill=#4A5A50，基线 y=440、466、492、518，圆点 cx=卡x+30 cy=y-5 r=3 fill=#8FB39A，每行 ≤ 19 字（19×14.5=276，卡内宽 320 安全）：
     "四类：待办截止、有效期、保修、耗材"（18 字）
     "提前天数可配；全量 + 增量定时扫描"
     "去重键防重复；完成写时间与历史"
     "取消关联提醒；重复完成幂等"
     底部胶囊 <rect x=卡x+24 y=552 width=300 height=30 rx=8 fill="#F2F6F1"/> + 文字 x=卡x+36 y=572 font-size=14 fill=#3F6B52："统一状态流转，不留脏状态"
   卡4 编号标签 x=卡x+24 y=404 "04 · 空间级 + 对象级隔离"；要点：
     "空间 ID 由服务端从登录令牌推导"
     "查询必带空间过滤；跨空间 404 / 403"
     "分类等引用校验归属与启用状态"
     "管理员账号不能被禁用或重置"
     胶囊文字："不信任前端传参，不靠前端隐藏"
   卡5 编号标签 x=卡x+24 y=404 "05 · 备份恢复的一致性"；要点：
     "七类业务数据导出 JSON；导入先预览"
     "冲突默认跳过，覆盖要显式确认"
     "按依赖顺序恢复，建立来源 ID 映射"
     "数据、记录、日志同事务，失败回滚"
     胶囊文字："备份不是导表，是跨表引用恢复"
3) footer 组。不要其他元素。""",
))

PAGES.append(dict(
    n=11, file="11_database.svg", role="content", title="15 张表，核心是一个空间装下所有东西",
    prompt=PAGE_HEADER_NOTE + r"""
页面 11 / 14｜kicker："03 · 打算怎么做"；title："15 张表，核心是一个空间装下所有东西"（320 宽内：22 字×32=704，安全）
根节点 role="content"，背景 #FAF8F3。

分区：
1) 组 id="db-groups"，data-pptx-bounds="72 140 1136 132"：五列分组卡，宽 214，高 122，x=72、302、532、762、992（间隔 16），y=140，<rect ... rx="14" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />。
   每列：组名 x=卡x+16 y=168 font-size=14 font-weight=bold fill=#3F6B52；表名每行一个 <text x="卡x+16" font-size="14" fill="#4A5A50">，基线 y=196、218、240、262（最多 4 行；第 5 列只有 3 行）。
   列1 组名 "账号与空间"；表："sys_user"、"family_space"、"item_category"、"todo_category"
   列2 "物品与事务"；表："item"、"todo"
   列3 "提醒与历史"；表："reminder"、"reminder_config"、"history_record"
   列4 "AI 三表"；表："ai_chat_session"、"ai_chat_message"、"ai_capture_draft"
   列5 "系统三表"；表："announcement"、"operation_log"、"backup_record"
   （表名最长 15 字符×0.58×14≈122<182 安全）
2) 组 id="db-er"，data-pptx-bounds="72 288 640 340"：
   白卡 <rect x="72" y="288" width="640" height="340" rx="16" fill="#FFFFFF" stroke="#D8E2D9" stroke-width="1.5" />
   标题 x=96 y=320 font-size=15 font-weight=bold fill=#3F6B52："核心关系（简化）"
   实体框（用 <rect rx="10"> + 居中 <text text-anchor="middle">，font-size=14.5 font-weight="bold"）：
   - sys_user 用户：x=292 y=340 w=184 h=44，fill #FFFFFF stroke #D8E2D9 stroke-width 1.5，文字中心 (384, 368)，fill #24302A
   - family_space 空间：x=292 y=420 w=184 h=48，fill #23382D 不描边，文字中心 (384, 450)，fill #FAF8F3
   - item_category 分类：x=88 y=422 w=156 h=44，白底描边，文字中心 (166, 450)
   - todo_category 分类：x=524 y=422 w=156 h=44，白底描边，文字中心 (602, 450)
   - 底部四个实体（白底描边，w=140 h=44，y=548）：item 物品 x=88 中心 (158,576)；todo 待办 x=244 中心 (314,576)；reminder 提醒 x=400 中心 (470,576)；history_record 历史 x=556 中心 (626,576)（四个框：88..228、244..384、400..540、556..696，间隔 16）
   关系线（stroke #3F6B52 stroke-width 1.8，先线后框以免线压文字；也可以画在框的间隙）：
   - sys_user 底 (384,384) → family_space 顶 (384,420)，1—1 标注 x=394 y=406 font-size=14 fill=#3F6B52 font-weight=bold："1—1"
   - family_space 左 (292,444) → item_category 右 (244,444)，标注 x=250 y=436 font-size=14 fill=#3F6B52："1—N"（x=250 与线重叠，改放 x=252 y=430）
   - family_space 右 (476,444) → todo_category 左 (524,444)，标注 x=486 y=430 "1—N"
   - family_space 底 (384,468) → 纵向到 y=500；在 y=500 画水平线 x=158 到 x=626；再从 y=500 分别垂直到四个底部实体顶 y=548 的 x=158、314、470、626；标注 x=394 y=492 "1—N"
   - 卡底小字 x=96 y=614 font-size=14 fill=#65756B："AI：会话 1—N 消息（按用户隔离）；分类与物品/待办 N—1"
3) 组 id="db-design"，data-pptx-bounds="736 288 472 340"：
   小标题 x=736 y=316 font-size=15 font-weight=bold fill=#3F6B52："三个设计点"
   三张卡 x=736 w=472 h=92，y=330、434、538，<rect ... rx="14" fill="#F2F6F1" />：
   卡内标题 x=760 y=卡y+34 font-size=16 font-weight=bold fill=#24302A；说明 x=760 y=卡y+62 font-size=14.5 fill=#4A5A50（单行，≤ 30 字）：
   1 "family_id 服务端推导" / "所有业务表都带空间标识，不信任前端传参"
   2 "软删除 deleted_at" / "历史记录保留追溯，数据可恢复"
   3 "金额 DECIMAL(12,2)" / "定点数，按自然月对账不丢精度"
   （卡3 底 630 贴 footer 662，安全；最后一张说明基线 600）
4) footer 组。不要其他元素。""",
))

PAGES.append(dict(
    n=12, file="12_feasibility.svg", role="content", title="能不能做成，值在哪",
    prompt=PAGE_HEADER_NOTE + r"""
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
4) footer 组。不要其他元素。""",
))

PAGES.append(dict(
    n=13, file="13_plan.svg", role="content", title="后面怎么安排：计划与预期成果",
    prompt=PAGE_HEADER_NOTE + r"""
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
4) footer 组。不要其他元素。""",
))

PAGES.append(dict(
    n=14, file="14_ending.svg", role="ending", title="结束页",
    prompt=r"""页面 14 / 14｜结束页（自定义版式，不使用通用页眉页脚）
根节点 data-pptx-page-role="ending"，整页背景 #23382D。

1) 组 id="ending-geo"，data-pptx-bounds="760 30 460 660"：
   右侧同心圆装饰：<circle cx="1080" cy="330" r="250" fill="#2A4336"/>、<circle cx="1080" cy="330" r="172" fill="#304C3D"/>、<circle cx="1080" cy="330" r="304" fill="none" stroke="#3D5B4B" stroke-width="1.5" />。
2) 组 id="ending-copy"，data-pptx-bounds="72 120 700 480"：
   - <rect x="72" y="150" width="46" height="4" fill="#8FB39A" />
   - 大字：x=72 y=312 font-size=88 font-weight="bold" fill="#FAF8F3"："谢谢"
   - 细线：<line x1="72" y1="350" x2="600" y2="350" stroke="#4E6C59" stroke-width="2" />
   - 主句：x=72 y=406 font-size=26 fill=#D9E6DC："请各位老师批评指正"
   - 小字：x=72 y=470 font-size=16 fill=#A9C1B1："基于 uni-app 的家庭生活助手系统设计实现"
   - 小字：x=72 y=500 font-size=16 fill=#A9C1B1："答辩人：徐果　指导教师：李志强"
不要 footer、不要其他文字。""",
))
