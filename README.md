# 基于 uni-app 的家庭生活助手系统设计实现

郑州经贸学院 2027 届本科毕业设计（论文）项目仓库。

**本仓库是毕业设计成果的唯一交接中心**：WorkBuddy 负责全部产出的提交与推送，ChatGPT 通过本仓库读取最新成果进行独立审核，用户做最终决策。

---

## 一、项目基本信息

| 项目 | 内容 |
|---|---|
| 课题名称 | 基于 uni-app 的家庭生活助手系统设计实现 |
| 学校 | 郑州经贸学院 |
| 届别 | 2027 届 |
| 学生 | 徐果 |
| 指导教师 | 李志强 |
| 项目性质 | 本科毕业设计（论文） |
| 当前阶段 | **S6 全链路运行、排错与回归已完成（待用户验收后合并 `main`）**（S0–S5 已完成；S7 论文未开始） |

## 二、技术路线（以正式开题报告为准，不得擅自变更）

| 层次 | 选型 |
|---|---|
| 前端 | uni-app + Vue 3 + JavaScript |
| 后端 | Python Flask |
| 数据库 | MySQL |
| AI | DeepSeek API |
| 通信 | RESTful API + JSON |

目标端：Android / iOS / 微信小程序；开发顺序为 **H5 优先 → Android → 微信小程序**，后两者不作为首期阻塞条件。

## 三、需求基线（已确认，见 `01_需求与系统设计/`）

- **12 个功能域** F01–F12（其中 F02–F09 对应《具体功能.txt》8 项功能，逐项落实）
- **用户端 14 页 + 管理员端 6 页**
- **MySQL 15 张表**（单人家庭空间模式）
- **约 53 条核心 RESTful 接口**
- **12 项需求决策已确认**（Q1–Q12，用户 2026-12-07 正式拍板；衍生技术方案状态另见 `PROJECT_STATUS.md` 第四节三分类）

## 四、目录说明

### 4.1 顶层目录

| 目录 / 文件 | 用途 |
|---|---|
| `00_学校要求与模板/` | 学校通知、12 份原始模板（只读）、格式规范与时间节点 |
| `01_需求与系统设计/` | 正式依据文件、需求分析与系统设计分册 |
| `02_开发过程记录/` | 每日开发日志、功能实现记录 |
| `03_问题与解决方案/` | 问题记录（BUG-YYYYMMDD-NNN）、技术决策 ADR |
| `04_测试与验证/` | 测试计划、测试用例、运行截图与测试证据 |
| `05_论文素材库/` | 论文可用的事实、设计说明、代码证据与测试数据 |
| `06_学校过程材料/` | 学校表格的材料导航、填写与提交状态；已接入原件通过链接管理，不重复复制 |
| `07_阶段交付物/` | 各阶段验收报告 |
| `08_审核记录/` | ChatGPT 审核与用户确认记录 |
| `source/` | 项目源代码：uni-app 前端、Flask 后端、数据库说明、独立微信小程序工程（见 4.2） |
| `docs/` | 项目文档：`API接口清单.md`、`系统测试报告.md`、`系统部署手册.md` |
| `deploy/` | 本地脚本：`start_all.bat`（一键启动后端+H5）、`stop_all.bat`（一键停止）、`check_env.py`（环境自检）、`stop_all.ps1`、`start_backend.bat`（仅后端） |
| `ui-upgrade/` | 视觉升级与验收资料：效果图、逐页核验报告、运行截图、插画提示词（见 4.3） |
| `README.md`、`PROJECT_RULES.md`、`PROJECT_STATUS.md`、`EVIDENCE_INDEX.md`、`CHANGELOG.md` | 交接说明、协作规则、当前进度、证据索引、变更历史 |
| [`毕业论文打磨设计/`](毕业论文打磨设计/) | 学校材料三件套、审核档案、模板、范文及历史稿；本地保留，不入库（入口见下方） |

### 4.2 源代码目录（source/）

```text
source/
├── frontend/app/                 uni-app + Vue 3 前端工程（H5 与微信共用唯一业务源码）
│   ├── src/pages/                21 条页面路由：home、items、item-detail、item-form、todos、todo-form、
│   │                             ai、profile、reminders、history、stats、backup、space、login、register、admin/*
│   ├── src/components/           公共组件：app-icon、custom-tabbar、empty-state、prompt-form
│   ├── src/api/                  接口封装（request.js 等）
│   ├── src/static/illustrations/ 页面插画（对应第二次效果图的素材）
│   ├── src/static/icons/、tabbar/ 图标与底栏资源
│   ├── src/pages.json、manifest.json、vite.config.js
│   └── scripts/                  H5 与界面验证脚本
├── backend/                      Flask 后端
│   ├── app/api/                  蓝图：auth、items、todos、reminders、stats、history、backup、ai、uploads、
│   │                             categories、notices、users、admin
│   ├── app/services/、app/tasks/、app/common/、app/models.py
│   ├── run.py、wsgi.py、config.py、seed.py
│   └── scripts/                  测试脚本：s6_integration_test.py（隔离全链路 208 项）、regression_isolated.py（SQLite 28 项）、acceptance_m1/m2（隔离守卫，需环境变量）
├── database/                     数据库目录说明（当前未入库 SQL；表模型见 backend/app/models.py 与 MySQL 库）
└── miniprogram-1/                独立微信小程序工程
    ├── build-wechat.cjs          从 source/frontend/app/src 同步构建到 wechat/
    ├── wechat/                   构建产物（本机生成，不入库）
    ├── migration-validation.json 最近一次构建与静态检查报告
    └── project.config.json 等    微信开发者工具项目配置
```

### 4.3 视觉与验收材料（ui-upgrade/）

| 路径 | 内容 |
|---|---|
| `screenshots/第二次生成效果图/` | 第二次 UI 效果图参考（20 张：19 个非首页目标 + 首页） |
| `第二次效果图逐页核验-2026-12-21.md` | 跨端差异原因、同步方案、图片资源清单与逐页核验结果 |
| `page-renders-2026-12-21/` | 微信模拟器最新 21 页运行截图（340×764 PNG，S6 接入新素材后重拍）与 `capture-status.json` |
| `missing-assets-2026-12-21/final/` | S6 生成并接入页面的 9 张缺失插画素材原件（已复制到 `source/frontend/app/src/static/illustrations/`） |
| `page-renders-2026-12-20/` | 前一轮微信模拟器 21 页截图（历史） |
| `screenshots/` | 改造前后对比、首页/底栏/风格 C 资源等早期视觉验收归档 |
| `illustrations/` | 插画提示词规范、生成记录与资源清单 |
| `ChatGPT评审提示词.md`、`items-redesign-validation.json` | 评审提示与局部验证记录 |

### 4.4 本地保留、不入库（见 `.gitignore`）

| 路径 | 说明 |
|---|---|
| `.workbuddy/` | 本机会话记忆与工作状态 |
| `source/frontend/app/node_modules/`、`source/backend/venv/`、`dist/` | 依赖与构建产物 |
| `.env`、`*.log`、`source/backend/uploads/`、`source/backend/backups/` | 密钥、日志与运行时数据 |
| `source/miniprogram-1/wechat/`、`wechat-runtime-validation.json` | 微信构建产物与本机诊断报告 |
| `ui-upgrade/screenshots/private-page-renders/`、`第二次逐页核验/`、`ui-upgrade/杂项/` | 未遮盖账号截图、基线图与个人杂项素材 |
| `毕业论文打磨设计/`、开题答辩 PPT 模板 | 个人学校材料与模板 |

### 学校材料与论文打磨入口（2026-12-20 接入）

- 当前材料候选入口：[`毕业论文打磨设计/已完成/`](毕业论文打磨设计/已完成/)，含选题审批表、任务书和开题报告；“当前版本”依据该目录说明，正式采用、学校提交和验收状态仍待确认。
- 历史审核与回溯：[`毕业论文打磨设计/最终审核/`](毕业论文打磨设计/最终审核/)；审核修改版不直接覆盖已完成材料。
- 版本说明：[`项目说明与续接指南.md`](毕业论文打磨设计/项目说明与续接指南.md)。其中旧绝对路径与历史状态原样保留，不作为当前系统完成情况的证明。
- 接入状态与待确认项：[`学校过程材料清单`](06_学校过程材料/材料清单与填写状态.md)；证据登记见 [`EVIDENCE_INDEX.md`](EVIDENCE_INDEX.md)。现有正式依据和原始模板保持不变，两套工作记忆不合并。

## 五、当前工作重心

### 当前执行项（2026-12-21，S6 最终交付）

| 首项 | 内容 | 当前落点 |
|---|---|---|
| 1 | **S6 全链路运行、自动排错、修复、回归与成品交付** | ✅ 已完成，等待用户验收：隔离全链路 208/208；隔离 SQLite 回归 28/28；隔离库旧验收 105/105、51/51；H5 `npm run build:h5` 成功、真实浏览器逐页 0 错误；微信构建 21 页/5 Tab/46 项检查通过，清缓存后真实登录重拍 21 页截图；9 张缺失素材已接入 12 个页面；一键启动/停止/自检脚本与重写后的部署手册已交付；未合并 `main` |

**快速开始（Windows）**：双击 `deploy\start_all.bat`（预检 → 启动后端 5000 + H5 5173 → 自检），`deploy\stop_all.bat` 停止；详见 `docs/系统部署手册.md`。演示地址：H5 `http://localhost:5173/`，管理后台 `http://localhost:5173/#/pages/admin/login`，微信小程序用微信开发者工具导入 `source/miniprogram-1`。

> **长期第一优先级：交付一个真正可运行、功能完整、经过测试的系统。**
> 学校通知与模板是约束条件与参考依据；学校表格属资料库管理事项，仅在你明确要求时处理，不阻塞系统开发。

| 优先级 | 内容 | 当前落点 |
|---|---|---|
| 1 | 系统本身（需求→设计→前后端→数据库→AI→联调→测试部署） | S1 需求审核起步 |
| 2 | 开发过程证据（日志/问题/ADR/截图/测试） | 随功能单元产出 |
| 3 | 论文（以真实系统与真实测试为依据） | S7 起 |

学校时间节点与资料状态见 `00_学校要求与模板/02_格式规范/学校时间节点与进度提醒.md`。

## 六、协作规则

阶段推进、Git 规范、禁止事项见 [`PROJECT_RULES.md`](PROJECT_RULES.md)。
当前进度见 [`PROJECT_STATUS.md`](PROJECT_STATUS.md)。
证据与素材索引见 [`EVIDENCE_INDEX.md`](EVIDENCE_INDEX.md)。
变更历史见 [`CHANGELOG.md`](CHANGELOG.md)。
