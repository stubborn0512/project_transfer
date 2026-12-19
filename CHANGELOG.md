# 变更记录（CHANGELOG）

格式：`版本 / 日期 / 阶段 / 主要内容 / Commit SHA / 推送结果`

---

## v0.1.0 — 2026-12-07 — S0 初始化

**类型**：初始化建档

**新增**
- 仓库目录体系：`00_学校要求与模板` ~ `08_审核记录` + `source/{frontend,backend,database}`
- 顶层管理文件：`README.md`、`PROJECT_RULES.md`、`PROJECT_STATUS.md`、`EVIDENCE_INDEX.md`、`CHANGELOG.md`、`.gitignore`
- 学校原始资料归档：12 份 Word 模板 + 学校通知 PDF（只读副本）
- 需求基线归档：开题报告正式版、《具体功能.txt》、需求分析文档 v1.1、6 份设计分册
- 格式与进度规范：`论文格式检查清单.md`、`学校时间节点与进度提醒.md`、`资料清单与冲突检查.md`
- 过程证据模板：开发日志、功能实现记录、问题记录、技术决策 ADR、测试记录、论文素材条目、审核记录
- 阶段交付物：`07_阶段交付物/S0_初始化/S0_初始化验收报告.md`

**变更**
- 仓库可见性由 Public 改为 **Private**（含学校材料与个人信息）

**Commit**：`9a4dab2c34070fa40a1caa9858789e932877a305`
**推送结果**：✅ 成功推送至 `origin/work`（2026-12-07）
**回填提交**：`ff1f476`（补齐 S0 报告中的 Commit SHA 与推送结果）

---

## v0.1.1 — 2026-12-07 — S0 规则修正（工作优先级）

**类型**：项目管理原则调整（用户方向纠正）

**核心变化**
- 明确首要任务为**交付一个真正可运行、功能完整、经过测试的系统**
- 学校通知与模板定位为**约束条件与参考依据**，非当前主要交付目标
- 学校表格类材料（选题审批表/任务书/中期检查表等）转入**资料库管理**，仅在用户明确要求时处理，**不阻塞系统开发**

**修改文件**
- `PROJECT_RULES.md`：新增「二、工作优先级（第一原则）」章节；阶段审核章节顺延并标注 S0–S6 服务系统、S7–S9 服务论文；后续章节重编号
- `PROJECT_STATUS.md`：新增「〇、工作优先级」；待办拆分为「开发主线」与「学校事务（不主动执行）」；风险表移除"优先填表"缓解措施，新增"范围膨胀"风险
- `README.md`：「当前最紧要事项」改为「当前工作重心」，按三级优先级表述
- `07_阶段交付物/S0_初始化/S0_初始化验收报告.md`：未完成事项改按性质标注；下一步建议改为优先进入 S1；新增「规则修正记录」对比表
- `00_学校要求与模板/02_格式规范/学校时间节点与进度提醒.md`：改为事项分类（开发主线 / 资料库 / 证据累积），12-11 节点标注为资料库事项
- `00_学校要求与模板/02_格式规范/资料清单与冲突检查.md`：C5/C6 改为"仅在用户要求时编制"，U1 改标为不影响系统开发
- `06_学校过程材料/材料清单与填写状态.md`：12-11 提交包标注为资料库事项

**未变更**
- 技术路线、需求基线（F01–F12 / 14+6 页 / 15 表 / 53 接口）、12 项需求决策、阶段审核制度（仍不可跳过）

**Commit**：`cbd3bac`（规则修正主体）
**推送结果**：✅ 成功推送至 `origin/work`（`ff1f476..cbd3bac`，2026-12-07）
**回填提交**：`8e7e4b2`（补齐本条 Commit SHA 与推送结果）

---

## v0.1.2 — 2026-12-07 — S0 文档一致性修正（ChatGPT 复核响应）

**类型**：文档一致性修正（ChatGPT 复核通过后两项遗留问题）

**修改内容**
1. **用户决策状态三分类**（响应复核意见 1）：
   - `PROJECT_STATUS.md` 第四节重构为 4.1 已确认 / 4.2 待确认 / 4.3 待讨论
   - Q1–Q12 经逐项核对均为用户消息原文决策，保留【已确认】并逐条附用户原文依据；同消息的工作量控制 8 条与方向修正一并归入已确认
   - 新增 P1–P8「待确认」：TabBar 划分、启动引导可选、可选优化清单、AI 上下文注入方案、金额精度、备份格式、S0–S11 划分、53 条接口清单——均为设计团队提出、用户未逐项确认
2. **Git SHA 同步**（响应复核意见 2）：经 `git ls-remote` 核对远端 work = `8e7e4b2`；`PROJECT_STATUS.md` 第五节更新推送链（9a4dab2→ff1f476→cbd3bac→8e7e4b2）；S0 报告补「后续提交」说明；CHANGELOG v0.1.1 补回填行
3. **一致性检查**（响应复核意见 3）：五文件五维度检查完成，修正 README 决策表述、CHANGELOG v0.1.1 回填格式；新增审核记录 `08_审核记录/20261207_ChatGPT_S0规则修正复核.md`

**Commit**：`53cecc0`（一致性修正主体）
**推送结果**：✅ 成功推送至 `origin/work`（`8e7e4b2..53cecc0`，2026-12-07，已 `ls-remote` 核对）

---

## 版本规则

- `v0.x.0`：一个阶段内的里程碑
- `v1.0.0`：系统功能全部通过验收
- 每次推送后回填 Commit SHA，不得留空或填写未验证的 SHA

## v0.2.0 — 2026-12-07 — S3/S4 开发冲刺（前后端工程落地）

**类型**：功能开发（本次为 R1–R4 裁决后的授权自主推进）

**后端（Commit 4842870）**
- Flask3 + SQLAlchemy：15 张表模型与 05 分册 DDL 一一对应；统一响应信封/错误码/分页
- 认证：JWT 双令牌（token_version 失效机制）、注册自动建空间 + 待办分类预置字典（R3）+ 提醒配置
- P1 修复随开发落地：stats 统一 4 条（P1-1）、`/ai/entry/confirm`（P1-2）、`/uploads/image`（P1-3）、`/items/{id}/events` 维修更换登记（P1-4）
- AI 层：DeepSeek 客户端 + 上下文白名单注入 + Prompt 模板 + parse→draft(30min TTL)→confirm 两阶段；无 Key 优雅降级
- 备份：用户空间导出/一次性下载 token/导入 preview→apply（默认 skip、禁未确认覆盖、仅 JSON【R2】）；管理员全库备份/清理/用户管理/分类管理/公告管理
- APScheduler 提醒扫描（增量 10min + 每日 02:00 全量），幂等生成 + PENDING→SENT 流转
- seed.py：建库建表 + admin/admin123 + 11 条全局分类 + 欢迎公告
- 实测通过 15 项：注册/登录/物品 CRUD/维修登记/待办完成/4 条统计/提醒角标/AI 降级/备份导出→预检→导入/管理端概览/公告/分类/上传

**前端（Commit 62ca891）**
- uni-app + Vue3 + Vite（官方 uni-preset-vue#vite 模板）
- 设计系统：低饱和绿 #5E8068 + 米白 #FAF8F3，theme.scss 统一变量，少卡片简约风格
- 用户端 14 页（U01–U14）+ 管理端 6 页（A01–A06）全量实现，AI 两阶段录入组件嵌入物品/待办表单与 AI 助手页
- request 封装：JWT 自动携带、统一信封解析、401 跳登录、统一错误提示、multipart 上传
- `npm run build:h5` 生产构建通过（20 页全部编译成功）；`npm run dev:h5` 运行于 5173 端口

**推送结果**：work 分支 0a15ad3 → 4842870 → 62ca891，均推送成功

## v0.2.1 — 2026-12-07 — AI 真实调用实测与修复（DeepSeek Key 接入）

- 用户提供 DeepSeek API Key（写入本地 .env，不入库），AI 模块完成真实调用实测
- 修复 3 处缺陷：① build_chat_context 使用 MySQL 不支持的 NULLS LAST 语法导致异常被兜底静默吞掉；② PARSE_SYSTEM_PROMPT 缺失输出 Schema 导致模型返回结构无法识别；③ parse() 增加输出格式兼容层
- 优化：上下文关键词未命中时回退全量最近记录；chat() 兜底分支补充异常日志
- 实测（真实调用）：问答 1.4s 返回准确数据+来源标注；parse 抽取置信度 0.85（含保质期换算、补货意图识别）；confirm 入库 source=AI 回查确认
- Commit: d953744（已推送）

## v0.2.2 — 2026-12-07 — 修复登录后首页“服务错误”（真实运行故障）

**故障现象**：H5 登录成功进入首页后弹“服务错误”，首页数据空白。

**真因**：`GET /todos` 的排序使用 SQLAlchemy `.nullslast()`，生成 `ORDER BY ... NULLS LAST`，MySQL 8 不支持（SQL 1064 → 500）。首页原用 `Promise.all` 聚合 4 个接口，`/todos` 失败导致整页 catch，其他已成功的数据也不渲染。

**修改**
- `app/api/todos.py`：改为 `due_at IS NULL, due_at ASC` 的 MySQL 兼容排序
- `app/api/ai.py`：会话列表同类 `nullslast` 隐患一并修复
- `app/__init__.py`：统一请求日志（trace_id/方法/路径/状态码/耗时）、响应头 `X-Trace-Id`、异常日志带 traceback 与 trace_id、异常回滚
- `app/common/response.py`：响应体 trace_id 与请求/日志统一；分页 sort 仅允许真实表字段
- `app/api/auth.py`：抽取统一建空间逻辑；旧账号缺失 FamilySpace 时登录自愈
- `app/api/uploads.py`：增加文件头校验，拒绝改扩展名的伪装图片
- `app/services/reminder_service.py`：提醒去重改用业务周期时间 `next_remind_at`，修复每 10 分钟重复生成
- 前端 `api/request.js`：失败接口输出 URL/状态码/响应/trace_id；错误对象携带定位信息
- 前端 `home.vue`：4 个模块独立加载/容错/重试，单接口失败不再拖垮整页；增加加载与错误态
- `index.html`：补标题与 favicon（消除 404 噪声）

**真实测试**
- API：注册 201、登录 200、`/stats/overview`、`/reminders/unread-count`、`/notices`、`/todos` 全部 200；刷新再次 200；退出后访问 401
- 全量只读接口 20 项全部 200；伪装图片上传被 422 拒绝
- 浏览器（Chrome headless，430×900）：登录→首页（3 物品 / 239.4 元 / 角标 1）→刷新→我的→退出→登录页，API 失败 0、控制台错误 0
- 提醒幂等：连续 3 次全量扫描，活跃提醒数 4→4→4，无新增
- 数据修复：`reminder_bak_20261207` 备份表留档；重复提醒合并后未读 43→1


## v0.2.3 — 2026-12-07 — 逐页回归发现并修复 AI 页遮挡与 AI 录入无法入库

**背景**：首页修复后，用 Chrome 对用户端 12 页 + 管理端 5 页做逐页真实回归（接口状态码、页面文案、截图），并对写操作做真实点击验证。

**发现的真实缺陷**
1. **AI 助手页输入框与"发送"按钮被 TabBar 完全遮挡（H5）**：`.ai-page` 用 `height:100vh`，H5 中 100vh 含导航栏(44px)+TabBar(50px)，页面被撑到 950px，输入栏落在 y=933 的 TabBar 区域内，`elementFromPoint` 命中的是"我的"标签，用户点击发送会直接切页，实际无法输入/发送。修复：高度改 `calc(100vh - var(--window-top) - var(--window-bottom))`，并补 `min-height:0` 覆盖 `.page{min-height:100vh}`；输入栏 `flex-shrink:0`。
2. **悬浮"+"按钮压住 TabBar**：`bottom:60rpx` 未扣 TabBar，改为 `calc(60rpx + var(--window-bottom))`（items/todos 两页）。
3. **AI 辅助录入永远入库失败**：前端取 `aiDraft.id`，后端 parse 返回字段为 `draft_id`，导致 `/ai/entry/confirm` 收到 `draft_id: undefined` → 422「缺少 draft_id」。修复 item-form / todo-form 取值字段。

**回归结果（真实浏览器 + 真实数据库）**
- 用户端 12 页逐页：接口失败 0、控制台错误 0、无错误文案
- 管理端 5 页逐页：接口失败 0，控制台/分类/系统/公告均渲染真实数据
- 写操作真实执行：AI 问答→真实回答"3 件物品"含来源标注；AI 解析→确认入库 `POST /ai/entry/confirm 201` 并跳转详情 id=4（大米/2袋/¥45/有效期2027-12-05/购买记录已写）；手工新建物品 `POST /items 201`；待办 AI 录入确认 201；待办完成 `PATCH /todos/2/complete 200` 且勾选态变更；提醒"已处理" `PATCH /reminders/53/read 200`；管理端分类新增 201、全库备份 201
- 首页流程回归仍全绿（登录→首页→刷新→退出，apiFailures=[]、consoleErrors=[]）
- `npm run build:h5` 构建通过

**说明**：测试期间创建的临时分类已删除；`testuser1` 空间内留有回归用物品/待办数据。

## v0.2.4 — 2026-12-07 — 修复管理端登录被顶回用户登录页 + 管理端角色守卫

**真实缺陷**：直接访问 `/#/pages/admin/login` 时，`App.vue` 的启动守卫用 `getCurrentPages()` 取当前路由，H5 首屏该值为空 → route 为空串 → 判定"未登录且非登录页" → 100ms 后 `reLaunch` 到用户登录页。表现为：管理端登录页被踢走，管理员账号实际登进了用户端首页（能看到"系统管理员的家庭空间"），管理控制台入口形同虚设。

**修改**
- `App.vue`：H5 下改用 `window.location.hash` 判断当前页（`#ifdef H5` 条件编译，不影响小程序/App），登录/注册页判定放宽为 `/login|register/` 正则
- 新增 `utils/auth.js` 的 `ensureAdmin()`：非管理员访问管理页时提示并退回管理端登录页（体验层拦截，真实权限仍由后端 403 保证）
- 管理端 5 页（dashboard/users/categories/system/notices）`onShow` 接入守卫

**实测**
- 直接访问 `/#/pages/admin/login` → 停留管理端登录页（修复前被踢回用户登录）
- 管理员登录 → `/#/pages/admin/dashboard`，`GET /admin/overview 200`，8 项数据真实渲染
- 非管理员身份访问 `/#/pages/admin/users` → 退回管理端登录页
- 用户端登录→首页→刷新→退出仍全绿：apiFailures=[]、consoleErrors=[]
- 未登录直接访问 `/#/pages/items/items` → 回落登录页
- `npm run build:h5` 通过

## v0.2.5 — 2026-12-07 — 替换 H5 不支持的 editable 弹窗，修复 4 处"点了没反应"的入口

**真实缺陷**：`uni.showModal({ editable: true })` 在 H5 端不支持（原生只有 App/小程序支持），H5 下只弹出无输入框的确认框，导致以下入口点了等于没反应：
- 管理端「+ 新建公告」（两步输入标题/正文）
- 管理端分类「重命名」
- 用户端「修改密码」「修改昵称」
- 物品详情「登记维修」「登记更换」

**修改**
- 新增通用组件 `components/prompt-form/prompt-form.vue`：支持多字段（文本/密码/多行）、`@confirm` 回传键值对象，各端表现一致
- `admin/notices.vue`：新建公告改为一次弹窗填标题+正文
- `admin/categories.vue`：重命名改为输入弹窗
- `profile/profile.vue`：修改密码（原密码+新密码双字段）、修改昵称改为弹窗；`user` 由计算属性取 localStorage 改为可响应 `userInfo`，改名后界面立即刷新；空间信息请求改 `silent`，避免管理员（无家庭空间 404）弹错误提示
- `item-detail/item-detail.vue`：维修/更换登记改为"说明 + 金额"两字段弹窗，金额单独校验（不再从文本里正则抠数字）

**实测（真实浏览器点击 + 真实接口）**
- 新建公告：弹窗出现 → 填标题/正文 → `POST /admin/notices 201` → 列表即时出现该公告
- 分类重命名：`PATCH /admin/categories/1 200` → 列表名称更新
- 修改昵称：`PATCH /users/me 200` → 页面昵称即时变为新值
- 登记维修：`POST /items/1/events 201` + `GET /items/1 200`，历史记录新增
- 测试数据已还原（公告删除、分类名还原、昵称还原）
- `npm run build:h5` 通过
---

## v0.5.0 — 2026-12-07 — M1-M3 全系统验收与完善

**类型**：验收 + 缺陷修复 + 文档

**主要提交**
- `49ab007` fix(ui): 去除 .input 的 box-sizing:border-box（真机键盘不弹出根因）
- `83657cc` fix(auth): 管理员不再自动创建家庭空间（恢复已确认角色设计）
- `d87a154` fix(auth): ADMIN 响应 space=null、g.family_id=None 彻底隔离
- `0ccb41b` test(m1): 全站业务验收脚本 105 项全过
- `19586a5` fix(backup)+test(m2): 导入字段校验 + 备份/安全 51 项全过
- `7a3e417` fix(env)+test(m3): 三环境 BASE_URL 方案 + H5 E2E 17 页零报错

**新增**
- `docs/API接口清单.md`（63 条路由，从 Flask url_map 自动提取，与代码一致）
- `docs/系统部署手册.md`（三环境配置/安全清单/备份恢复/测试复现）
- `docs/系统测试报告.md`（本轮 207 项自动化检查汇总）
- 验收脚本：`acceptance_m1.py` / `acceptance_m2.py` / `h5_e2e_m3.js`（可复现、自清理）
- H5 真实浏览器 17 页截图：`ui-upgrade/screenshots/m3-h5/`

**修复**
- 真机键盘不弹出（box-sizing）、管理员家庭空间三处隔离、备份导入字段校验、
  12 页 ensureUser import 缺失、BASE_URL 多端配置

---

## v0.6.0 — 2026-12-07 — 功能完善专项：支出统计/AI填表/图片链路/家庭空间/配置安全

**类型**：缺陷修复 + 交互改造 + 安全加固

**修复**
- 管理员重置密码：临时密码由随机串改为固定 `123456`（随机串真机转抄易错导致登录失败）（09851dd）
- 删除物品后支出金额不变：支出统计口径为 history_record(PURCHASE)，现删除物品联动软删其购买历史、恢复物品精确还原；存量已删物品的 3 条历史已补齐联动（bb10da8）

**改造（AI 辅助录入两阶段语义纠正，bc1c683）**
- 物品/待办表单：AI 解析结果**填入主表单**而非直接调确认接口入库；用户逐项修改后走统一"保存"按钮（普通创建接口，source=AI）
- category 名称→category_id 映射；日期归一 YYYY-MM-DD、金额/数量数值化，杜绝 422/500
- 再次解析时表单已有输入→弹窗明确覆盖策略（覆盖 / 仅填空白）
- AI 未识别字段保持空白/默认；image_url 永不被 AI 触碰；解析失败保留已填内容
- 编辑模式隐藏 AI 区；后端 /ai/parse 惰性清理过期 PENDING 草稿（生命周期 PENDING→CONFIRMED/EXPIRED）

**新增（家庭空间轻量管理，216ec85）**
- 后端 PATCH /users/me/space：仅 name/description，owner 不可变，ADMIN 403（实测）
- 前端 space.vue 详情页（名称/创建时间/状态/物品数/待办数/编辑）+ 个人中心入口

**加固（图片链路 eba02bb + 配置安全 4eef905）**
- 更换图片清理旧上传文件（引用保护，防无主文件）；图片响应 Cache-Control + nosniff
- 后端生产启动强制校验 SECRET_KEY/JWT_SECRET_KEY/DB_PASSWORD 环境变量
- 前端 LAN_HOST/PROD_API/DEFAULT_MODE 移入 .env；构建期占位域名/缺配置拦截（实测生效）；仓库确认无 .env 被跟踪

**测试**
- acceptance_m1 105/105、acceptance_m2 51/51、H5 E2E 17 页 0 控制台错误
- 真实 API 回归：支出联动（建/删/恢复）、AI 解析不写库、图片上传/穿越/超限/换图/重启、空间权限
- 多端构建：build:h5 ✅ / build:mp-weixin ✅ / uni build -p app-android 资源包 ✅（APK 需 HBuilderX，未打包）

**提交链**：`09851dd → bb10da8 → bc1c683 → eba02bb → 216ec85 → 4eef905 → 5fcecd5`（均推送 origin/work）

---

## v0.6.1 — 2026-12-18 — 用户端空状态插画素材

**类型**：界面素材补充 + GitHub 参考状态同步

**新增**
- 三张已审核插画：`home-empty-todo.png`、`ai-empty-chat.png`、`items-empty.png`，统一归档到 `source/frontend/app/src/static/illustrations/`
- `ui-upgrade/illustrations/PROMPTS.md`：8 张图的完整独立提示词，网站无上下文时复制一段即可生成一张
- `ui-upgrade/illustrations/raw/`：保留 AI/物品原始大图，前端使用 1024px 优化版

**文档同步**
- README 将“用户端空状态插画素材体系”列为当前执行首项，并明确页面尚未接入
- PROJECT_STATUS 同步当前执行首项与待办首项
- EVIDENCE_INDEX 新增 E-V01~E-V05
- `.gitignore` 排除 `*.miora` 工具临时文件与误生成重复截图目录

**未做**
- 尚未修改任何 Vue 页面；插画只是完成生成、审核、归档，未做页面接入与 H5 回归

**Commit**：`ea51d48`
**推送结果**：✅ `ea51d48` 已推送至 `origin/work`（2026-12-18；远程核对链 `7b75762..5ef03b8`）

---

## v0.6.2 — 2026-12-18 — 风格 C 视觉资源套包全量替换接入

**类型**：视觉资源整体替换 + 页面接入（不涉及业务逻辑变更）

**资源替换**
- 将 `family-life-assistant-style-c-v1.zip`（风格 C：低饱和磨砂轻立体静物风）静态资源全量替换进 `source/frontend/app/src/static/`
  - 24 张业务插画/头图/默认封面/头像（首页 hero、登录/注册主视觉、各页空状态、AI 头像、家庭空间 hero 等）
  - 228 张参数化线性图标（icons/）、10 张 TabBar 图标、logo.png（512² 替换旧 72² 占位）、favicon-32x32.png
  - 多端 App 图标切图（iOS/Android/Web）保留在交付包，打包时按需取用；原始 17MB zip 按 .gitignore 排除不入库
- `empty-state.vue` 升级支持 `image` 属性展示插画；`theme.scss` 升级 v3 设计系统（新增 `$shadow-clay-tile` 等变量）
- `index.html` favicon 改用 `/static/favicon-32x32.png`；21 个页面完成资源路径接入（纯资源替换，业务代码零改动）

**关键保护（taste-os 视觉审核 + 业务回归）**
- 替换前逐一 diff 确认所有页面差异仅为资源路径，AI 填表（解析→填表→统一保存）、权限守卫（ensureUser 13 页）、三环境配置守卫均完整保留
- 真机键盘 P0 修复注释补回完整表述（禁止给 `.input` 加 `box-sizing:border-box`，ADB 实测定位），防止 box-sizing 回归
- theme.scss 以包内 v3 为基底但保留真机修复注释；item-form/todo-form 因内容零差异还原原始版本，避免换行符噪音

**测试**
- `verify_stylec_assets.js`（新建）：15 页真实浏览器验证，每页检索 `/static/` 图片 naturalWidth，破图 0、控制台错误 0；截图 15 张存 `ui-upgrade/screenshots/stylec-assets/`
- H5 生产构建 `npm run build:h5` 通过（仅 Sass 弃用警告）
- 后端回归 M1 105/105、M2 51/51（资源替换未触碰后端）
- 视觉审核（taste-os tells 红线）：无渐变滥用/玻璃面板/emoji 图标/文字水印，配色严格遵循令牌，插画语义贴合页面

**说明**
- 曾有一轮验证脚本因 hash 路由注入时序产生"假通过"（15 张截图 13 张相同），已用 `evaluateOnNewDocument` 预置登录态修正，重跑确认 14 个不同页面真实渲染
- 截图 login 因已登录被守卫重定向到首页（预期行为）

**Commit**：`7f6c286`（70 文件，638 insertions / 151 deletions）
**推送结果**：✅ `7f6c286` 已推送至 `origin/work`（2026-12-18；远程核对 `3006f70..7f6c286`）

---

## v0.7.0 — 2026-12-18 — 首页贴近预览图重做 + 自定义胶囊 TabBar

**类型**：UI 改版（首页视觉向用户提供的 AI 预览图对齐）

**背景**
- 用户反馈：风格 C 资源虽 100% 换上（MD5 逐张核对一致），但首页整体观感仍与 AI 生成的预览效果图有差距
- 结论：预览图是**整屏 UI 效果图**（含布局/卡片/胶囊/宫格），项目此前只换了素材、未改页面骨架

**改动**
- `pages/home/home.vue` 重写首页骨架，贴近预览图：欢迎行（标题+圆形头像）→大横幅（书架/绿植/时钟场景+标题+3 胶囊统计：已登记/今日待办/临期）→搜索框+扫码按钮→6 宫格分类（厨房用品/衣服服饰/医药急救/五金工具/证件档案/食品干货）→今日待办→临期预警胶囊→AI 生活助手横幅。数据仍走原有真实接口（`apiStatsOverview`/`apiTodos`），容错逻辑保留
- 新增 `components/custom-tabbar/custom-tabbar.vue`：5 项自定义 TabBar，选中项为浅绿胶囊底（#EEF2EC）+绿色图标，自动识别当前页；`pages.json` tabBar 加 `custom:true`；5 个 tab 页显式注册；`App.vue` 用 `#ifdef H5` 隐藏 H5 原生 tabbar（小程序/App 端 custom 自动隐藏）
- 首页 6 宫格/搜索框点击带 `homePreFillKeyword` 跳转物品页，`items.vue` onShow 读取并预填搜索框后清除

**素材状态（待用户生成）**
- 新素材清单+逐张提示词已写入 `ui-upgrade/illustrations/HOME_PREVIEW_ASSETS.md`（A1 横幅 + A2~A7 六个分类立体图标 + A8 可选 AI 气泡）
- 由用户自行生成后打包发回，当前 6 宫格图标先用现有线性图标占位；到位后替换 `home.vue` categories 的 icon 路径即可

**测试**
- `verify_home_redesign.js`（新建）：首页专项浏览器验证——大横幅标题/3 胶囊真实数据、6 宫格、TabBar 胶囊态（选中背景 rgb(238,242,236)）、破图 0、控制台错误 0
- 5 个 tab 页逐一验证：选中态正确、原生 tabbar 均已隐藏、破图 0、错误 0
- 6 宫格跳转验证：点击"厨房用品"→跳 items→搜索框预填"厨房"→storage 消费清空
- `npm run build:h5` 与 `npm run build:mp-weixin` 均构建通过（仅 Sass 弃用警告）
- 验证截图：`ui-upgrade/screenshots/home-redesign/`（home-viewport.png / home-redesign.png）

**Commit**：`b522243`（v0.7.0 主体，16 文件）+ `3fb9ce6`（清理冗余截图）
**推送结果**：✅ 已推送 `origin/work`（2026-12-18，`49e0e83..eb8bc67`）；用户授权后 `main` 同步快进至 `eb8bc67`

---

## v0.7.1 — 2026-12-18 — TabBar 毛玻璃质感

**改动**
- 用户提供参考：`E:/Anything/AnywhereWifi/adol_plan_...(网络加速后台)` 的玻璃视觉。精确定位其玻璃实现在 `.floating-savebar`：`#fffffff2` 半透明 + `backdrop-filter:blur(8px)` + 顶细线 + 柔和投影
- `components/custom-tabbar/custom-tabbar.vue`：bar 本体改为毛玻璃（`rgba(255,255,255,0.86)` + `blur(20px) saturate(160%)` + 半透明顶边 + 柔和投影）；选中胶囊改为半透明玻璃绿（`rgba(224,236,224,0.72)` + blur + 白色描边），统一透明描边避免尺寸跳动。保留预览图的胶囊选中态
- 多端兼容：backdrop-filter 带 `-webkit-` 前缀，H5 dev 探测生效（barBg/barBackdrop/胶囊 bg 均符合预期），原生 tabbar 仍隐藏

**测试**：首页专项验证 0 破图 0 错误；H5 与微信小程序构建通过；截图 `ui-upgrade/screenshots/home-redesign/home-glass.png`
**推送结果**：✅ 已随 `work` 推送至 `origin`（`eb8bc67`，2026-12-18）；`main` 已同步快进

---

## v0.8.0 — 2026-12-18 — 首页 7 张生成素材接入（banner + 6 分类立体图标 + AI 气泡）

**改动**
- 用户用 Gemini 生成的 7 张图经检查后接入（`cat-tools.png` 首次误存为 `cat-documents.png` 副本，已要求重生并替换为正确的扳手+螺丝刀图标）
- 压缩落盘到 `src/static/illustrations/`：`home-banner-scene.png`（1344×756）、`cat-{kitchen,clothing,medicine,tools,documents,food}.png`（512×512）、`ai-helper-bubble.png`（256×256 透明）
- `pages/home/home.vue`：
  - 6 宫格分类图标由线性图标占位 → `/static/illustrations/cat-*.png`（112rpx，去底框直接显示立体图标）
  - 大横幅背景 → `home-banner-scene.png`（16:9 全幅 `cover`，高 386rpx），标题限宽 50%、3 胶囊竖排落左侧留白区
  - AI 横幅气泡 → `ai-helper-bubble.png`（替换原 sparkles 图标+白圆底）
  - 旧 `home-hero-bg.png` 不再被首页引用（保留文件不删）

**测试**
- `verify_home_redesign.js`：6 宫格/横幅/AI 气泡破图 0、控制台错误 0、TabBar 胶囊态正常
- 首页视口 + 下半屏截图：`ui-upgrade/screenshots/home-redesign/home-glass.png`、`home-lower.png`
- `npm run build:h5` 与 `npm run build:mp-weixin` 均构建通过

---

## v0.9.0 — 2026-12-19 — 首页贴近参考图细节打磨（第二轮）

**参照**：用户提供的 AI 效果图（Clipboard_Screenshot）。逐项对照后修正以下差距：

- **大横幅**：3 个统计胶囊由竖排改**横排一行**落在横幅底部；标题字号 42rpx/700；横幅高 350rpx；背景 16:9 场景图 `cover`
- **搜索行**：搜索框与扫码按钮由白底带阴影 → 浅米色 `#F2EFE8` 无阴影；扫码角标改灰（`$color-text-sub`）
- **欢迎行**：副标题图标 home → map-pin；标题 46rpx/700；头像描边改暖米色
- **今日待办**：标题挪进卡片内（`.card-title`）；勾选框由圆形改**圆角方形**（10rpx）；右侧显示时间（当天 HH:mm，否则 MM-DD）；去掉优先级 tag 与"查看全部"链接；`shortTime()` 格式化
- **临期预警**：改为按真实临期物品渲染（新增 `apiItems({expiry_soon_days:7})`）：首颗实心红底白字「鲜牛奶（剩 1 天过期）」+ 次颗白底「待办 1 项」；`expiryText()` 计算剩余天数
- **AI 生活助手**：副标题改深绿胶囊 `#4E7A62`（sparkles 白图标 + 白字）
- **TabBar**：由通栏底部条改**悬浮圆角胶囊**（左右 24rpx、底 18rpx、radius 999rpx），保留毛玻璃
- **首页导航栏**：`pages.json` home 设 `navigationStyle: custom` 隐藏绿色"首页"标题栏，`.home` 加 `var(--status-bar-height)` 安全间距

**测试**：`verify_home_redesign.js` 破图 0、错误 0；5 个 tab 页逐一验证（active 正确、原生 tabbar 隐藏、破图 0、悬浮 radius=572.76px、left=13.76px）；H5 与微信小程序构建通过；截图 `home-glass.png` / `home-lower.png`

---

## v0.9.1 — 2026-12-19 — 修复非 H5 端双 TabBar 叠条

**问题**：用户反馈底部出现 2 个 bar。H5 端实测（首页/物品/待办/AI/我的 5 页 + 连续切换）始终只有 1 个悬浮 `cust-tabbar`，原生 `uni-tabbar` 均为 `display:none`；问题出在非 H5 端（App/小程序）：隐藏原生 tabBar 的 `uni-tabbar` CSS 只在 `#ifdef H5` 中生效，原生栏与自定义栏叠成两条。

**修复**：`components/custom-tabbar/custom-tabbar.vue` 在 `created` 与 `mounted`（80ms 后）加 `#ifndef H5` 的 `uni.hideTabBar({ animation: false, fail })` 兜底隐藏原生 tabBar（小程序 custom:true 已自动隐藏，重复调用 fail 静默忽略）。

**测试**：H5 五页 + 连续切换 tab 均 visible=1；H5 与微信小程序构建通过。


---

## v0.10.0 — 2026-12-19 — 实心圆润 TabBar 图标（AI生成）+ 滑动胶囊动效 + 遮挡修复 + 首页压到一屏

**1) TabBar 图标重做（10 张，实心圆润风格，对齐参考图）**
- 通道：`gen_image.py` → `https://image.a-j.app` 模型 `gpt-image-2.6-sunburst`（该网关无 Gemini 图像模型；探测 5 个 Gemini 名均返回“不支持的图片模型”）
- 提示词：按 AI 图像提示词工程师方法论（主体/风格/几何/构图/技术/负向五层）重写为纯文本自主版，存 `G:/work_buddy/temp/tabbar_prompts.json`；只生成灰态 5 张（首页房子/物品档案盒/待办勾选日历/AI问答双气泡/我的头像）
- 后处理：纯白底→透明（按覆盖率保留抗锯齿）、裁到字形、等比归一到 173px（192×192 画布）、统一精确主题色；灰 `#9AA69C`、绿 `#5E8068`（由灰版精确调色，形状一致）；替换 `src/static/tabbar/` 同名 10 文件

**2) TabBar 动效（`components/custom-tabbar/custom-tabbar.vue`）**
- 新增滑动胶囊 `.ct-indicator`：位置用 5 个 CSS 类 `ct-ind-0..4`（rpx 在 CSS 里才会被编译；写在行内样式 H5 失效），`left` 0.34s 弹性缓动（带轻微过冲）
- 5 个 tab 页显式传 `:tab-index="0..4"` 驱动（H5 切回已访问页会复用/缓存组件实例，prop+watch 最稳）；页面 `onShow` 广播 `uni.$emit("tabbar-show", idx)`，TabBar 监听后从“上一 tab 位置”滑入 —— 首次进入、切回缓存的页都有位移动效
- 图标双层交叉淡入 + 选中图标 `ctPop` 弹入（0.7→1.08→1）+ 按压 `scale(.92)` 反馈；支持 `prefers-reduced-motion`

**3) 悬浮 TabBar 遮挡修复**
- `theme.scss .fab`：`bottom: calc(60rpx + var(--window-bottom))` → `calc(170rpx + env(safe-area-inset-bottom))`（避让 130rpx 悬浮栏，留 40rpx 间隙）
- `ai.vue .ai-page` 底部留白 118→146rpx；items/todos 140→160rpx；home 150→160rpx；profile 150→162rpx

**4) 首页压缩到一屏**（430×932 实测）
- 总高 1114→994px；内容底部（通知栏）850→839px < TabBar 顶 857px：首屏完整可见（欢迎行/横幅/搜索/6宫格/待办/临期/AI/公告）
- 横幅 350→300rpx、头像 88→76rpx、搜索行/扫码 84→76rpx、6宫格 gap18→12 + 卡片 padding 24/20→14/10 + 图标 112→96rpx、卡片 padding 28→22rpx、待办行 14→10rpx、AI 横幅 padding 26→20rpx + 气泡 104→92rpx、公告带 22→16rpx + 下边距 12rpx

**测试**
- `scripts/verify_tabbar_redesign.js`（新增）：首页 scrollH 994 / 通知栏 bottom 839 / TabBar top 857；TabBar 内 10 个 `<img>` 全部加载、破图 0、控制台错误 0
- 动效采样（每 40ms 取胶囊 left）：首次切物品 20→99→101→99→98（过冲回弹）、切待办 98→178→176、切回物品 176→96→98、切回首页 98→18→20 —— 4 次切换均有位移
- 遮挡：items/todos FAB bottom 835 < bar 857（22px 间隙）；ai 输入栏 bottom 792 < 857；5 页 active 正确、错误 0
- 截图：`ui-upgrade/screenshots/home-redesign/home-v10.png`、`items-v10.png`、`todos-v10.png`、`ai-v10.png`
- `npm run build:h5` 与 `npm run build:mp-weixin` 均通过

---

## v0.10.1 — 2026-12-19 — 全站顶栏统一（深绿压头 → 奶白底墨绿字）

**背景**：首页已改自定义极简顶区 + 奶白留白体系，其余 15 页仍是默认深绿导航栏 `#486653` 白字（pages.json globalStyle），整体断档。

**改动**
- `src/pages.json` globalStyle：`navigationBarBackgroundColor #486653 → #F7F5F1`；`navigationBarTextStyle white → black`
- `src/App.vue`：原生标题字重 500→600；`#ifdef H5` `uni-page-head .uni-page-head { color: #2F3A33 !important }` 把标题字色收到墨绿
- 首页（custom 顶区）不受影响；管理端页面同走 globalStyle（管理端登录本来 custom）

**测试**
- 新增 `scripts/verify_navbar_unify.js`：10 页（home/items/todos/ai/profile/stats/reminders/space/item-detail/backup）→ 10/10 PASS：原生页 bg=rgb(247,245,241)、color=rgb(47,58,51)、weight=600；home 无原生头；全页破图 0、控制台错误 0
- 截图：`ui-upgrade/screenshots/navbar-unify/`（home/items/todos/stats/profile/space）
- `npm run build:h5`、`npm run build:mp-weixin` 通过

**v0.10.1 追加 — 物品页效果图（对标）**
- 新增 `ui-upgrade/illustrations/GEMINI_ITEMS_MOCKUP_PROMPT.md`（物品页样机提示词，依赖项目上下文+首页定稿；含使用要点/硬约束/回退纠偏句）
- 用生图网关 `gpt-image-2.6-sunburst`（1024×1536）实出一张：`ui-upgrade/illustrations/mockups/items-mockup-v1.png`（+ 原样提示词 `items-mockup-v1.prompt.txt`）
- 审核：中文标签全部正确；只含真实功能（标题计数/搜索/分类胶囊/正常物品-回收站/物品卡/FAB/TabBar）；无手机壳/状态栏/暖黄滤镜；背景接近 #F7F5F1 平光。偏差：TabBar 图标被画成线描（以我们已实现的实心图标为准）；第 4 卡金额被 FAB 遮住（真实页面底部有 160rpx 留白）。
- 待做（复刻清单见下轮）：物品页改自定义顶区（大标题"物品"+ 计数副标题 + 右侧回收站圆按钮，需 navigationStyle custom）、卡片微调（112rpx 浅绿图标砖 + 临期日期暖金）、其余保持现状
