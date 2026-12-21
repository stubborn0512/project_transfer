# 项目状态（PROJECT_STATUS）

> 每次提交后必须更新本文件。最后更新：2026-12-21（**S6 全链路运行、自动排错、回归测试与成品交付**：隔离全链路 208/208、SQLite 回归 28/28、隔离库旧验收 105/105 与 51/51、H5 构建与真实浏览器逐页 0 错误、微信构建 21 页/5 Tab/46 项检查通过并清缓存真实登录重拍 21 页截图；9 张缺失素材接入 12 个页面；一键启停/自检脚本与部署手册重写。代码在 `work` 分支，**未合并 `main`**，等待用户验收。下方历史记录仅代表各自当时版本。）

## S6 全链路运行、自动排错、回归测试与成品交付（2026-12-21 最终）

### 1. 运行环境与安全边界

- 正式库 `family_assistant`：仅只读检查（15 张业务表与 ORM 模型逐列核对一致；库中多出的 `reminder_bak_20261207` 为历史备份表）；未清空、未覆盖、未删除真实用户数据、未禁用/重置真实用户密码。正式后端 5000 在修复后已重启加载最新代码（`http://192.168.9.175:5000/api/v1/health` 实测 200，微信端可经局域网访问）。
- 隔离测试环境：新建 MySQL 库 `family_assistant_s6test`（`DB_NAME=family_assistant_s6test seed.py` 初始化：15 张表、管理员、11 个全局分类、1 条公告）；隔离后端 `127.0.0.1:5001`（`DISABLE_SCHEDULER=1`、`UPLOAD_DIR`/`BACKUP_DIR` 指向临时目录）。所有写入型、破坏性测试仅在本隔离库进行。
- 本机工具链：Python 3.13.14（venv）、Node v22.23.4 / npm 10.9.9、MySQL 8.0.32、Chrome、微信开发者工具（CLI `wechatide` 登录有效）。

### 2. 发现并修复的 Bug（现象 → 根因 → 修改 → 验证）

| 编号 | 级别 | 现象 | 根因与修改 | 验证 |
|---|---|---|---|---|
| B1 | P0 | 集成测试首轮 30+ 请求全部 401 | `common/auth.py` 的 `issue_tokens` 让 access 与 refresh 共用同一 `jti`，刷新时撤销旧 refresh 的 jti 连带把当前 access 加入黑名单。改为两令牌各自生成独立 jti | 新增断言“刷新后旧 access 仍可访问 /items”；208 项集成通过 |
| B2 | P1 | `PATCH /todos/<id>` 置 COMPLETED 不写完成时间/历史、不取消提醒；COMPLETED→CANCELLED 反而重建提醒；已取消待办被扫描任务重新生成提醒 | 状态流转分散且条件错误。新增 `_apply_status_transition`（PATCH、`/complete`、创建即完成统一走同一路径）：COMPLETED 写 `completed_at` + `TODO_COMPLETE` 历史 + 取消提醒；CANCELLED 取消提醒；从 COMPLETED/CANCELLED 恢复为 PENDING/IN_PROGRESS 时重建提醒。`generate_todo_reminder` 仅对 PENDING/IN_PROGRESS 生成；`reminder_jobs` 全量/增量扫描同样只取 PENDING/IN_PROGRESS | `regression_isolated` 28 项 + 集成第 4 节（PATCH 完成、幂等、取消无提醒、重开重建） |
| B3 | P1 | 提醒配置 `enabled=false` 仍生成提醒 | `_config_lead_days` 在关闭时回退默认提前天数继续生成。新增 `_type_enabled` 并在 `generate_item_reminders`（ITEM_EXPIRY / WARRANTY_EXPIRY / CONSUMABLE_REPLACE）与 `generate_todo_reminder` 中检查；`PATCH /reminders/config` 严格校验 body/对象/`lead_days`(0..36500)/`enabled` 布尔 | 回归新增“通过接口关闭配置后不再生成提醒”；集成通过 |
| B4 | P1 | 修改物品金额/日期/名称后支出统计不变；修改条码可与其他物品重复 | 物品更新未同步 PURCHASE 历史、未查重 barcode。新增 `_sync_purchase_history`（create/update/AI confirm 同步创建/更新/软删 PURCHASE 历史）；更新时 barcode 重复返回 409 DUPLICATE | 回归新增 `test_item_update_syncs_purchase_history_and_barcode`；集成核对支出统计 |
| B5 | P1 | 耗材只填 `is_consumable=true + replacement_cycle_days` 时 `next_replace_date` 为空，不产生更换提醒（流程 C 断裂） | 新增 `_sync_replace_schedule`：未显式给 `next_replace_date` 时按 `last_replaced_date or purchase_date or today + replacement_cycle_days` 推导；非耗材无显式值时清除；物品 create/update 与 AI confirm 调用 | 回归新增 `test_consumable_cycle_autocomputes_next_replace_and_reminder`；集成第 3 节 |
| B6 | P1 | AI 确认入库对“原始草稿 fields 原样回传”返回 422（`is_consumable 必须为布尔值` / `优先级取值不合法`） | DeepSeek 返回 fields 中未识别字段为 `null`（如 `is_consumable:null`、`priority:null`），`_apply_fields` 把显式 null 当非法类型。`ai.py` confirm_entry 两个分支把顶层 `None` 视为“未识别/不设置”过滤后再入库（`confirmed_payload_json` 保留原 payload）；S6 脚本改为原样回传草稿 fields 覆盖该场景 | `s6_integration_test` 208/208（物品/待办均原样回传）；隔离库 `acceptance_m1.py` 由 99/105 提升至 105/105 |
| B7 | P1 | 管理员账号可被用户管理接口禁用或重置密码 | 原仅禁止操作自己。改为显式拒绝 `role == "ADMIN"`（422）；`_admin_download_tokens` 增加 `user_id` 归属校验 | 回归新增 `test_admin_input_validation_and_role_protection`；集成第 9 节 |
| B8 | P2 | `GET /history?target_id=abc`、`date_from=bad` 返回 500 | 直接 `int()`/字符串比较。改为 `parse_integer` 与 `date.fromisoformat`，非法 422；`record_type` 白名单；`date_from > date_to` 422 | 回归扩充非法参数断言；集成第 6 节 |
| B9 | P2 | `GET /stats/overview` 的 `month_expense` 把未来月份历史也计入 | 原只过滤 `>= month_start`。增加 `< next_month_start` 上界 | 回归新增 `test_overview_expense_excludes_next_month`；集成统计对账 100 元（不含上月 50、下月记录） |
| B10 | P2 | 提醒列表 `level` 过滤结果与派生级别不一致；非法 status/type/level 未拒绝 | 统一用 `coalesce(next_remind_at, remind_at)` 与 `reference >= now` 口径；非法枚举 422；`PATCH /reminders/<id>/read` 校验 body 对象、action 仅 `cancel`/空 | 回归新增 `test_reminder_level_filter_matches_derived_level`；集成通过 |
| B11 | P2 | 管理端多处类型异常 500：清理 `days="x"` / `target="bogus"`、分类 `name={}` / `sort_order="x"`、公告标题非字符串 | 先校验 `target` 白名单再 `confirm` 再 `parse_integer(days, 1..3650)`；分类/公告全量类型与长度校验；分类仅全局分类可改删（被引用分类时物品置未分类）；`create_category` flush 后记录真实 target_id | 回归新增 `test_admin_input_validation_and_role_protection`；集成第 9 节 |
| B12 | P2 | 过期公告详情仍可访问 | `get_notice` 增加 `expires_at <= now → 404` | 回归新增 `test_expired_notice_detail_not_found` |
| B13 | P2 | `PATCH /users/me`、`/users/me/space`、`/reminders/<id>/read`、`/reminders/config` 类型异常 500 | 统一 body 对象/类型/长度/枚举校验；phone/email 唯一校验；`avatar_url` 仅允许 `/uploads/` 或 http(s) | 集成第 2/9 节与回归非法参数断言 |
| B14 | P2 | 物品列表 `sort` 可传任意值 | 白名单 7 个字段 + `asc/desc`，非法回退 `updated_at desc`（空值后置） | 集成 `sort=name:asc` 与非法 sort 回退 |
| B15 | 安全 | 旧验收脚本 `acceptance_m1.py` / `acceptance_m2.py` 硬编码数据库密码与管理员口令，并默认直连正式库 5000 | 改为从 `backend/.env` 与环境变量读取；新增隔离守卫（`DB_NAME` 必须含 `test`、`BASE_URL` 不可为 `:5000`、管理员凭据必须由 `ADMIN_USERNAME`/`ADMIN_PASSWORD` 提供，否则拒绝运行）；M2 恶意备份断言更新为当前契约（预检即 400 `code=5002` 不落库；全新用户 B 仅分类/提醒配置同名冲突，物品/待办/历史无冲突） | 隔离库运行：m1 105/105、m2 51/51；守卫测试（默认正式库配置）被拒绝；S6 脚本管理员凭据亦改为环境变量提供（无凭据时守卫拒绝） |
| B16 | 脚本 | `deploy/start_all.bat` 启动后端后 0 秒即自检，误报 `[FAIL] 后端服务 :5000`；且输出误走“Services are not fully ready”失败提示分支 | ① 原 `timeout /t 10` 在 Git Bash PATH 下命中 GNU timeout（报 `invalid time interval '/t'`）导致等待立即失效 → 改为 `check_env.py --wait 60` 轮询等待后端 health（code=0）与 H5 :5173 就绪（最多 60 秒）后再完整检查；② `if "%CHK%"=="0" (...)` 块内 echo 文案含未转义右括号 `(…wechat)` 提前关闭块导致 `else` 分支误执行 → 文案改为无括号 | 修复后 `stop_all.bat` → `start_all.bat` 实测：预检 10 PASS；完整检查 **12 PASS / 0 WARN / 0 FAIL**；打印 `Started successfully` 与访问地址；5000/5173 均 HTTP 200 |

### 3. 回归与构建结果（均为修复后最新代码实测）

| 项目 | 命令/方式 | 结果 |
|---|---|---|
| 隔离 SQLite 回归 | `venv\Scripts\python.exe scripts\regression_isolated.py` | **28 tests OK**（1.436s） |
| S6 集成（隔离 MySQL 5001） | `DB_NAME=family_assistant_s6test BASE_URL=http://127.0.0.1:5001/api/v1 ADMIN_USERNAME=admin ADMIN_PASSWORD=<隔离库管理员密码> venv\Scripts\python.exe scripts\s6_integration_test.py`（脚本不保存口令；无管理员环境变量或非隔离目标时拒绝运行） | **208/208 通过，0 失败**（10 节：健康、认证权限、物品 CRUD/上传/历史/提醒/回收站、待办状态机、统计对账、历史查询、真实 DeepSeek AI、备份恢复、管理后台、改密登出） |
| M1 旧验收（隔离库） | `DB_NAME=... ADMIN_USERNAME=... ADMIN_PASSWORD=... acceptance_m1.py` | **105/105 PASS** |
| M2 旧验收（隔离库） | 同上 `acceptance_m2.py` | **51/51 PASS** |
| 前端 H5 生产构建 | `npm run build:h5` | `DONE Build complete.`，产物 `source/frontend/app/dist/build/h5`（index.html + assets + static） |
| 环境自检 | `deploy/check_env.py`（一键启动后的 5000+5173 在线状态） | **12 PASS / 0 WARN / 0 FAIL** |
| 一键脚本 | `deploy/stop_all.bat --no-pause` → `deploy/start_all.bat --no-pause` | stop 终止 4 个项目进程并释放 5000/5001/5173；start 预检 10 PASS → 拉起 5000 与 5173 → 轮询等待就绪后完整自检 **12 PASS / 0 FAIL**，输出 `Started successfully` 与访问地址（修复等待逻辑与批处理分支后复测，详见 B16） |
| H5 真实浏览器（Chrome + puppeteer，375×812，隔离库 5001） | 真实登录 `s6demo_35786` 与管理员，逐页截图 14+ 张（本地 `temp/s6_runtime/h5-shots`，不入库） | 登录→home→items→todos→profile→item-form→backup→space→stats→管理端 5 页；**console error 0 / pageerror 0 / ≥400 API 0** |
| 微信构建 | `node source/miniprogram-1/build-wechat.cjs` | 21 页 / 5 Tab / **46 项静态检查通过**、errors 空；raw 8,537,924 → final 1,635,483 字节、embeddedBackgrounds 2 |
| 微信运行（清缓存后） | `cleanCompileCache` → `simulator_refresh` → 真实表单登录 `testuser1` / 管理员 → 逐页 `currentPage` 校验 → 重拍 21 页截图（340×764） | 21 页路由逐一核对通过；物品详情由真实 `.item-card` 点击进入（`id=5`）；管理控制台 `.logout` 按钮退出回到登录页；`01-login.png` 为空字段；console `grep -i error` 空；network **101 个响应全部 200**（含 /auth/login、/auth/logout、/users/me/space、/stats/*、/todos、/reminders、/history、/admin/overview、/admin/users、/admin/categories、/admin/logs、/admin/notices；另 68 个 `/SdkReport` 为开发者工具自身请求） |
| 图片/素材校验 | 9 张新素材复制到 `src/static/illustrations/`；21 页 Vue/SCSS 编译检查 0 错误；静态图标引用缺失 0 | 全部通过 |

### 4. UI 素材接入与页面修正（阶段六）

- 9 项缺失素材（`ui-upgrade/missing-assets-2026-12-21/final/` 生成）已接入：`leaf-sprig-bottom.png`（login、register 左下叶片）、`profile-top-bg.png` + `profile-leaf-sprig.png` + `default-avatar.png`（profile 顶部房屋背景/叶片/默认头像）、`space-house-icon.png`（space 手绘房子）、`backup-import-folder.png`（backup 虚线选择区文件夹插画）、`admin-database-3d.png`（admin/system 立体数据库）、`todos-overview-decor.png`（todos 概览装饰）、`admin-dashboard-top-arc.png`（admin/dashboard 顶部弧形整页重写为 8 KPI + 4 导航 + 独立退出按钮）、`admin-login-bg.png`（admin/login 背景）；`admin-shield-logo.png` 增加圆形裁切。
- 页面修正：`admin/users.vue` 紧凑单行列表（头像/昵称@账号/状态与注册时间/纵向两枚小按钮）；`profile.vue` 去除重复“我的”标题、顶部插画、底部留白 230rpx→330rpx（滚动到底退出按钮完整可见，已截图验证）；`items.vue` 分类胶囊图标（`categoryIcon`）、右侧排序按钮（默认/名称/金额/有效期，`sort=field:dir`）、分类占位图映射（日用品/清洁等改用 `default-item-cover.png`，不再错用扳手图）；`backup.vue` 导出/导入面板图标、深绿实底选中态、虚线上传区 + 文件夹插画 + 说明行；`item-form.vue` 字段标签图标列 + AI 卡片叶片；`todos.vue` 概览装饰图与底部留白；`space.vue`、`login.vue`、`register.vue`、`admin/login.vue`、`admin/system.vue` 图片接入。
- 约束遵守：**首页与公共 TabBar 未重做**；未使用整页效果图作为背景；保留品牌色与全部业务逻辑。AI 逻辑、表单校验、接口调用均未改动。
- H5 与微信两端截图均由本轮代码生成：H5 截图仅保存在本地临时目录（不入库）；微信 21 页截图已覆盖 `ui-upgrade/page-renders-2026-12-21/` 并更新 `capture-status.json`（9 行管理员账号身份以灰块遮盖，原图在 gitignored 的 `ui-upgrade/screenshots/private-page-renders/admin-users-2026-12-21.png`）。

### 5. 成品交付与文档

- 新增 `deploy/check_env.py`（只读环境自检，不打印密钥）、`deploy/start_all.bat`（预检→停旧→启动后端 5000 + H5 5173→完整自检）、`deploy/stop_all.bat` + `deploy/stop_all.ps1`（仅终止本项目路径/端口标记进程）；保留 `deploy/start_backend.bat`。
- 重写 `source/backend/.env.example`（补充 `AI_CHAT_TIMEOUT`、`UPLOAD_DIR`/`BACKUP_DIR`、`HOST=0.0.0.0`、生产密钥说明）；前端 `.env.example` 保留三环境与 `VITE_DEV_API` 说明。
- 重写 `docs/系统部署手册.md`（纠正旧文中不存在的 `flask --app run.py db-init`，改为 `seed.py`；补充一键脚本、微信独立工程构建与清缓存、隔离测试环境与脚本守卫、安全清单、测试账号规则（不记密码）、常见问题排查、回滚）。
- 更新 `README.md`、`docs/系统测试报告.md`（第八节）与本节。全仓已跟踪文件扫描：无 `.env`、备份 JSON、上传文件入库；硬编码口令仅剩 `admin.py` 固定临时口令规则 `123456` 与开发模式默认回退（生产模式 `FLASK_DEBUG=0` 强制校验拒绝默认值）；旧验收脚本硬编码凭据已移除。

### 6. 边界与剩余问题（如实声明）

1. 微信端本轮验证范围为：最新构建、清编译缓存、真实表单登录、21 页逐页渲染与 `currentPage` 校验、真实物品卡片进入详情、管理员退出；**未在微信端执行写业务**（增删改、AI 发送、备份导出/恢复）。写入型业务全链路已在隔离库通过 HTTP API + MySQL 断言验证（208 项 + M1 105 项 + M2 51 项），H5 完成真实浏览器登录与逐页渲染（0 错误）；二者不互相冒称。
2. 微信用户退出：`wx.showModal` 为原生弹窗，自动化坐标点击会穿透到底层页面（实测误触“数据备份恢复”“提醒中心”），因此确认分支以运行时等价方式执行：带当前令牌 `POST /api/v1/auth/logout` → 清本地 token → reLaunch 到登录页；管理员退出用真实点击 `.logout` 按钮。未声称点击过原生弹窗“确定”。
3. 未做真机（Android/iOS）复测；未执行微信上传、提审、发布；正式 API 仍为占位域名，正式 HTTPS 域名/备案/隐私配置未完成。
4. 视觉：`profile` 与 `items` 首屏底部内容仍会被固定底栏覆盖一部分（页面可滚动，滚动到底后退出按钮/末条内容完整可见）；与第二次效果图仍有非像素级差异，不宣称 100% 1:1 验收。
5. 技术限制：JWT 黑名单、备份下载/导入令牌存于进程内存，后端重启后失效（旧 token 在有效期内可能重新可用；令牌需重新获取）。
6. `acceptance_m1.py`/`m2.py` 已改为隔离守卫模式，需在隔离库环境变量下运行；不要在正式库上运行任何验收脚本。
7. 正式库中的历史测试用户与数据按安全红线未清理；隔离库 `family_assistant_s6test` 仅本地存在，不随仓库分发。

### 7. Git 交付

- 代码、素材、截图、脚本与文档提交 `1cb99a388f81d2da756dea1a1d4bb6562b8270fe` 至 `work` 分支并推送 `origin/work`；**未合并/不推送 `main`**（保持 `348524b68f74126ae30a8b635d4976dfa14d048c`，待用户验收后再决定）。随后文档补记提交 `70271488a81b82dbe11943e6511998604b6d104f` 记录本 SHA。之后再追加脚本修复提交（B16：`deploy/check_env.py`、`deploy/start_all.bat` 与对应文档）并推送 `origin/work`，其自身 SHA 由最终交付报告给出（避免自引用）。

## 第二次效果图复盘、跨端差异根因与素材修正（2026-12-21 下午）

- 用户要求重新复盘需求，解释微信端与 uni-app H5 渲染不一致原因，逐页复核效果图并逐项记录需生成的图片资源，按效果图 1:1 还原。完整核验见 `ui-upgrade/第二次效果图逐页核验-2026-12-21.md`。
- 已确认根因：①微信开发者工具编译缓存保留旧图片映射（清 `cleanCompileCache` 前 item-form 实际运行 `ai-empty-chat.png`，清后恢复 `ai-assistant-avatar.png`；上一轮截图受缓存影响）；②旧插画本身与第二次效果图不符；③登录页 `:deep(.app-icon)` 百分比宽度在微信自定义组件包装下塌陷导致图标不显示，已改固定 rpx；④H5 PC 宽屏与手机基准不同（图标 pxSize、rpx 与桌面媒体查询）；⑤WXSS 本地背景图需构建期嵌入 data URI。
- 已从效果图局部裁切替换/新增 10 项素材：`login-hero`、`register-hero`、`ai-empty-chat`、`ai-assistant-avatar`、`backup-hero`、`admin-shield-logo` 替换；`todo-ai-chip`、`todo-form-hero`、`items-header-decor`、`stats-hero` 新增；部分作透明边缘羽化。修改 `login.vue`、`todo-form.vue`、`backup.vue`、`items.vue`、`stats.vue`，并调整备份页头部/导出/导入文案与底色。
- 重新构建：21 页、5 Tab、46/46 静态检查通过，raw 7,320,519 字节、压缩后 1,532,400 字节、errors 空、embeddedBackgrounds=2；最终 21 页 Vue/SCSS 检查零错误、diff-check 通过。
- 清编译/存储/WebView 缓存并重编译后，真实用户/管理员表单登录，逐页核对 currentPage（详情由真实卡片进入 id=5），管理员正常退出；21 页截图已重拍并通过 `capture-status.json` 更新（原始 PNG 340×764、独立哈希）；管理员用户页身份仍遮盖入库。
- 仍存在的重要差异（未完成，不得算 1:1）：待办页缺“已取消”分支与右下 FAB；物品页分类胶囊缺图标与排序按钮；我的页多“我的”标题、缺顶部房屋植物背景插画、退出按钮首屏被底栏遮挡；物品表单缺字段行图标；历史缺时间线；备份导入区缺虚线大框/文件夹插画；管理控制台顶部弧形背景过淡；用户管理卡片布局与效果图差异最大；我的家庭空间顶部为 AppIcon 而非手绘房子图标；管理后台立体数据库图标、登录页左下叶片等资源待生成/提取。
- H5 手机视口本轮未重新截图（H5 与微信共用同一源码与静态资源路径）；未做业务写入、AI 发送、备份恢复、真机或全页滚动验收。
- 本轮提交 `7118ae2a23a39b9ba86313b3c08ff6432798df57` 已同时推送 `origin/work` 与 `origin/main`（按用户“2个分支都推送”要求，`main` 由 `2f1a4cf` 快进至该提交），`git ls-remote` 核对远端两个分支均指向该 SHA。同批次包含第二次效果图素材与 5 页修正、清缓存后重拍的 21 页微信模拟器截图、逐页核验报告、根 `README.md` 第四节目录说明及 `source/` 各层 README 状态更新、`.gitignore` 本地保留项。目录说明与提交记录补记由随后文档提交完成，其自身 SHA 见最终 Git 记录。

## 第二次UI微信同步与运行截图（2026-12-21）

- 用户要求“uniapp同步微信小程序,并运行截最新运行图,后推送github”。本轮以 uni-app 源码为唯一来源重新执行 `node source/miniprogram-1/build-wechat.cjs`：`DONE Build complete.`，生成 21 页、5 Tab，46/46 静态检查通过，raw 7,436,713 字节，压缩后 1,535,422 字节（约 1.464 MiB），`errors: []`。构建日志中的 Sass 弃用/import 提示属于既有依赖提示，不是构建失败。
- 微信开发者工具（安装于 `E:/Program Files/Tencent/微信web开发者工具`）CLI 状态：登录有效、tokenRequired=false、agent_behind（内置 skill 0.3.16，本地资料 0.3.10；仅记录，不改安装目录）。打开 `source/miniprogram-1` 项目后，模拟器实际编译运行最新产物。
- 真实表单登录：普通测试用户登录后进入用户端页面，随后管理员账号登录进入管理端页面；最后从管理控制台正常退出。未注入诊断令牌，未在仓库或本记录中写入测试密码。
- 本轮采集全部 21 条路由的微信模拟器截图，保存于 `ui-upgrade/page-renders-2026-12-21/`，每张均为原始 PNG、347×775、21 个独立哈希；采集时逐页读取实际 `currentPage`。物品详情由物品页真实卡片点击进入（`id=5`）；最终 `01-login.png` 为退出管理员后回到登录页的空字段状态。
- 管理员用户页 5 条可见账号身份以灰色矩形遮盖后入库；原图保留在本地 git-ignored 目录 `ui-upgrade/screenshots/private-page-renders/admin-users-2026-12-21.png`。不提交本机 `wechat-runtime-validation.json`（历史诊断文件）、私有配置或登录参数。
- 退出后停留在登录页时，`get_simulator_console` 的 `grep -i error` 无匹配行；未据此推断此前全部页面无 console 错误。
- 运行观察：用户端首页、物品、待办、AI、我的、详情、表单、提醒、历史、统计、备份、空间、注册及管理端登录、控制台、用户、分类、系统、公告页面均实际渲染并显示已加载数据（用户空间 5 件物品/3 条待办；管理员概览 11 用户/24 物品/12 待办）。物品页底部内容存在被固定底栏部分遮挡/透出的截图迹象，“我的”页退出登录区域在首屏被底栏部分遮挡，备份页头图与参考图差异等仍属视觉待修项。
- 边界：仅完成第二轮 UI 源码同步至微信与模拟器逐页首屏截图；未执行真实业务增删改、备份导出/下载/恢复、图片上传、AI 发送、真机测试、全页滚动验收或正式域名/发布配置；微信上传、提审、发布未执行。下方 H5 观察与历史 PASS 不替代本轮微信验收。
- 本轮提交 `060d677c66825b69dc50af5303e3e71558955688` 已成功推送 `origin/work`，`git ls-remote` 确认远端 `refs/heads/work` 指向该提交；`main` 保持 `2f1a4cf0111d6b062b335b71aba46f3aa53f6144` 未更新。本条由随后文档提交补记，文档提交自身 SHA 由最终 Git 报告。详细证据见 `ui-upgrade/page-renders-2026-12-21/capture-status.json`、`docs/系统测试报告.md` 第七节与 `EVIDENCE_INDEX.md` 第十五节。

## GitHub 推送准备（2026-12-21，用户授权）

- 用户明确要求“推送github”；本轮仅提交并推送日常分支 `work`，不合并或推送 `main`，不同步微信、不进行部署发布。
- 提交范围：当前已跟踪的源码与开发证据修改，以及20张第二次页面设计参考图；参考图不是实际运行验收截图。
- 本轮推送前重新检查：21页 Vue 脚本、模板与 SCSS 编译零错误，`git diff --check` 通过；未重新运行真实CRUD、后端回归或微信验收。
- 续接阶段已为物品、待办、我的、详情、家庭空间、提醒、统计、备份和历史页面添加局部图标尺度约束；桌面首屏重拍只验证可见图标改善，不代表手机端1:1或全部业务验收通过。
- 个人学校材料、论文原件与临时处理目录、杂项素材、未审核的新运行截图和本机微信诊断报告保留本地，不纳入本次提交。
- 源码与参考图提交 `10c0f4c1275bb7b77983344bc1489f648477a77a` 已成功推送 `origin/work`；实际 `git ls-remote` 核对远端 `refs/heads/work` 与该提交完全一致。`main` 未修改。
- 本节作为后续文档提交记录上述已完成推送，文档提交自身的SHA与远端结果由最终Git核对报告，避免自引用。

## 本轮提交与同步记录（2026-12-20）

- 代码提交：`d1496e3`；已通过 HTTPS 原子推送至 `main`、`work`，远程查询确认两个分支指向同一提交。SSH 推送曾因连接关闭失败，不将该失败记为成功。
- 本次隔离后端回归重新运行：20 项通过；最新微信同步：21 页、5 Tab、46 项静态检查通过，1,455,131 字节。均不替代最新版本完整交互、真机或正式发布验收。
- 微信编译目录保留本地，Git 保存源码、独立构建脚本及验证报告；未运行上传、提审或发布。
- 用户解除安全拦截后，微信调试恢复。已实际采集全部21页面的当前微信模拟器截图，位于 `ui-upgrade/page-renders-2026-12-20/`，每张347×775；选择Pixel 9机型并重编译，顶部大刘海已消失。通过真实用户/管理员表单登录，逐页读取实际路由；物品详情由实际卡片点击进入，最后正常退出管理员返回登录页。管理员用户列表账号身份以灰块遮盖，原图仅本地保留。没有H5或旧微信图片，没有冒称真机截图、完整滚动或CRUD验收。
- 密钥、环境配置、登录诊断参数和真实账号历史截图不入库；用户其他新增参考文件保留本地，未删除或覆盖。

## 第二次效果图改造续接（2026-12-21，未提交）

- 19个非首页参考页面已存在增量修改；保留首页和公共底栏。逐页视觉/业务验收尚未完成，不以源码落盘当作复刻验收。
- 备份确认同步异常释放、卸载取消已独立方法验证；分类动作锁/快照已落盘，本轮补卸载后晚到确认不写入及列表晚响应隔离。均零真实业务API调用，不代表真实恢复或分类CRUD成功。
- 本轮21页Vue/SCSS零错误，隔离SQLite回归21项/1.532秒/OK，补修后H5独立输出构建完成，diff-check通过。Sass弃用与首页图片解析提示保留，首页图片在源码和产物均存在；未擅自改首页。
- 当前Flask健康HTTP200/code0、5186预览HTTP200，Chrome实际页签处于空用户名登录表单；登录后逐页交互仍待恢复登录态。未猜测凭据、注入令牌、进行业务写入、同步第二次UI到微信或提交推送。
- 具体证据见 `docs/系统测试报告.md` 第六节；下方早期状态及历史PASS不替代本轮验收。

## 〇、工作优先级（2026-12-07 用户确认）

| 级别 | 目标 | 当前落点 |
|---|---|---|
| 第一优先级 | **可运行、功能完整、经过测试的系统**（当前执行首项：风格 C 视觉资源已全量替换接入，系统视觉成品化） | ✅ 系统已可完整运行（后端56接口+前端20页）；2026-12-18 风格 C 资源包（25 插画/228 图标/10 TabBar/多端 App 图标）已替换并接入全部页面，15 页浏览器验证 0 破图 0 错误 |
| 第二优先级 | 开发过程证据（日志/问题/ADR/截图/测试） | 随每个功能单元产出，不单独占用阶段 |
| 第三优先级 | 论文（以真实系统与真实测试为依据） | S7–S9 |

> 学校表格与通知属于**资料库管理事项**，仅在用户明确要求时处理，不主动列为开发任务，不阻塞系统开发。

## 一、当前状态

| 项 | 值 |
|---|---|
| 当前阶段 | **S6 完成：全链路回归通过、成品脚本与文档已交付（待用户验收；未合并 `main`）** |
| 当前分支 | `work` |
| 当前执行首项 | 等待用户验收 S6 交付物：隔离全链路 208/208、M1 105/105、M2 51/51、SQLite 回归 28/28、H5 构建成功、微信 21 页截图重拍、一键启动/停止/自检脚本与部署手册 |
| 运行状态 | ✅ `deploy/start_all.bat` 拉起后端 5000（最新代码）与 H5 开发 5173，`deploy/check_env.py` 完整自检 12 PASS / 0 FAIL；`npm run build:h5` 成功；微信构建 21 页/5 Tab/46 项检查通过 |
| 数据库 | ✅ 正式库 MySQL `family_assistant` 15 张业务表（只读核对，未破坏数据）；写入型测试使用隔离库 `family_assistant_s6test` |
| 当前阻塞 | 无开发阻塞；未发布（正式 HTTPS 域名/备案/隐私配置未完成，微信仅模拟器预览）；待用户验收后决定是否合并 `main` |
| 最近修复 | S6 共 15 项（B1 JWT jti 共享 P0；B2–B7 待办状态机/提醒配置/购买历史同步/耗材周期/AI 草稿 null 字段/管理员保护；B8–B14 参数校验与统计口径；B15 旧验收脚本去硬编码凭据并加隔离守卫） |

## 二、阶段进度

| 阶段 | 状态 | 说明 |
|---|---|---|
| S0 初始化 | ✅ 已验收通过（2026-12-07） | ChatGPT 复核通过 |
| S1 需求分析审核 | ✅ **复核通过 + R1–R4 已裁决（全部按推荐执行），P1–P8 全部采纳** | |
| S2 架构设计审核 | ✅ 已按开发方式落地（设计分册即架构基线，P1×4+P2×6 约束已随开发落地） | |
| S3 接口与数据库实施 | ✅ **已完成**：15 张表 + 约 56 条接口，seed.py 一键初始化 | commit 4842870 |
| S4 核心功能开发 | ✅ **已完成**：前后端全模块（用户端 14 页 + 管理端 6 页） | commit 62ca891 |
| S5 剩余功能与 AI 集成 | ✅ AI 问答/辅助录入已完成 DeepSeek 真实调用实测 | commit d953744 |
| S6 联调、测试、部署 | ✅ **完成（2026-12-21，待用户验收）**：隔离全链路 208/208；SQLite 回归 28/28；隔离库旧验收 M1 105/105、M2 51/51；H5 构建与真实浏览器 0 错误；微信构建 21 页/5 Tab/46 检查，清缓存真实登录重拍 21 页截图；9 张素材接入 12 页；一键启停/自检脚本与部署手册；未合并 `main` | 见本文件首节 |
| S7 论文初稿 | ⏸ 未开始 | |
| S8 修改、排版、查重 | ⏸ 未开始 | |
| S9 答辩与归档 | ⏸ 未开始 | |

## 三、待办（按优先级排序）

### 3.1 开发主线（第一优先级）

| 序号 | 事项 | 阶段 | 状态 |
|---|---|---|---|
| 1 | 系统视觉成品化：风格 C 视觉资源套包全量替换接入（24 插画/228 图标/10 TabBar/多端 App 图标，21 页面接入） | S6 界面完善 | ✅ 已完成：静态资源+组件+主题+页面已替换，15 页浏览器验证 0 破图 0 错误，H5 构建通过；真机小程序/Android 待工具链验证 |
| 2 | 登录→首页→刷新→退出完整流程（Chrome 实测） | S6 | ✅ 通过（API 失败 0、控制台错误 0） |
| 3 | 其余用户端/管理端页面逐页浏览器回归 | S6 | ✅ 风格 C 替换后 15 页重跑（verify_stylec_assets.js）：0 破图、0 控制台错误 |
| 4 | 需求基线 v1.2 文档同步修正（不影响开发） | S1→S2 间 | ⏸ 随开发同步 |
| 5 | 多端适配验证（H5 → Android → 小程序） | S6 | 微信独立工程构建与45项静态检查通过，原生入口/单栏/包体/WXSS背景已适配；微信IDE、模拟器、真机与真实接口验收未执行；Android未验收 |
| 6 | 部署与答辩环境准备 | S6 | 微信当前LAN模式，正式API仍为占位域名；未上传、提审、发布，合法HTTPS域名/证书/备案/隐私与账号检查待完成 |

### 3.2 学校事务（第三优先级，资料库管理，不主动执行）

> 以下节点已在 `00_学校要求与模板/02_格式规范/学校时间节点与进度提醒.md` 登记。**仅当用户明确要求时处理**，不列为当前开发任务。

| 截止日 | 事项 | 备注 |
|---|---|---|
| 2026-12-11 | 提交《选题审批表》《任务书》《开题报告》 | 开题报告已有正式版；审批表、任务书为空白。**待用户决定是否本轮处理** |
| 2026-12-25 | 开题答辩 | 待学校安排 |
| 2027-01-08 | 前期文件定稿 | 答辩后按意见修订 |
| 2027-04-19 | 中期检查 | 需保留批阅记录 |
| 2027-04-30 | 初定稿、预检测、交叉评阅 | 复制比 ≤25% |
| 2027-05-10 | 正式检测、最终定稿 | 复制比 ≤25% |
| 2027-05-17 | 公开答辩 | |
| 2027-05-24 | 上报答辩成绩 | |
| 2027-05-31 | 资料收集归档 | |

## 四、用户决策状态（三分类，2026-12-07 复核）

> 判定原则：只有**用户明确表达**的内容才标【已确认】；由 WorkBuddy/设计团队提出、用户未逐项接受的方案标【待确认】；存在多种合理方案的标【待讨论】。**不因 WorkBuddy 执行过某方案而反推用户已确认。**

### 4.1 已确认（用户明确决策，2026-12-07）

**来源**：用户消息《需求分析文档 v1.1 调整指令》第一节「12项关键问题正式决策」+ 第二节「工作量控制」，均为用户原文。

| 编号 | 决策 | 用户原文依据 |
|---|---|---|
| Q1 | 单人家庭空间：多用户各自注册、各有独立空间；不做成员邀请/共享/成员权限 | "Q1：采用单人家庭空间模式……不开发家庭成员邀请、共享和成员权限管理" |
| Q2 | AI 辅助录入两阶段：解析 → 待确认表单 → 确认 → 写入 MySQL；禁止未确认入库 | "Q2……禁止未经确认自动入库" |
| Q3 | 用户仅备份/恢复自己的家庭数据；管理员负责系统级备份与清理；严格隔离 | "Q3……两者严格隔离" |
| Q4 | 多端兼容设计，H5 优先开发调试 → Android → 微信小程序；不把三平台同时作为首期发布阻塞条件 | "Q4……不要把三个平台同时作为首期发布阻塞条件" |
| Q5 | 每件物品先支持一张图片 | "Q5：每件物品先支持一张图片" |
| Q6 | 耗材为物品属性（是否耗材/使用周期/上次更换/下次更换），不做独立耗材子系统 | "Q6……不额外开发复杂耗材子系统" |
| Q7 | 第一版仅系统内提醒，不接短信与微信订阅消息 | "Q7：第一版只实现系统内提醒……" |
| Q8 | 统一人民币 | "Q8：统一使用人民币" |
| Q9 | 公告为管理员发布的全局公告 | "Q9：公告采用管理员发布的全局公告" |
| Q10 | 备份导入前必须预览，默认跳过冲突，禁止未经确认覆盖 | "Q10……禁止未经确认覆盖" |
| Q11 | 历史记录软删除，保留必要操作追溯 | "Q11：历史记录采用软删除……" |
| Q12 | AI 对话保存历史，用户可删除自己的对话，做好数据权限隔离 | "Q12……" |

**工作量控制（同消息第二节，8 条，已确认）**：①保留全部 12 功能域；②17+6 页面为覆盖清单、可合理合并；③AI 辅助录入整合进 AI 助手与物品/待办表单；④分类筛选整合进物品列表；⑤不以 90 条接口为必须数量；⑥按单人模式精简数据库表；⑦保留双端、数据隔离与真实权限验证；⑧不增加与开题报告无关的复杂功能。

**方向修正（同日另一消息，已确认）**：工作优先级 = 系统 > 开发证据 > 论文；学校表格转入资料库管理、不阻塞开发。

### 4.2 待确认（当前推荐方案，用户未逐项确认）

> 以下由设计团队提出并在 v1.1 文档中执行，**用户未逐字确认**。S1 审核时应逐项裁决；用户可直接批准、修改或否决。

| 编号 | 方案 | 当前状态 |
|---|---|---|
| P1 | TabBar 五 Tab：「首页/物品/待办/AI助手/我的」，提醒中心为首页角标+二级页 | 已写入 01/02/03 分册，待确认 |
| P2 | 启动引导页列为可选优化、不作必做 | 已写入 01 分册，待确认 |
| P3 | 可选优化清单（物品多图、Excel 导出、图表动画、深色模式等） | 已写入 01/06 分册，待确认 |
| P4 | AI 智能问答采用"MySQL 结构化上下文注入"而非向量 RAG | 已写入 04 分册，待确认 |
| P5 | 购买金额精度 DECIMAL(12,2)、统一无 currency 字段 | 已写入 05 分册，待确认 |
| P6 | 备份导出格式 json/xlsx | 已写入 04 分册，待确认 |
| P7 | 开发阶段 S0–S11 划分与各阶段周期 | 已写入 06 分册，待确认 |
| P8 | 核心接口约 53 条的具体清单与路径 | 已写入 04 分册，待确认 |

### 4.3 待讨论

当前无。若 S1 审核中发现多方案分歧项，在此登记。

## 五、Git 记录

| 项 | 值 |
|---|---|
| 分支 | `work`（`main` 保持初始，未合并） |
| 最近内容提交（代码/素材） | `1cb99a388f81d2da756dea1a1d4bb6562b8270fe` — S6: 全链路回归修复、UI素材接入与成品交付（2026-12-21，92 文件） |
| 当前执行首项提交链 | `5fcecd5`（v0.6.0 末次修正）→ `ea51d48` → `10c0f4c` → `060d677` → `7118ae2` → `348524b` → `1cb99a3`（S6 交付）→ `7027148`（文档补记）→ 脚本修复提交（B16，见最终交付报告） |
| v0.6.0 功能提交链 | `09851dd`（重置密码固定123456）→ `bb10da8`（支出联动）→ `bc1c683`（AI填表化）→ `eba02bb`（图片加固）→ `216ec85`（家庭空间）→ `4eef905`（配置安全）→ `5fcecd5`（vite 修正） |
| 远程仓库 | https://github.com/stubborn0512/project_transfer （**Private**） |
| 推送状态 | S6 交付提交 `1cb99a3` 及文档补记提交推送 `origin/work`（**不更新 `main`**，`main` 停在 `348524b68f74126ae30a8b635d4976dfa14d048c`）；`git ls-remote` 核对结果见最终交付报告 |

## 六、已知风险

| 风险 | 影响 | 缓解 |
|---|---|---|
| 学校前期文件节点临近 | 逾期可能影响开题资格 | 已在资料库登记；**不阻塞系统开发**，是否本轮处理由用户决定 |
| 范围膨胀导致系统交付不足 | 无法形成可运行成品 | 严格遵守必做/可选划分，先交付 12 功能域核心，再谈优化 |
| 复制比 ≤25% 硬性要求 | 超标无法定稿 | 论文阶段严格改写、规范引用；素材来自真实系统描述而非拼凑 |
| 小程序端本地文件导入导出受限 | 备份恢复功能降级 | 云端备份 + 备份记录列表 |
| DeepSeek API 稳定性与成本 | AI 功能不可用 | 超时降级、限流、错误兜底 |
