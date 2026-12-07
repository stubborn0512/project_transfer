# source · 项目源代码

## 目录用途

存放家庭生活助手系统的全部源代码，按三端/三层分目录：

| 子目录 | 内容 | 技术栈 |
|---|---|---|
| `frontend/` | uni-app 前端工程 | uni-app + Vue 3 + JavaScript（Vite 工程结构） |
| `backend/` | Flask 后端工程 | Python Flask + SQLAlchemy + JWT |
| `database/` | 数据库脚本与迁移 | MySQL 8.x DDL / 初始化数据 |

## 当前状态

**S0 阶段：仅建立占位目录，未编写任何业务代码。**

代码将在 S3 之后按阶段逐步落地，每个功能完成即提交，并同步 `02_开发过程记录/` 与 `04_测试与验证/`。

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
