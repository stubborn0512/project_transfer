# source · 项目源代码

## 目录用途

存放家庭生活助手系统的全部源代码，按三端/三层分目录：

| 子目录 | 内容 | 技术栈 |
|---|---|---|
| `frontend/app/` | uni-app 前端工程（用户端 + 管理端，21 条页面路由；H5 与微信共用唯一业务源码） | uni-app + Vue 3 + JavaScript（Vite 工程结构） |
| `backend/` | Flask 后端工程（`app/api/` 蓝图、`app/services/`、`app/models.py`、`scripts/` 隔离回归） | Python Flask + SQLAlchemy + JWT |
| `database/` | 数据库目录说明（当前未入库 SQL 文件；表模型见 `backend/app/models.py` 与实际 MySQL 库） | MySQL 8.x |
| `miniprogram-1/` | 独立微信小程序工程：`build-wechat.cjs` 从 `frontend/app/src` 同步构建到 `wechat/`，`wechat/` 为不入库的本机构建产物 | 原生微信小程序 |

## 当前状态

**联调测试与界面复刻阶段**：前端 21 页、后端蓝图、独立微信小程序构建脚本均已落地；`wechat/` 每次由 `build-wechat.cjs` 重建，最近一次构建校验见 `miniprogram-1/migration-validation.json`。各页面与功能验收状态以根目录 `PROJECT_STATUS.md`、`docs/系统测试报告.md` 和 `ui-upgrade/第二次效果图逐页核验-2026-12-21.md` 为准。

## 存放规则

- 一个子工程一个独立目录，互不嵌套。
- **严禁提交**：`.env`、密钥、`node_modules/`、`venv/`、`__pycache__/`、本地数据库文件、日志文件。
- 密钥通过环境变量注入；每个子工程提供 `.env.example` 占位示例（不含真实值）。
- 第三方依赖锁定：前端 `package-lock.json`、后端 `requirements.txt` 必须入库。

## 文件命名规则

- 前端：遵循 uni-app 约定（`pages/`、`components/`、`api/`、`store/`、`utils/`、`static/`）
- 后端：按蓝图分模块（`app/api/`、`app/services/`、`app/models/`、`app/ai/`）
- 数据库：`01_schema.sql`、`02_init_data.sql`、`migrations/{序号}_{说明}.sql`

## 更新要求

- 每完成一个可验收工作单元提交一次，提交信息用 `feat:` / `fix:` / `db:` / `api:` 前缀。
- 提交前必须 `git status` 检查，确认无敏感信息。
- 代码注释使用中文，关键逻辑须说明设计意图。

## 对应论文用途

- 第 6 章「功能模块实现」的核心代码片段来源（附录 C 主要源程序）。
- 代码结构可直接转为论文中的「系统实现」架构图。
