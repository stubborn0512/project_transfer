# source/backend · Flask 后端工程

## 用途

家庭生活助手系统的后端服务：RESTful API、业务逻辑、数据库访问、DeepSeek API 调用、定时提醒任务。

## 技术栈（固定，不得变更）

- Python Flask（蓝图组织路由）
- SQLAlchemy + PyMySQL（MySQL 8.x）
- Flask-JWT-Extended（登录态与角色）
- Flask-CORS、bcrypt（密码加密）
- APScheduler（提醒扫描）
- requests（调用 DeepSeek API）

## 目录规划（S3 后建立）

```
backend/
├── app/
│   ├── __init__.py     应用工厂
│   ├── config.py       配置（从环境变量读取，不含明文密钥）
│   ├── api/            路由蓝图（auth/item/todo/reminder/...）
│   ├── services/       业务逻辑
│   ├── models/         ORM 模型
│   ├── ai/             DeepSeek 封装、提示词、解析
│   ├── scheduler/      定时任务
│   └── utils/          响应封装、错误码、分页、校验
├── tests/              pytest 用例
├── requirements.txt
└── .env.example        环境变量占位（不含真实值）
```

## 安全约定

- **API Key、数据库密码、JWT 密钥一律从环境变量读取**，仓库内不得出现真实值。
- `.env.example` 只写键名与示例占位，如 `DEEPSEEK_API_KEY=your_key_here`。
- 所有查询强制带 `family_id ∈ 当前用户家庭`，`family_id` 由服务端推导，不信任前端传入。

## 状态

**已实现**：Flask 后端位于本目录，蓝图见 `app/api/`（auth、items、todos、reminders、stats、history、backup、ai、uploads、categories、notices、users、admin），业务服务在 `app/services/`，模型在 `app/models.py`，启动入口 `run.py` / `wsgi.py`，隔离回归脚本在 `scripts/`。上表为初始规划，实际文件以目录为准。

## 更新要求

- 每个接口实现后同步 `04-后端API与AI方案.md` 的接口表。
- 提交前自查 `git diff` 是否含密钥字符串。

## 对应论文用途

第 5 章系统设计、第 6 章后端实现、附录 C 源程序。
