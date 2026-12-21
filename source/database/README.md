# source/database · 数据库脚本

## 用途

MySQL 数据库的建表 DDL、初始化数据与版本迁移脚本。

## 内容规划

| 文件 | 内容 |
|---|---|
| `01_schema.sql` | 15 张表完整建表语句（utf8mb4、InnoDB） |
| `02_init_data.sql` | 基础字典：物品分类、待办分类、管理员账号（密码加密）、默认公告 |
| `migrations/` | 后续变更脚本 `{序号}_{说明}.sql` |
| `ER.md` | ER 关系说明（配合设计分册 05） |

## 设计基线（已确认，不得擅改）

- **15 张表**：sys_user、family_space、item_category、todo_category、item、todo、reminder、reminder_config、history_record、announcement、ai_chat_session、ai_chat_message、ai_capture_draft、operation_log、backup_record
- 隔离键：`family_id`（每用户一个空间，1:1）
- 主键：BIGINT 自增；时间戳 `created_at`/`updated_at`；软删除 `deleted_at`
- 字符集 utf8mb4，引擎 InnoDB
- 金额字段统一人民币，`DECIMAL(12,2)`

## 状态

当前目录仅保留本说明，未入库 SQL 文件；表结构以 `source/backend/app/models.py` 与实际 MySQL 库为准。后续如补 DDL 归档，按上表规划命名。

## 更新要求

- 任何表结构变更必须先更新 `05-MySQL数据库设计.md` 并升版本，再改 SQL。
- 禁止在脚本中写明文密码；初始管理员密码用哈希值。
- 每次变更脚本须可重复执行（`CREATE TABLE IF NOT EXISTS` / `INSERT ... ON DUPLICATE KEY UPDATE`）。

## 对应论文用途

第 5 章数据库设计（表结构表、ER 图、DDL 摘录）。
