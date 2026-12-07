# 05 MySQL 数据库设计（需求分析阶段）

> **版本：v1.1（2026-12-07）** — 单人家庭空间模式。
> 版本变更说明：删除 `family_member` 家庭成员关系表（用户与家庭空间改为 1:1，不做成员邀请/共享/空间内权限）；公告改为管理员发布的全局公告（全体可见）；提醒仅保留站内渠道 `IN_APP`；落实单人模式、单张图片、耗材为物品属性、人民币、软删除与 AI 对话权限隔离等已确认决策。
>
> 项目：基于 uni-app 的家庭生活助手系统设计与实现  
> 数据库：MySQL（建议 8.0+，InnoDB）  
> 访问方式：Flask + SQLAlchemy/PyMySQL  
> 文档范围：仅做需求分析阶段的数据库设计。DDL 属于设计产出；不包含业务代码。  
> 来源标注约定：开题报告点名要求的**表**标注【开题报告】；本设计补充的表、字段、索引、约束等标注【技术设计】。

---

## 1. 设计原则与约定

### 1.1 命名规范（【技术设计】）

| 对象 | 规范 | 示例 |
|---|---|---|
| 表名 | 小写 snake_case，单数名词/名词短语，按业务域前缀分组 | `sys_user`、`item_category`、`ai_capture_draft` |
| 字段名 | 小写 snake_case；布尔字段以 `is_` 开头；时间字段以 `_at` 结尾；日期字段以 `_date` 结尾 | `is_consumable`、`created_at`、`warranty_end_date` |
| 主键 | 统一 `id` | `id BIGINT UNSIGNED AUTO_INCREMENT` |
| 外键 | `{关联表单数}_id` | `family_id`、`category_id`、`operator_id` |
| 索引 | `idx_表名_字段缩写`；唯一索引 `uk_表名_字段缩写`；外键 `fk_表名_字段` | `idx_item_space_cat`、`uk_sys_user_username` |
| 状态字段 | 统一使用 `status ENUM(...)`，枚举值大写下划线 | `PENDING`、`COMPLETED` |

### 1.2 主键策略（【技术设计】）

- 所有业务表主键使用 `BIGINT UNSIGNED NOT NULL AUTO_INCREMENT`，便于多态关联（如 `reminder.business_id`、`history_record.target_id` 均指向同一类型主键）。
- 主键由数据库生成，导入/恢复时保留原主键值，避免外链关系丢失。
- 不在业务表中使用 UUID 作为物理主键；如后续需要对外暴露稳定标识，可再增加 `biz_no` 字段（本阶段不强制）。

### 1.3 时间戳字段（【技术设计】）

| 字段 | 类型 | 说明 |
|---|---|---|
| `created_at` | `DATETIME(3)` | 创建时间，默认 `CURRENT_TIMESTAMP(3)` |
| `updated_at` | `DATETIME(3)` | 更新时间，自动更新 |
| `deleted_at` | `DATETIME(3) NULL` | 软删除时间；`NULL` 表示未删除 |
| 特殊时间字段 | `DATE`/`DATETIME(3)` | 业务时间，如 `purchase_date`、`due_at`、`remind_at`、`occurred_at` |

日志类表 `operation_log` 只保留 `created_at`，因为日志原则上不可修改、不可软删除。

### 1.4 软删除策略（【技术设计】）

- 用户可删除的业务实体（物品、待办、提醒、分类、AI 草稿等）均设置 `deleted_at`。
- 查询必须附加 `deleted_at IS NULL`；SQLAlchemy 层面建议统一用基础查询过滤器/事件钩子处理。
- 唯一约束不直接包含 `deleted_at`（MySQL 中 `NULL` 可重复），因此“删除后同名重建”由应用层先校验未删除记录；如后续需要强约束，可增加生成列 `is_deleted` 并纳入唯一索引。
- 历史记录 `history_record` 保留 `deleted_at` 软删除（Q11）：用户删除历史仅置软删除标记，记录仍保留可追溯，不做物理删除。
- 操作日志不做软删除，保证审计链完整。

### 1.5 字符集与存储引擎（【技术设计】）

- 存储引擎：`InnoDB`，支持事务、外键、行级锁。
- 字符集：`utf8mb4`；排序规则：MySQL 8.0 推荐 `utf8mb4_0900_ai_ci`，MySQL 5.7 回退 `utf8mb4_unicode_ci`。
- 时间精度统一 `DATETIME(3)`（毫秒级），日期用 `DATE`。
- 金额统一 `DECIMAL(12,2)`，不使用浮点类型；币种统一为人民币（Q8），不设 `currency` 字段。
- `JSON` 字段用于半结构化数据（AI 建议表单、快照、统计计数等）；若部署 MySQL < 5.7.8，则改为 `TEXT` 并在应用层校验 JSON 合法性。

### 1.6 外键与级联策略（【技术设计】）

| 关系类型 | 策略 | 说明 |
|---|---|---|
| 业务实体 → 家庭空间 | `ON DELETE CASCADE` | 空间删除时其分类、物品、待办、提醒、历史一并清理（通常先软删除空间） |
| 业务实体 → 用户（创建人/修改人/操作人） | `ON DELETE SET NULL` | 保留业务记录，不因用户删除丢失数据 |
| 家庭空间 → 拥有者 | `ON DELETE RESTRICT` | 与用户 1:1、注册时自动创建；拥有者账号不可直接物理删除（单人模式下无空间转移/共享） |
| 物品/待办 → 分类 | `ON DELETE SET NULL` | 分类删除后物品/待办保留，变为“未分类” |
| 会话 → 用户 | `ON DELETE CASCADE` | AI 会话属于用户隐私数据，用户删除时级联清理 |
| 日志、备份记录 → 空间/用户 | `ON DELETE SET NULL` | 审计记录尽量保留主体信息 |

---

## 2. ER 关系说明（实体与基数）

> 下列关系除“用户、物品、物品分类、待办、提醒、历史记录”来自【开题报告】要求外，家庭空间、待办分类、公告、AI、日志、备份均为【技术设计】补充。  
> v1.1 为单人家庭空间模式：每个用户注册时自动创建一个家庭空间，用户与空间一对一，不做成员邀请、共享与空间内权限管理（Q1）。

1. **用户 — 家庭空间**（1:1）【技术设计】  
   一个用户有且仅有一个家庭空间，一个家庭空间有且仅有一个拥有者；注册成功即自动创建默认空间。  
   保留 `family_space` 表是为贴合开题报告“个人家庭空间”的表述，作为该用户的数据隔离边界（隔离键 `family_id`）。  
   单人模式下不存在成员共享，原 `family_member` 成员关系表（含用户—空间 N:M、空间内角色）已删除。

2. **家庭空间 — 物品分类**（1:N）【技术设计】  
   一个空间可有多个物品分类；分类通过 `parent_id` 形成层级树，`parent_id = 0` 表示根分类。

3. **物品分类 — 物品**（1:N）【开题报告 + 技术设计】  
   一个分类下可有多个物品；一个物品最多归属一个分类，也可未分类（`category_id IS NULL`）。

4. **家庭空间 — 物品**（1:N）【开题报告 + 技术设计】  
   一个空间包含多个物品；每个物品必须属于一个空间，用于数据隔离。

5. **家庭空间 — 待办分类 — 待办**（1:N → 1:N）【技术设计 + 开题报告】  
   一个空间有多个待办分类；一个分类下有多个待办；一个待办最多归属一个分类。

6. **待办 — 提醒**（1:N）【开题报告 + 技术设计】  
   一个待办可设置多条提醒（如提前 1 天、提前 1 小时）；一条提醒只指向一个业务对象。  
   通过 `business_type='TODO' + business_id=todo.id` 实现。

7. **物品 — 提醒**（1:N）【开题报告 + 技术设计】  
   一个物品可有多条提醒：有效期提醒、保修到期提醒、耗材更换提醒；一条提醒只指向一个物品。  
   通过 `business_type='ITEM' + business_id=item.id`，并用 `reminder_type` 区分提醒类型。

8. **物品/待办 — 历史记录**（1:N）【开题报告 + 技术设计】  
   一个物品可有多条购买、维修、更换记录；一个待办可有多条完成记录。  
   历史记录采用统一结构 `history_record.record_type` 区分类型。

9. **用户 — 历史记录/操作日志**（1:N）【技术设计】  
   一个用户可产生多条操作历史和审计日志；记录中的用户引用采用 `SET NULL` 以保留数据。

10. **用户 — AI 会话 — AI 消息**（1:N → 1:N）【技术设计】  
    一个用户可有多个 AI 会话；一个会话包含多条消息。

11. **AI 消息/原始输入 — AI 辅助录入草稿**（N:1/1:1）【技术设计】  
    一条 AI 消息可生成 0 或 1 个待确认草稿；草稿确认后写入物品/待办/提醒业务表。

12. **管理员 — 公告**（1:N，全体可见）【技术设计】  
    管理员发布全局公告，全体用户可见；公告表不含 `family_id`，无空间公告概念（Q9）。

13. **家庭空间/用户 — 备份恢复记录**（1:N）【技术设计】  
    每次导出、导入、恢复都记录一条 `backup_record`；恢复操作可引用原备份记录。

---

## 3. 完整表结构清单与 DDL

### 3.0 表清单总览

> v1.1 共 **15 张表**（较 v1.0 删除 `family_member` 表；其余表序号整体前移）。

| 序号 | 表名 | 中文名 | 来源 | 主要用途 |
|---:|---|---|---|---|
| 1 | `sys_user` | 用户表 | 【开题报告】 | 登录账号、密码加密、角色区分用户端/管理员端 |
| 2 | `family_space` | 家庭空间表 | 【技术设计】 | 与用户 1:1、注册时自动创建，作为数据隔离边界；单人模式无共享 |
| 3 | `item_category` | 物品分类表 | 【开题报告】 | 物品分类管理，支持层级 |
| 4 | `todo_category` | 待办分类表 | 【技术设计】 | 待办分类管理 |
| 5 | `item` | 物品表 | 【开题报告】 | 物品、购买信息、保修、有效期、耗材周期（耗材为属性，非独立子系统） |
| 6 | `todo` | 待办表 | 【开题报告】 | 日常事务、分类、完成状态 |
| 7 | `reminder` | 提醒表 | 【开题报告】 | 待办/有效期/保修/耗材更换提醒（仅站内 `IN_APP`） |
| 8 | `reminder_config` | 提醒配置表 | 【技术设计】 | 按提醒类型的提前天数与开关配置 |
| 9 | `history_record` | 历史记录表 | 【开题报告】 | 购买、维修、更换、事务完成历史（软删除保留追溯） |
| 10 | `announcement` | 公告表 | 【技术设计】 | 管理员发布全局公告，全体可见 |
| 11 | `ai_chat_session` | AI问答会话表 | 【技术设计】 | AI 智能问答会话（归属 user_id，用户仅可看/删自己会话） |
| 12 | `ai_chat_message` | AI问答消息表 | 【技术设计】 | AI 问答消息明细 |
| 13 | `ai_capture_draft` | AI辅助录入待确认表 | 【技术设计】 | AI 生成待确认表单暂存，确认前不写业务表 |
| 14 | `operation_log` | 操作日志表 | 【技术设计】 | 关键操作审计、导入导出追踪 |
| 15 | `backup_record` | 备份恢复记录表 | 【技术设计】 | 本地导出、导入、恢复记录 |

---

### 3.1 `sys_user` 用户表【开题报告】

用途：存储用户账号、认证信息、角色；满足“密码加密存储”和“按角色分用户端和管理员端”。

| 字段 | 类型 | 长度/精度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `username` | VARCHAR | 64 | 否 | - | 登录账号 | 【技术设计】 |
| `password_hash` | VARCHAR | 255 | 否 | - | 密码哈希值（bcrypt/argon2） | 【开题报告】 |
| `role` | ENUM('USER','ADMIN') | - | 否 | USER | 用户端/管理员端 | 【开题报告】 |
| `nickname` | VARCHAR | 64 | 是 | NULL | 昵称 | 【技术设计】 |
| `real_name` | VARCHAR | 64 | 是 | NULL | 真实姓名 | 【技术设计】 |
| `phone` | VARCHAR | 20 | 是 | NULL | 手机号 | 【技术设计】 |
| `email` | VARCHAR | 128 | 是 | NULL | 邮箱 | 【技术设计】 |
| `avatar_url` | VARCHAR | 512 | 是 | NULL | 头像地址 | 【技术设计】 |
| `status` | ENUM('ACTIVE','DISABLED','PENDING') | - | 否 | ACTIVE | 账号状态 | 【技术设计】 |
| `token_version` | INT | - | 否 | 1 | 令牌版本号，禁用/改角色时递增使旧 Token 失效 | 【技术设计】 |
| `last_login_at` | DATETIME(3) | - | 是 | NULL | 最后登录时间 | 【技术设计】 |
| `password_updated_at` | DATETIME(3) | - | 是 | NULL | 密码更新时间 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：无。  
唯一约束：`uk_sys_user_username`、`uk_sys_user_phone`、`uk_sys_user_email`。  
索引（均【技术设计】）：`idx_sys_user_status_role(status, role)`。

---

### 3.2 `family_space` 家庭空间表【技术设计】

用途：作为用户数据的隔离边界，贴合开题报告“个人家庭空间”表述而保留。**与用户 1:1，注册成功即自动创建默认家庭空间**；`family_id` 是各业务表的隔离键。单人模式下无成员邀请、无共享、无空间内权限管理，原 `family_member` 表已删除。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `name` | VARCHAR | 100 | 否 | - | 家庭空间名称 | 【技术设计】 |
| `owner_user_id` | BIGINT UNSIGNED | - | 否 | - | 拥有者用户 ID（每用户唯一对应一个空间） | 【技术设计】 |
| `description` | VARCHAR | 500 | 是 | NULL | 描述 | 【技术设计】 |
| `status` | ENUM('ACTIVE','ARCHIVED') | - | 否 | ACTIVE | 空间状态 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：`owner_user_id → sys_user.id ON DELETE RESTRICT`。  
唯一约束：`uk_family_space_owner(owner_user_id)`（1:1 强约束，一个用户仅有一个空间）。  
索引：唯一索引 `uk_family_space_owner(owner_user_id)` 已覆盖拥有者查询；另有 `idx_family_space_status(status)`。

---

### 3.3 `item_category` 物品分类表【开题报告】

用途：物品分类管理，支持父子层级。分类统一由管理员端维护（用户端只读，无分类增删改入口）；`family_id IS NULL` 表示全局预设分类。**家庭自定义分类为预留扩展位：`family_id` 支持非空值，但当前版本不开放用户端维护入口、暂不启用**；若后续开放，需在功能清单新增用户端分类维护页。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `family_id` | BIGINT UNSIGNED | - | 是 | NULL | 所属家庭空间；NULL=管理员端维护的全局预设分类 | 【技术设计】 |
| `name` | VARCHAR | 64 | 否 | - | 分类名称 | 【技术设计】 |
| `parent_id` | BIGINT UNSIGNED | - | 否 | 0 | 父分类 ID，0 表示根 | 【技术设计】 |
| `icon` | VARCHAR | 128 | 是 | NULL | 图标标识 | 【技术设计】 |
| `sort_order` | INT | - | 否 | 0 | 排序值 | 【技术设计】 |
| `status` | ENUM('ACTIVE','DISABLED') | - | 否 | ACTIVE | 分类状态 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：`family_id → family_space.id CASCADE`（`NULL` 行不受外键约束）；`parent_id` 采用 0 哨兵值，不建自引用外键以避免 0 值约束复杂度。  
唯一约束：`uk_item_category_space_parent_name(family_id, parent_id, name)`；注意 MySQL 中 `family_id` 为 `NULL` 时唯一索引不生效，全局预设分类的同名查重由应用层保证。  
索引：`idx_item_category_space_parent(family_id, parent_id, sort_order)`；物品关联全局预设分类或空间自定义分类均可，删除分类按“置未分类”处理（`item.category_id` 置 `NULL`）。

---

### 3.4 `todo_category` 待办分类表【技术设计】

用途：支撑“待办分类”功能。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `family_id` | BIGINT UNSIGNED | - | 否 | - | 所属家庭空间 | 【技术设计】 |
| `name` | VARCHAR | 64 | 否 | - | 分类名称 | 【技术设计】 |
| `parent_id` | BIGINT UNSIGNED | - | 否 | 0 | 父分类 ID，0 表示根 | 【技术设计】 |
| `icon` | VARCHAR | 128 | 是 | NULL | 图标标识 | 【技术设计】 |
| `sort_order` | INT | - | 否 | 0 | 排序值 | 【技术设计】 |
| `status` | ENUM('ACTIVE','DISABLED') | - | 否 | ACTIVE | 分类状态 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：`family_id → family_space.id CASCADE`。  
唯一约束：`uk_todo_category_space_parent_name(family_id, parent_id, name)`。  
索引：`idx_todo_category_space_parent(family_id, parent_id, sort_order)`。

---

### 3.5 `item` 物品表【开题报告】

用途：物品主体信息，包含购买信息、保修期限、有效期、耗材更换周期，支撑物品管理和统计分析。

| 字段 | 类型 | 长度/精度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `family_id` | BIGINT UNSIGNED | - | 否 | - | 所属家庭空间 | 【技术设计】 |
| `category_id` | BIGINT UNSIGNED | - | 是 | NULL | 物品分类 | 【技术设计】 |
| `name` | VARCHAR | 120 | 否 | - | 物品名称 | 【技术设计】 |
| `spec_model` | VARCHAR | 120 | 是 | NULL | 规格型号 | 【技术设计】 |
| `barcode` | VARCHAR | 64 | 是 | NULL | 条码/二维码 | 【技术设计】 |
| `quantity` | INT | - | 否 | 1 | 数量 | 【技术设计】 |
| `unit` | VARCHAR | 20 | 是 | 件 | 单位 | 【技术设计】 |
| `location` | VARCHAR | 120 | 是 | NULL | 存放位置 | 【技术设计】 |
| `purchase_date` | DATE | - | 是 | NULL | 购买日期 | 【技术设计】 |
| `purchase_channel` | VARCHAR | 80 | 是 | NULL | 购买渠道 | 【技术设计】 |
| `purchase_amount` | DECIMAL | 12,2 | 是 | NULL | 购买金额（F06 购买支出唯一金额来源，不从文本解析）；统一人民币，无 `currency` 字段（Q8） | 【技术设计】 |
| `purchase_info` | VARCHAR | 255 | 是 | NULL | 购买信息文本备注（与金额字段分离） | 【技术设计】 |
| `warranty_start_date` | DATE | - | 是 | NULL | 保修开始日 | 【技术设计】 |
| `warranty_end_date` | DATE | - | 是 | NULL | 保修结束日 | 【技术设计】 |
| `expiry_date` | DATE | - | 是 | NULL | 有效期至 | 【技术设计】 |
| `is_consumable` | TINYINT(1) | - | 否 | 0 | 是否耗材；**耗材为物品属性，非独立耗材子系统**（Q6） | 【技术设计】 |
| `replacement_cycle_days` | INT | - | 是 | NULL | 更换周期（天） | 【技术设计】 |
| `last_replaced_date` | DATE | - | 是 | NULL | 上次更换日期 | 【技术设计】 |
| `next_replace_date` | DATE | - | 是 | NULL | 下次更换日期 | 【技术设计】 |
| `status` | ENUM('IN_USE','IDLE','REPAIRING','EXPIRED','DISCARDED','LOST') | - | 否 | IN_USE | 物品状态 | 【技术设计】 |
| `image_url` | VARCHAR | 512 | 是 | NULL | 物品照片，**仅单张图片**（Q5）；不做多图/附件表 | 【技术设计】 |
| `remark` | VARCHAR | 500 | 是 | NULL | 备注 | 【技术设计】 |
| `source` | ENUM('MANUAL','AI','IMPORT') | - | 否 | MANUAL | 录入来源 | 【技术设计】 |
| `created_by` / `updated_by` | BIGINT UNSIGNED | - | 是 | NULL | 创建人/修改人 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：`family_id CASCADE`、`category_id SET NULL`、`created_by SET NULL`、`updated_by SET NULL`。  
唯一约束：`uk_item_space_barcode(family_id, barcode)`。  
索引：`idx_item_space_category(family_id, category_id, deleted_at)`、`idx_item_space_name(family_id, name)`、`idx_item_expiry(family_id, expiry_date)`、`idx_item_warranty(family_id, warranty_end_date)`、`idx_item_next_replace(family_id, next_replace_date)`、`idx_item_purchase_date(family_id, purchase_date)`。

---

### 3.6 `todo` 待办表【开题报告】

用途：日常事务主体，支持添加、编辑、删除、分类、完成状态。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `family_id` | BIGINT UNSIGNED | - | 否 | - | 所属家庭空间 | 【技术设计】 |
| `category_id` | BIGINT UNSIGNED | - | 是 | NULL | 待办分类 | 【技术设计】 |
| `title` | VARCHAR | 200 | 否 | - | 待办标题 | 【技术设计】 |
| `description` | TEXT | - | 是 | NULL | 详细描述 | 【技术设计】 |
| `status` | ENUM('PENDING','IN_PROGRESS','COMPLETED','CANCELLED') | - | 否 | PENDING | 完成状态 | 【技术设计】 |
| `priority` | ENUM('LOW','MEDIUM','HIGH','URGENT') | - | 否 | MEDIUM | 优先级 | 【技术设计】 |
| `due_at` | DATETIME(3) | - | 是 | NULL | 截止时间 | 【技术设计】 |
| `completed_at` | DATETIME(3) | - | 是 | NULL | 完成时间 | 【技术设计】 |
| `assignee_id` | BIGINT UNSIGNED | - | 是 | NULL | 负责人 | 【技术设计】 |
| `is_all_day` | TINYINT(1) | - | 否 | 0 | 是否全天事务 | 【技术设计】 |
| `source` | ENUM('MANUAL','AI','IMPORT') | - | 否 | MANUAL | 录入来源 | 【技术设计】 |
| `created_by` / `updated_by` | BIGINT UNSIGNED | - | 是 | NULL | 创建人/修改人 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：`family_id CASCADE`、`category_id SET NULL`、`assignee_id SET NULL`、`created_by SET NULL`、`updated_by SET NULL`。  
唯一约束：无。  
索引：`idx_todo_space_status_due(family_id, status, due_at)`、`idx_todo_space_category(family_id, category_id)`、`idx_todo_assignee_status(assignee_id, status)`。

---

### 3.7 `reminder` 提醒表【开题报告】

用途：统一支撑待办提醒、物品有效期提醒、设备保修提醒、耗材更换提醒。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `family_id` | BIGINT UNSIGNED | - | 否 | - | 所属家庭空间 | 【技术设计】 |
| `business_type` | ENUM('TODO','ITEM') | - | 否 | - | 业务对象类型 | 【技术设计】 |
| `business_id` | BIGINT UNSIGNED | - | 否 | - | 业务对象 ID | 【技术设计】 |
| `reminder_type` | ENUM('TODO_DUE','ITEM_EXPIRY','WARRANTY_EXPIRY','CONSUMABLE_REPLACE') | - | 否 | - | 提醒类型（固定四类，与后端对齐） | 【技术设计】 |
| `title` | VARCHAR | 200 | 否 | - | 提醒标题 | 【技术设计】 |
| `remind_at` | DATETIME(3) | - | 否 | - | 首次提醒时间 | 【技术设计】 |
| `advance_minutes` | INT | - | 否 | 0 | 提前提醒分钟数 | 【技术设计】 |
| `repeat_rule` | VARCHAR | 64 | 是 | NULL | 重复规则（如每周/每月） | 【技术设计】 |
| `next_remind_at` | DATETIME(3) | - | 是 | NULL | 下次提醒时间 | 【技术设计】 |
| `channel` | ENUM('IN_APP') | - | 否 | IN_APP | 提醒渠道；**第一版仅站内提醒 IN_APP**（Q7），不接短信/微信订阅消息 | 【技术设计】 |
| `status` | ENUM('PENDING','SENT','DONE','CANCELLED') | - | 否 | PENDING | 提醒状态 | 【技术设计】 |
| `level` | ENUM('UPCOMING','OVERDUE') | - | 否 | UPCOMING | 提醒等级：即将到期/已逾期（与后端 upcoming/overdue 对齐） | 【技术设计】 |
| `last_sent_at` | DATETIME(3) | - | 是 | NULL | 上次发送时间 | 【技术设计】 |
| `source` | ENUM('MANUAL','AI','SYSTEM') | - | 否 | MANUAL | 创建来源 | 【技术设计】 |
| `created_by` | BIGINT UNSIGNED | - | 是 | NULL | 创建人 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：`family_id CASCADE`、`created_by SET NULL`。  
说明：`business_type + business_id` 为多态关联，不建物理外键；通过索引与业务层校验保证一致性。  
唯一约束：无。  
索引：`idx_reminder_space_status_time(family_id, status, remind_at)`、`idx_reminder_business(family_id, business_type, business_id, status)`、`idx_reminder_next(family_id, status, next_remind_at)`。

---

### 3.8 `reminder_config` 提醒配置表【技术设计】

用途：按提醒类型配置默认提前提醒天数与开关，供生成提醒时取默认值（与后端 reminder_config 需求对齐）。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `family_id` | BIGINT UNSIGNED | - | 否 | - | 所属家庭空间 | 【技术设计】 |
| `reminder_type` | ENUM('TODO_DUE','ITEM_EXPIRY','WARRANTY_EXPIRY','CONSUMABLE_REPLACE') | - | 否 | - | 提醒类型 | 【技术设计】 |
| `lead_days` | INT | - | 否 | 1 | 提前提醒天数 | 【技术设计】 |
| `enabled` | TINYINT(1) | - | 否 | 1 | 是否启用该类提醒 | 【技术设计】 |
| `updated_by` | BIGINT UNSIGNED | - | 是 | NULL | 修改人 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：`family_id → family_space.id CASCADE`、`updated_by → sys_user.id SET NULL`。  
唯一约束：`uk_reminder_config_family_type(family_id, reminder_type)`。  
索引：唯一索引即覆盖按空间+类型查询。

---

### 3.9 `history_record` 历史记录表【开题报告】

用途：统一记录物品购买/维修/更换、事务完成情况，支撑时间线与统计分析。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `family_id` | BIGINT UNSIGNED | - | 否 | - | 所属家庭空间 | 【技术设计】 |
| `record_type` | ENUM('PURCHASE','REPAIR','REPLACEMENT','TODO_COMPLETE') | - | 否 | - | 记录类型 | 【技术设计】 |
| `target_type` | ENUM('ITEM','TODO') | - | 是 | NULL | 目标类型 | 【技术设计】 |
| `target_id` | BIGINT UNSIGNED | - | 是 | NULL | 目标 ID（多态） | 【技术设计】 |
| `item_id` | BIGINT UNSIGNED | - | 是 | NULL | 关联物品（便于统计） | 【技术设计】 |
| `todo_id` | BIGINT UNSIGNED | - | 是 | NULL | 关联待办（便于统计） | 【技术设计】 |
| `title` | VARCHAR | 200 | 否 | - | 记录标题 | 【技术设计】 |
| `detail` | TEXT | - | 是 | NULL | 记录详情 | 【技术设计】 |
| `category_name` | VARCHAR | 64 | 是 | NULL | 物品分类名称快照（分类删除后仍可追溯） | 【技术设计】 |
| `amount` | DECIMAL | 12,2 | 是 | NULL | 金额（购买支出等）；统一人民币，无 `currency` 字段（Q8） | 【技术设计】 |
| `occurred_at` | DATETIME(3) | - | 否 | 当前时间 | 业务发生时间 | 【技术设计】 |
| `operator_id` | BIGINT UNSIGNED | - | 是 | NULL | 操作人 | 【技术设计】 |
| `source` | ENUM('MANUAL','AI','SYSTEM','IMPORT') | - | 否 | MANUAL | 记录来源 | 【技术设计】 |
| `before_snapshot_json` | JSON | - | 是 | NULL | 变更前快照 | 【技术设计】 |
| `after_snapshot_json` | JSON | - | 是 | NULL | 变更后快照 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳；`deleted_at` 软删除保留追溯，不做物理删除（Q11） | 【技术设计】 |

主键：`id`。  
外键：`family_id CASCADE`、`operator_id SET NULL`、`item_id SET NULL`、`todo_id SET NULL`。  
唯一约束：无。  
索引：`idx_history_space_type_time(family_id, record_type, occurred_at)`、`idx_history_item(family_id, item_id, record_type)`、`idx_history_todo(family_id, todo_id, record_type)`、`idx_history_occurred(family_id, occurred_at)`。

---

### 3.10 `announcement` 公告表【技术设计】

用途：管理员发布**全局公告**，全体用户可见；不含 `family_id`，无空间公告（Q9）。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `publisher_id` | BIGINT UNSIGNED | - | 是 | NULL | 发布管理员 | 【技术设计】 |
| `title` | VARCHAR | 200 | 否 | - | 标题 | 【技术设计】 |
| `content` | TEXT | - | 否 | - | 正文 | 【技术设计】 |
| `level` | ENUM('NORMAL','IMPORTANT') | - | 否 | NORMAL | 公告级别 | 【技术设计】 |
| `status` | ENUM('DRAFT','PUBLISHED','OFFLINE') | - | 否 | DRAFT | 发布状态 | 【技术设计】 |
| `published_at` | DATETIME(3) | - | 是 | NULL | 发布时间 | 【技术设计】 |
| `expires_at` | DATETIME(3) | - | 是 | NULL | 过期时间 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：`publisher_id SET NULL`。  
唯一约束：无。  
索引：`idx_announcement_status(status, published_at)`、`idx_announcement_published(published_at, expires_at)`。

---

### 3.11 `ai_chat_session` AI问答会话表【技术设计】

用途：AI 智能问答的会话主体。会话归属 `user_id`；**用户仅可查看、删除自己名下的会话**（Q12），服务端须按 `user_id` 强制过滤，禁止越权访问他人会话。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `family_id` | BIGINT UNSIGNED | - | 否 | - | 所属家庭空间 | 【技术设计】 |
| `user_id` | BIGINT UNSIGNED | - | 否 | - | 会话用户 | 【技术设计】 |
| `title` | VARCHAR | 200 | 是 | NULL | 会话标题 | 【技术设计】 |
| `model` | VARCHAR | 64 | 是 | NULL | 使用的模型标识 | 【技术设计】 |
| `status` | ENUM('ACTIVE','ARCHIVED','DELETED') | - | 否 | ACTIVE | 会话状态 | 【技术设计】 |
| `context_json` | JSON | - | 是 | NULL | 会话上下文摘要 | 【技术设计】 |
| `last_message_at` | DATETIME(3) | - | 是 | NULL | 最后消息时间 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：`family_id CASCADE`、`user_id CASCADE`。  
唯一约束：无。  
索引：`idx_ai_session_user(user_id, status, last_message_at)`、`idx_ai_session_space(family_id, status)`。

---

### 3.12 `ai_chat_message` AI问答消息表【技术设计】

用途：存储用户提问与 AI 回答消息。消息随会话归属用户：**用户仅可查看、删除自己会话下的消息**（Q12），权限通过 `session_id → ai_chat_session.user_id` 校验。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `session_id` | BIGINT UNSIGNED | - | 否 | - | 会话 ID | 【技术设计】 |
| `role` | ENUM('USER','ASSISTANT','SYSTEM') | - | 否 | - | 消息角色 | 【技术设计】 |
| `content` | TEXT | - | 否 | - | 消息内容 | 【技术设计】 |
| `token_count` | INT | - | 是 | NULL | Token 数 | 【技术设计】 |
| `latency_ms` | INT | - | 是 | NULL | 响应耗时 | 【技术设计】 |
| `reference_json` | JSON | - | 是 | NULL | 引用来源/检索依据（对应后端 sources_json） | 【技术设计】 |
| `trace_id` | VARCHAR | 64 | 是 | NULL | 链路追踪 ID | 【技术设计】 |
| `prompt_version` | VARCHAR | 32 | 是 | NULL | 提示词版本号 | 【技术设计】 |
| `feedback` | ENUM('GOOD','BAD') | - | 是 | NULL | 用户反馈 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：`session_id → ai_chat_session.id CASCADE`。  
唯一约束：无。  
索引：`idx_ai_message_session(session_id, created_at)`、`idx_ai_message_role(session_id, role)`。

---

### 3.13 `ai_capture_draft` AI辅助录入待确认表【技术设计】

用途：AI 辅助录入两阶段（Q2）：自然语言解析 → 待确认表单 → 用户确认 → 写入 MySQL。AI 解析结果先写入本表，**`status='PENDING'` 时严禁写入 `item`/`todo`/`reminder` 等任何业务表**；只有用户显式确认后才落业务表。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `family_id` | BIGINT UNSIGNED | - | 否 | - | 所属家庭空间 | 【技术设计】 |
| `user_id` | BIGINT UNSIGNED | - | 是 | NULL | 发起人 | 【技术设计】 |
| `source_message_id` | BIGINT UNSIGNED | - | 是 | NULL | 来源 AI 消息 | 【技术设计】 |
| `target_type` | ENUM('ITEM','TODO','REMINDER') | - | 否 | - | 目标业务类型 | 【技术设计】 |
| `form_type` | VARCHAR | 64 | 否 | - | 表单类型标识 | 【技术设计】 |
| `raw_text` | TEXT | - | 是 | NULL | 原始输入文本 | 【技术设计】 |
| `suggested_json` | JSON | - | 否 | - | AI 建议表单 JSON | 【技术设计】 |
| `confidence` | DECIMAL | 5,4 | 是 | NULL | 置信度 0~1 | 【技术设计】 |
| `status` | ENUM('PENDING','CONFIRMED','DISCARDED','EXPIRED') | - | 否 | PENDING | 草稿状态 | 【技术设计】 |
| `confirmed_payload_json` | JSON | - | 是 | NULL | 用户确认后的数据 | 【技术设计】 |
| `related_item_id` | BIGINT UNSIGNED | - | 是 | NULL | 确认后生成的物品 | 【技术设计】 |
| `related_todo_id` | BIGINT UNSIGNED | - | 是 | NULL | 确认后生成的待办 | 【技术设计】 |
| `confirmed_by` | BIGINT UNSIGNED | - | 是 | NULL | 确认人 | 【技术设计】 |
| `confirmed_at` | DATETIME(3) | - | 是 | NULL | 确认时间 | 【技术设计】 |
| `expires_at` | DATETIME(3) | - | 是 | NULL | 草稿过期时间 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：`family_id CASCADE`、`user_id SET NULL`、`source_message_id SET NULL`、`related_item_id SET NULL`、`related_todo_id SET NULL`、`confirmed_by SET NULL`。  
唯一约束：无。  
索引：`idx_ai_draft_space_status(family_id, status, created_at)`、`idx_ai_draft_user(user_id, status)`、`idx_ai_draft_expires(status, expires_at)`。

---

### 3.14 `operation_log` 操作日志表【技术设计】

用途：记录关键操作、AI 确认、导入导出/恢复结果，支持审计与问题追踪。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `family_id` | BIGINT UNSIGNED | - | 是 | NULL | 所属空间 | 【技术设计】 |
| `operator_id` | BIGINT UNSIGNED | - | 是 | NULL | 操作人 | 【技术设计】 |
| `module` | VARCHAR | 64 | 否 | - | 模块名 | 【技术设计】 |
| `action` | VARCHAR | 64 | 否 | - | 操作类型 | 【技术设计】 |
| `target_type` | VARCHAR | 64 | 是 | NULL | 目标类型 | 【技术设计】 |
| `target_id` | BIGINT UNSIGNED | - | 是 | NULL | 目标 ID | 【技术设计】 |
| `before_data_json` | JSON | - | 是 | NULL | 变更前数据 | 【技术设计】 |
| `after_data_json` | JSON | - | 是 | NULL | 变更后数据 | 【技术设计】 |
| `ip` | VARCHAR | 64 | 是 | NULL | 客户端 IP | 【技术设计】 |
| `user_agent` | VARCHAR | 512 | 是 | NULL | UA | 【技术设计】 |
| `request_id` | VARCHAR | 64 | 是 | NULL | 请求追踪 ID | 【技术设计】 |
| `result` | ENUM('SUCCESS','FAILED') | - | 否 | SUCCESS | 操作结果 | 【技术设计】 |
| `error_message` | VARCHAR | 500 | 是 | NULL | 错误信息 | 【技术设计】 |
| `created_at` | DATETIME(3) | - | 否 | 当前时间 | 创建时间 | 【技术设计】 |

主键：`id`。  
外键：`family_id SET NULL`、`operator_id SET NULL`。  
唯一约束：无。  
索引：`idx_operation_log_space_time(family_id, created_at)`、`idx_operation_log_operator(operator_id, created_at)`、`idx_operation_log_target(target_type, target_id)`。

---

### 3.15 `backup_record` 备份恢复记录表【技术设计】

用途：记录本地导出、导入、恢复行为，支撑数据备份恢复功能的可追溯性。**用户只能备份/恢复自己家庭空间的数据**（`family_id` + `owner_user_id` 限定）；系统级全库备份与清理由管理员执行，两者严格隔离（Q3）。

| 字段 | 类型 | 长度 | 为空 | 默认 | 说明 | 来源 |
|---|---|---:|---|---|---|---|
| `id` | BIGINT UNSIGNED | - | 否 | 自增 | 主键 | 【技术设计】 |
| `family_id` | BIGINT UNSIGNED | - | 是 | NULL | NULL=全库备份 | 【技术设计】 |
| `owner_user_id` | BIGINT UNSIGNED | - | 是 | NULL | 个人备份归属用户 | 【技术设计】 |
| `operator_id` | BIGINT UNSIGNED | - | 是 | NULL | 操作人 | 【技术设计】 |
| `operation_type` | ENUM('EXPORT','IMPORT','RESTORE') | - | 否 | - | 操作类型 | 【技术设计】 |
| `scope` | ENUM('FULL','SPACE') | - | 否 | - | 备份范围 | 【技术设计】 |
| `file_name` | VARCHAR | 255 | 是 | NULL | 文件名 | 【技术设计】 |
| `file_path` | VARCHAR | 512 | 是 | NULL | 本地文件路径 | 【技术设计】 |
| `file_size` | BIGINT UNSIGNED | - | 是 | NULL | 文件字节数 | 【技术设计】 |
| `checksum` | VARCHAR | 128 | 是 | NULL | 校验值（SHA-256 等） | 【技术设计】 |
| `format` | ENUM('SQL','JSON','XLSX') | - | 否 | SQL | 文件格式 | 【技术设计】 |
| `status` | ENUM('RUNNING','SUCCESS','FAILED') | - | 否 | RUNNING | 执行状态 | 【技术设计】 |
| `progress` | TINYINT UNSIGNED | - | 否 | 0 | 进度百分比 0~100 | 【技术设计】 |
| `row_counts_json` | JSON | - | 是 | NULL | 各表行数统计 | 【技术设计】 |
| `restored_from_id` | BIGINT UNSIGNED | - | 是 | NULL | 来源备份记录 ID | 【技术设计】 |
| `started_at` | DATETIME(3) | - | 否 | 当前时间 | 开始时间 | 【技术设计】 |
| `finished_at` | DATETIME(3) | - | 是 | NULL | 结束时间 | 【技术设计】 |
| `error_message` | VARCHAR | 500 | 是 | NULL | 错误信息 | 【技术设计】 |
| `created_at` / `updated_at` / `deleted_at` | DATETIME(3) | - | 否/否/是 | 当前时间/当前时间/NULL | 通用时间戳、软删除 | 【技术设计】 |

主键：`id`。  
外键：`family_id SET NULL`、`operator_id SET NULL`、`restored_from_id → backup_record.id SET NULL`。  
唯一约束：无。  
索引：`idx_backup_space_type(family_id, operation_type, created_at)`、`idx_backup_status(status, created_at)`、`idx_backup_owner(owner_user_id, created_at)`。

---

### 3.16 DDL 建表语句（MySQL 语法，【技术设计】）

```sql
-- 以 MySQL 8.0 为基线；若使用 MySQL 5.7，请将 JSON 调整为 TEXT，并移除 CHECK 约束（改由应用层校验）。
-- 排序规则：MySQL 8.0 推荐 utf8mb4_0900_ai_ci；MySQL 5.7 使用 utf8mb4_unicode_ci。

CREATE TABLE IF NOT EXISTS sys_user (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  username VARCHAR(64) NOT NULL COMMENT '【技术设计】登录账号',
  password_hash VARCHAR(255) NOT NULL COMMENT '【开题报告】密码加密存储结果',
  role ENUM('USER','ADMIN') NOT NULL DEFAULT 'USER' COMMENT '【开题报告】角色：用户端/管理员端',
  nickname VARCHAR(64) DEFAULT NULL COMMENT '【技术设计】昵称',
  real_name VARCHAR(64) DEFAULT NULL COMMENT '【技术设计】真实姓名',
  phone VARCHAR(20) DEFAULT NULL COMMENT '【技术设计】手机号',
  email VARCHAR(128) DEFAULT NULL COMMENT '【技术设计】邮箱',
  avatar_url VARCHAR(512) DEFAULT NULL COMMENT '【技术设计】头像地址',
  status ENUM('ACTIVE','DISABLED','PENDING') NOT NULL DEFAULT 'ACTIVE' COMMENT '【技术设计】账号状态',
  token_version INT NOT NULL DEFAULT 1 COMMENT '【技术设计】令牌版本号，禁用/改角色后递增使旧Token失效',
  last_login_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】最后登录时间',
  password_updated_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】密码更新时间',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_sys_user_username (username),
  UNIQUE KEY uk_sys_user_phone (phone),
  UNIQUE KEY uk_sys_user_email (email),
  KEY idx_sys_user_status_role (status, role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【开题报告】用户表：账号、认证与角色';

CREATE TABLE IF NOT EXISTS family_space (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  name VARCHAR(100) NOT NULL COMMENT '【技术设计】家庭空间名称',
  owner_user_id BIGINT UNSIGNED NOT NULL COMMENT '【技术设计】拥有者用户ID',
  description VARCHAR(500) DEFAULT NULL COMMENT '【技术设计】描述',
  status ENUM('ACTIVE','ARCHIVED') NOT NULL DEFAULT 'ACTIVE' COMMENT '【技术设计】空间状态',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_family_space_owner (owner_user_id),
  KEY idx_family_space_status (status),
  CONSTRAINT fk_family_space_owner FOREIGN KEY (owner_user_id) REFERENCES sys_user (id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【技术设计】家庭空间表：与用户1:1、注册自动创建，数据隔离边界';

CREATE TABLE IF NOT EXISTS item_category (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  family_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】家庭空间ID；NULL=管理员端维护的全局预设分类',
  name VARCHAR(64) NOT NULL COMMENT '【技术设计】分类名称',
  parent_id BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '【技术设计】父分类ID，0表示根',
  icon VARCHAR(128) DEFAULT NULL COMMENT '【技术设计】图标',
  sort_order INT NOT NULL DEFAULT 0 COMMENT '【技术设计】排序值',
  status ENUM('ACTIVE','DISABLED') NOT NULL DEFAULT 'ACTIVE' COMMENT '【技术设计】状态',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_item_category_space_parent_name (family_id, parent_id, name),
  KEY idx_item_category_space_parent (family_id, parent_id, sort_order),
  CONSTRAINT fk_item_category_space FOREIGN KEY (family_id) REFERENCES family_space (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【开题报告】物品分类表';

CREATE TABLE IF NOT EXISTS todo_category (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  family_id BIGINT UNSIGNED NOT NULL COMMENT '【技术设计】家庭空间ID',
  name VARCHAR(64) NOT NULL COMMENT '【技术设计】分类名称',
  parent_id BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '【技术设计】父分类ID，0表示根',
  icon VARCHAR(128) DEFAULT NULL COMMENT '【技术设计】图标',
  sort_order INT NOT NULL DEFAULT 0 COMMENT '【技术设计】排序值',
  status ENUM('ACTIVE','DISABLED') NOT NULL DEFAULT 'ACTIVE' COMMENT '【技术设计】状态',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_todo_category_space_parent_name (family_id, parent_id, name),
  KEY idx_todo_category_space_parent (family_id, parent_id, sort_order),
  CONSTRAINT fk_todo_category_space FOREIGN KEY (family_id) REFERENCES family_space (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【技术设计】待办分类表';

CREATE TABLE IF NOT EXISTS item (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  family_id BIGINT UNSIGNED NOT NULL COMMENT '【技术设计】家庭空间ID',
  category_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】物品分类ID',
  name VARCHAR(120) NOT NULL COMMENT '【技术设计】物品名称',
  spec_model VARCHAR(120) DEFAULT NULL COMMENT '【技术设计】规格型号',
  barcode VARCHAR(64) DEFAULT NULL COMMENT '【技术设计】条码/二维码',
  quantity INT NOT NULL DEFAULT 1 COMMENT '【技术设计】数量',
  unit VARCHAR(20) DEFAULT '件' COMMENT '【技术设计】单位',
  location VARCHAR(120) DEFAULT NULL COMMENT '【技术设计】存放位置',
  purchase_date DATE DEFAULT NULL COMMENT '【技术设计】购买日期',
  purchase_channel VARCHAR(80) DEFAULT NULL COMMENT '【技术设计】购买渠道',
  purchase_amount DECIMAL(12,2) DEFAULT NULL COMMENT '【技术设计】购买金额（统计唯一金额来源，统一人民币，无currency字段）',
  purchase_info VARCHAR(255) DEFAULT NULL COMMENT '【技术设计】购买信息文本备注',
  warranty_start_date DATE DEFAULT NULL COMMENT '【技术设计】保修开始日',
  warranty_end_date DATE DEFAULT NULL COMMENT '【技术设计】保修结束日',
  expiry_date DATE DEFAULT NULL COMMENT '【技术设计】有效期至',
  is_consumable TINYINT(1) NOT NULL DEFAULT 0 COMMENT '【技术设计】是否耗材（耗材为物品属性，非独立子系统）',
  replacement_cycle_days INT DEFAULT NULL COMMENT '【技术设计】更换周期（天）',
  last_replaced_date DATE DEFAULT NULL COMMENT '【技术设计】上次更换日期',
  next_replace_date DATE DEFAULT NULL COMMENT '【技术设计】下次更换日期',
  status ENUM('IN_USE','IDLE','REPAIRING','EXPIRED','DISCARDED','LOST') NOT NULL DEFAULT 'IN_USE' COMMENT '【技术设计】物品状态',
  image_url VARCHAR(512) DEFAULT NULL COMMENT '【技术设计】物品照片（仅单张图片）',
  remark VARCHAR(500) DEFAULT NULL COMMENT '【技术设计】备注',
  source ENUM('MANUAL','AI','IMPORT') NOT NULL DEFAULT 'MANUAL' COMMENT '【技术设计】录入来源',
  created_by BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】创建人',
  updated_by BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】修改人',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_item_space_barcode (family_id, barcode),
  KEY idx_item_space_category (family_id, category_id, deleted_at),
  KEY idx_item_space_name (family_id, name),
  KEY idx_item_expiry (family_id, expiry_date),
  KEY idx_item_warranty (family_id, warranty_end_date),
  KEY idx_item_next_replace (family_id, next_replace_date),
  KEY idx_item_purchase_date (family_id, purchase_date),
  CONSTRAINT fk_item_space FOREIGN KEY (family_id) REFERENCES family_space (id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_item_category FOREIGN KEY (category_id) REFERENCES item_category (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_item_created_by FOREIGN KEY (created_by) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_item_updated_by FOREIGN KEY (updated_by) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT chk_item_purchase_amount_nonneg CHECK (purchase_amount IS NULL OR purchase_amount >= 0),
  CONSTRAINT chk_item_replacement_cycle_positive CHECK (replacement_cycle_days IS NULL OR replacement_cycle_days > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【开题报告】物品表：物品、购买信息、保修与有效期';

CREATE TABLE IF NOT EXISTS todo (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  family_id BIGINT UNSIGNED NOT NULL COMMENT '【技术设计】家庭空间ID',
  category_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】待办分类ID',
  title VARCHAR(200) NOT NULL COMMENT '【技术设计】待办标题',
  description TEXT DEFAULT NULL COMMENT '【技术设计】详细描述',
  status ENUM('PENDING','IN_PROGRESS','COMPLETED','CANCELLED') NOT NULL DEFAULT 'PENDING' COMMENT '【技术设计】完成状态',
  priority ENUM('LOW','MEDIUM','HIGH','URGENT') NOT NULL DEFAULT 'MEDIUM' COMMENT '【技术设计】优先级',
  due_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】截止时间',
  completed_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】完成时间',
  assignee_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】负责人',
  is_all_day TINYINT(1) NOT NULL DEFAULT 0 COMMENT '【技术设计】是否全天事务',
  source ENUM('MANUAL','AI','IMPORT') NOT NULL DEFAULT 'MANUAL' COMMENT '【技术设计】录入来源',
  created_by BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】创建人',
  updated_by BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】修改人',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  KEY idx_todo_space_status_due (family_id, status, due_at),
  KEY idx_todo_space_category (family_id, category_id),
  KEY idx_todo_assignee_status (assignee_id, status),
  CONSTRAINT fk_todo_space FOREIGN KEY (family_id) REFERENCES family_space (id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_todo_category FOREIGN KEY (category_id) REFERENCES todo_category (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_todo_assignee FOREIGN KEY (assignee_id) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_todo_created_by FOREIGN KEY (created_by) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_todo_updated_by FOREIGN KEY (updated_by) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【开题报告】待办表：日常事务与完成状态';

CREATE TABLE IF NOT EXISTS reminder (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  family_id BIGINT UNSIGNED NOT NULL COMMENT '【技术设计】家庭空间ID',
  business_type ENUM('TODO','ITEM') NOT NULL COMMENT '【技术设计】业务对象类型',
  business_id BIGINT UNSIGNED NOT NULL COMMENT '【技术设计】业务对象ID',
  reminder_type ENUM('TODO_DUE','ITEM_EXPIRY','WARRANTY_EXPIRY','CONSUMABLE_REPLACE') NOT NULL COMMENT '【技术设计】提醒类型（固定四类）',
  title VARCHAR(200) NOT NULL COMMENT '【技术设计】提醒标题',
  remind_at DATETIME(3) NOT NULL COMMENT '【技术设计】首次提醒时间',
  advance_minutes INT NOT NULL DEFAULT 0 COMMENT '【技术设计】提前提醒分钟数',
  repeat_rule VARCHAR(64) DEFAULT NULL COMMENT '【技术设计】重复规则',
  next_remind_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】下次提醒时间',
  channel ENUM('IN_APP') NOT NULL DEFAULT 'IN_APP' COMMENT '【技术设计】提醒渠道：第一版仅站内提醒',
  status ENUM('PENDING','SENT','DONE','CANCELLED') NOT NULL DEFAULT 'PENDING' COMMENT '【技术设计】提醒状态',
  level ENUM('UPCOMING','OVERDUE') NOT NULL DEFAULT 'UPCOMING' COMMENT '【技术设计】提醒等级：即将到期/已逾期',
  last_sent_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】上次发送时间',
  source ENUM('MANUAL','AI','SYSTEM') NOT NULL DEFAULT 'MANUAL' COMMENT '【技术设计】创建来源',
  created_by BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】创建人',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  KEY idx_reminder_space_status_time (family_id, status, remind_at),
  KEY idx_reminder_business (family_id, business_type, business_id, status),
  KEY idx_reminder_next (family_id, status, next_remind_at),
  CONSTRAINT fk_reminder_space FOREIGN KEY (family_id) REFERENCES family_space (id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_reminder_created_by FOREIGN KEY (created_by) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT chk_reminder_advance_nonneg CHECK (advance_minutes >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【开题报告】提醒表：待办/有效期/保修/耗材提醒';

CREATE TABLE IF NOT EXISTS reminder_config (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  family_id BIGINT UNSIGNED NOT NULL COMMENT '【技术设计】家庭空间ID',
  reminder_type ENUM('TODO_DUE','ITEM_EXPIRY','WARRANTY_EXPIRY','CONSUMABLE_REPLACE') NOT NULL COMMENT '【技术设计】提醒类型',
  lead_days INT NOT NULL DEFAULT 1 COMMENT '【技术设计】提前提醒天数',
  enabled TINYINT(1) NOT NULL DEFAULT 1 COMMENT '【技术设计】是否启用',
  updated_by BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】修改人',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_reminder_config_family_type (family_id, reminder_type),
  CONSTRAINT fk_reminder_config_space FOREIGN KEY (family_id) REFERENCES family_space (id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_reminder_config_updated_by FOREIGN KEY (updated_by) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT chk_reminder_config_lead_positive CHECK (lead_days >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【技术设计】提醒配置表：按类型配置提前天数与开关';

CREATE TABLE IF NOT EXISTS history_record (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  family_id BIGINT UNSIGNED NOT NULL COMMENT '【技术设计】家庭空间ID',
  record_type ENUM('PURCHASE','REPAIR','REPLACEMENT','TODO_COMPLETE') NOT NULL COMMENT '【技术设计】记录类型',
  target_type ENUM('ITEM','TODO') DEFAULT NULL COMMENT '【技术设计】目标类型',
  target_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】目标ID',
  item_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】关联物品ID',
  todo_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】关联待办ID',
  title VARCHAR(200) NOT NULL COMMENT '【技术设计】记录标题',
  detail TEXT DEFAULT NULL COMMENT '【技术设计】记录详情',
  category_name VARCHAR(64) DEFAULT NULL COMMENT '【技术设计】物品分类名称快照',
  amount DECIMAL(12,2) DEFAULT NULL COMMENT '【技术设计】金额（统一人民币）',
  occurred_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】业务发生时间',
  operator_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】操作人',
  source ENUM('MANUAL','AI','SYSTEM','IMPORT') NOT NULL DEFAULT 'MANUAL' COMMENT '【技术设计】记录来源',
  before_snapshot_json JSON DEFAULT NULL COMMENT '【技术设计】变更前快照',
  after_snapshot_json JSON DEFAULT NULL COMMENT '【技术设计】变更后快照',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  KEY idx_history_space_type_time (family_id, record_type, occurred_at),
  KEY idx_history_item (family_id, item_id, record_type),
  KEY idx_history_todo (family_id, todo_id, record_type),
  KEY idx_history_occurred (family_id, occurred_at),
  CONSTRAINT fk_history_space FOREIGN KEY (family_id) REFERENCES family_space (id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_history_operator FOREIGN KEY (operator_id) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_history_item FOREIGN KEY (item_id) REFERENCES item (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_history_todo FOREIGN KEY (todo_id) REFERENCES todo (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT chk_history_amount_nonneg CHECK (amount IS NULL OR amount >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【开题报告】历史记录表：购买/维修/更换/完成';

CREATE TABLE IF NOT EXISTS announcement (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  publisher_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】发布管理员',
  title VARCHAR(200) NOT NULL COMMENT '【技术设计】标题',
  content TEXT NOT NULL COMMENT '【技术设计】正文',
  level ENUM('NORMAL','IMPORTANT') NOT NULL DEFAULT 'NORMAL' COMMENT '【技术设计】公告级别',
  status ENUM('DRAFT','PUBLISHED','OFFLINE') NOT NULL DEFAULT 'DRAFT' COMMENT '【技术设计】发布状态',
  published_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】发布时间',
  expires_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】过期时间',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  KEY idx_announcement_status (status, published_at),
  KEY idx_announcement_published (published_at, expires_at),
  CONSTRAINT fk_announcement_publisher FOREIGN KEY (publisher_id) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【技术设计】公告表：管理员发布的全局公告，全体可见';

CREATE TABLE IF NOT EXISTS ai_chat_session (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  family_id BIGINT UNSIGNED NOT NULL COMMENT '【技术设计】家庭空间ID',
  user_id BIGINT UNSIGNED NOT NULL COMMENT '【技术设计】会话用户',
  title VARCHAR(200) DEFAULT NULL COMMENT '【技术设计】会话标题',
  model VARCHAR(64) DEFAULT NULL COMMENT '【技术设计】模型标识',
  status ENUM('ACTIVE','ARCHIVED','DELETED') NOT NULL DEFAULT 'ACTIVE' COMMENT '【技术设计】会话状态',
  context_json JSON DEFAULT NULL COMMENT '【技术设计】上下文摘要',
  last_message_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】最后消息时间',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  KEY idx_ai_session_user (user_id, status, last_message_at),
  KEY idx_ai_session_space (family_id, status),
  CONSTRAINT fk_ai_session_space FOREIGN KEY (family_id) REFERENCES family_space (id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_ai_session_user FOREIGN KEY (user_id) REFERENCES sys_user (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【技术设计】AI问答会话表';

CREATE TABLE IF NOT EXISTS ai_chat_message (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  session_id BIGINT UNSIGNED NOT NULL COMMENT '【技术设计】会话ID',
  role ENUM('USER','ASSISTANT','SYSTEM') NOT NULL COMMENT '【技术设计】消息角色',
  content TEXT NOT NULL COMMENT '【技术设计】消息内容',
  token_count INT DEFAULT NULL COMMENT '【技术设计】Token数',
  latency_ms INT DEFAULT NULL COMMENT '【技术设计】响应耗时',
  reference_json JSON DEFAULT NULL COMMENT '【技术设计】引用来源（sources_json）',
  trace_id VARCHAR(64) DEFAULT NULL COMMENT '【技术设计】链路追踪ID',
  prompt_version VARCHAR(32) DEFAULT NULL COMMENT '【技术设计】提示词版本号',
  feedback ENUM('GOOD','BAD') DEFAULT NULL COMMENT '【技术设计】用户反馈',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  KEY idx_ai_message_session (session_id, created_at),
  KEY idx_ai_message_role (session_id, role),
  KEY idx_ai_message_trace (trace_id),
  CONSTRAINT fk_ai_message_session FOREIGN KEY (session_id) REFERENCES ai_chat_session (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【技术设计】AI问答消息表';

CREATE TABLE IF NOT EXISTS ai_capture_draft (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  family_id BIGINT UNSIGNED NOT NULL COMMENT '【技术设计】家庭空间ID',
  user_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】发起人',
  source_message_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】来源AI消息',
  target_type ENUM('ITEM','TODO','REMINDER') NOT NULL COMMENT '【技术设计】目标业务类型',
  form_type VARCHAR(64) NOT NULL COMMENT '【技术设计】表单类型标识',
  raw_text TEXT DEFAULT NULL COMMENT '【技术设计】原始输入',
  suggested_json JSON NOT NULL COMMENT '【技术设计】AI建议表单JSON',
  confidence DECIMAL(5,4) DEFAULT NULL COMMENT '【技术设计】置信度',
  status ENUM('PENDING','CONFIRMED','DISCARDED','EXPIRED') NOT NULL DEFAULT 'PENDING' COMMENT '【技术设计】草稿状态',
  confirmed_payload_json JSON DEFAULT NULL COMMENT '【技术设计】用户确认后的数据',
  related_item_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】确认后生成的物品ID',
  related_todo_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】确认后生成的待办ID',
  confirmed_by BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】确认人',
  confirmed_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】确认时间',
  expires_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】草稿过期时间',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  KEY idx_ai_draft_space_status (family_id, status, created_at),
  KEY idx_ai_draft_user (user_id, status),
  KEY idx_ai_draft_expires (status, expires_at),
  CONSTRAINT fk_ai_draft_space FOREIGN KEY (family_id) REFERENCES family_space (id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_ai_draft_user FOREIGN KEY (user_id) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_ai_draft_source_message FOREIGN KEY (source_message_id) REFERENCES ai_chat_message (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_ai_draft_related_item FOREIGN KEY (related_item_id) REFERENCES item (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_ai_draft_related_todo FOREIGN KEY (related_todo_id) REFERENCES todo (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_ai_draft_confirmed_by FOREIGN KEY (confirmed_by) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT chk_ai_draft_confidence CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【技术设计】AI辅助录入待确认表';

CREATE TABLE IF NOT EXISTS operation_log (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  family_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】家庭空间ID',
  operator_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】操作人',
  module VARCHAR(64) NOT NULL COMMENT '【技术设计】模块名',
  action VARCHAR(64) NOT NULL COMMENT '【技术设计】操作类型',
  target_type VARCHAR(64) DEFAULT NULL COMMENT '【技术设计】目标类型',
  target_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】目标ID',
  before_data_json JSON DEFAULT NULL COMMENT '【技术设计】变更前数据',
  after_data_json JSON DEFAULT NULL COMMENT '【技术设计】变更后数据',
  ip VARCHAR(64) DEFAULT NULL COMMENT '【技术设计】客户端IP',
  user_agent VARCHAR(512) DEFAULT NULL COMMENT '【技术设计】UA',
  request_id VARCHAR(64) DEFAULT NULL COMMENT '【技术设计】请求追踪ID',
  result ENUM('SUCCESS','FAILED') NOT NULL DEFAULT 'SUCCESS' COMMENT '【技术设计】操作结果',
  error_message VARCHAR(500) DEFAULT NULL COMMENT '【技术设计】错误信息',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  PRIMARY KEY (id),
  KEY idx_operation_log_space_time (family_id, created_at),
  KEY idx_operation_log_operator (operator_id, created_at),
  KEY idx_operation_log_target (target_type, target_id),
  CONSTRAINT fk_operation_log_space FOREIGN KEY (family_id) REFERENCES family_space (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_operation_log_operator FOREIGN KEY (operator_id) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【技术设计】操作日志表';

CREATE TABLE IF NOT EXISTS backup_record (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '【技术设计】主键',
  family_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】NULL表示全库备份',
  owner_user_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】个人备份归属用户',
  operator_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】操作人',
  operation_type ENUM('EXPORT','IMPORT','RESTORE') NOT NULL COMMENT '【技术设计】操作类型',
  scope ENUM('FULL','SPACE') NOT NULL COMMENT '【技术设计】备份范围',
  file_name VARCHAR(255) DEFAULT NULL COMMENT '【技术设计】文件名',
  file_path VARCHAR(512) DEFAULT NULL COMMENT '【技术设计】本地文件路径',
  file_size BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】文件字节数',
  checksum VARCHAR(128) DEFAULT NULL COMMENT '【技术设计】校验值',
  format ENUM('SQL','JSON','XLSX') NOT NULL DEFAULT 'SQL' COMMENT '【技术设计】文件格式',
  status ENUM('RUNNING','SUCCESS','FAILED') NOT NULL DEFAULT 'RUNNING' COMMENT '【技术设计】执行状态',
  progress TINYINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '【技术设计】进度百分比0~100',
  row_counts_json JSON DEFAULT NULL COMMENT '【技术设计】各表行数统计',
  restored_from_id BIGINT UNSIGNED DEFAULT NULL COMMENT '【技术设计】来源备份记录ID',
  started_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】开始时间',
  finished_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】结束时间',
  error_message VARCHAR(500) DEFAULT NULL COMMENT '【技术设计】错误信息',
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '【技术设计】创建时间',
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '【技术设计】更新时间',
  deleted_at DATETIME(3) DEFAULT NULL COMMENT '【技术设计】软删除时间',
  PRIMARY KEY (id),
  KEY idx_backup_space_type (family_id, operation_type, created_at),
  KEY idx_backup_status (status, created_at),
  KEY idx_backup_owner (owner_user_id, created_at),
  CONSTRAINT fk_backup_space FOREIGN KEY (family_id) REFERENCES family_space (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_backup_operator FOREIGN KEY (operator_id) REFERENCES sys_user (id) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_backup_restored_from FOREIGN KEY (restored_from_id) REFERENCES backup_record (id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='【技术设计】备份恢复记录表';
```

---

## 4. 关键字段设计说明

### 4.1 购买信息与购买支出如何支撑统计

- `item.purchase_date`、`item.purchase_channel`、`item.purchase_amount` 保存物品当前购买快照，便于物品详情展示与按购买日期筛选。
- `history_record.record_type='PURCHASE'` + `amount` + `occurred_at` + `item_id` 是购买支出的**统计事实源**。即使物品被修改或软删除，购买历史仍保留（`history_record.deleted_at` 仅软删除、保留追溯 Q11），统计不会失真。
- 物品数量统计来自 `item`（按 `family_id`、`category_id`、`status`、`deleted_at IS NULL` 过滤）。
- 购买支出统计建议按 `history_record(family_id, record_type='PURCHASE', occurred_at)` 聚合，并通过 `item.category_id` 关联分类维度；维修/更换支出可用 `record_type='REPAIR'/'REPLACEMENT'` 的 `amount` 扩展。

### 4.2 保修期限/有效期/耗材更换周期如何支撑提醒

- 有效期提醒：`item.expiry_date` → `reminder.reminder_type='ITEM_EXPIRY'`，`remind_at` 可由有效期减 `advance_minutes` 推导。
- 设备保修提醒：`item.warranty_start_date`、`item.warranty_end_date` → `reminder.reminder_type='WARRANTY_EXPIRY'`。
- 耗材更换提醒：`item.is_consumable=1`、`replacement_cycle_days`、`last_replaced_date`、`next_replace_date` → `reminder.reminder_type='CONSUMABLE_REPLACE'`。耗材为物品属性、非独立子系统（Q6）；第一版提醒仅站内 `IN_APP`（Q7）。
- 重复提醒由 `reminder.repeat_rule` 和 `next_remind_at` 配合；发送后更新 `last_sent_at`、`status`、`next_remind_at`。
- 列表页高亮可用 `expiry_date`、`warranty_end_date`、`next_replace_date` 与当前日期比较，无需每次都依赖提醒任务。

### 4.3 历史记录的统一结构与分类型表达

采用**统一表 + 类型字段**：

- `record_type='PURCHASE'`：购买；`amount`、`item_id`、`purchase_date` 对应支出统计。
- `record_type='REPAIR'`：维修；`detail` 记录维修说明，`amount` 可记录费用。
- `record_type='REPLACEMENT'`：更换；记录耗材/设备更换，`last_replaced_date` 可同步更新到 `item`。
- `record_type='TODO_COMPLETE'`：事务完成；`todo_id`、`occurred_at` 支撑完成率与趋势统计。

统一结构的优点：时间线查询、统计聚合、审计追踪只需一张表；通过 `target_type/target_id` 保留多态扩展能力；`before_snapshot_json/after_snapshot_json` 保存变更前后快照，避免分类型表结构重复。

### 4.4 AI辅助录入（待确认表单）是否需要中间表暂存

**需要。** 【技术设计】使用 `ai_capture_draft` 作为中间表，落实 AI 辅助录入两阶段（Q2）：**未确认不得入库**。

1. AI 解析用户输入后先写入 `suggested_json`，状态为 `PENDING`，不直接写入业务表。
2. 前端渲染待确认表单；用户修改后写入 `confirmed_payload_json`。
3. 用户确认后，后端再写入 `item`/`todo`/`reminder`，并把草稿状态改为 `CONFIRMED`，记录 `related_item_id`/`related_todo_id`、`confirmed_at`。
4. 同时写入 `history_record`（如 PURCHASE）和 `operation_log`，保证业务历史与审计链完整。
5. `expires_at` + 状态 `EXPIRED` 处理长时间未确认的草稿。

---

## 5. 8项功能 → 数据表支撑对照表

| 功能 | 支撑表 | 关键字段/机制 | 说明 |
|---|---|---|---|
| 1. 家庭物品管理：添加/修改/删除/查询/分类，购买信息、保修期限 | `item`【开题报告】、`item_category`【开题报告】、`family_space`【技术设计】、`operation_log`【技术设计】 | `item.name/spec_model/quantity/location`、`category_id`、`purchase_date/purchase_channel/purchase_amount`（人民币）、`warranty_start_date/warranty_end_date`、`image_url`（单张）、`is_consumable/replacement_cycle_days/last_replaced_date/next_replace_date`（耗材属性）、`deleted_at`；分类 CRUD 用 `item_category` | 软删除实现“删除”；分类表实现分类管理；耗材为物品属性、非独立子系统；索引支撑查询 |
| 2. 日常事务管理：待办添加/编辑/删除/分类/完成状态 | `todo`【开题报告】、`todo_category`【技术设计】、`family_space`【技术设计】 | `todo.title/description/status/due_at/completed_at/category_id`、`deleted_at` | `status` 表达完成状态；`completed_at` 记录完成时间 |
| 3. 生活提醒管理：待办提醒、有效期、保修、耗材更换 | `reminder`【开题报告】、`item`【开题报告】、`todo`【开题报告】 | `business_type/business_id/reminder_type/remind_at/next_remind_at/repeat_rule/status`；`item.expiry_date/warranty_end_date/next_replace_date`；`todo.due_at` | 一张提醒表覆盖四类提醒；索引支撑待发送扫描 |
| 4. 历史记录管理：购买、维修、更换、事务完成 | `history_record`【开题报告】、`item`【开题报告】、`todo`【开题报告】 | `record_type`、`target_type/target_id`、`item_id/todo_id`、`amount`、`occurred_at` | 统一时间线；购买支出同时可用于统计 |
| 5. 数据统计分析：物品数量、购买支出、事务完成情况 | `item`【开题报告】、`history_record`【开题报告】、`todo`【开题报告】、`item_category`【开题报告】、`todo_category`【技术设计】 | `item.family_id/category_id/status/deleted_at`；`history_record.record_type='PURCHASE'/amount/occurred_at`；`todo.status/completed_at/due_at` | 数量用物品表；支出用历史表；完成情况用待办表+历史表 |
| 6. AI 智能问答 | `ai_chat_session`【技术设计】、`ai_chat_message`【技术设计】 | `session_id`、`user_id`、`role`、`content`、`reference_json`、`context_json` | 保存会话上下文与回答引用；会话归属 user_id，用户仅可查看/删除自己会话（Q12） |
| 7. AI 辅助录入：生成待确认表单 | `ai_capture_draft`【技术设计】、`ai_chat_message`【技术设计】、`item`/`todo`/`reminder`【开题报告】 | `suggested_json`、`status='PENDING'`、`confirmed_payload_json`、`related_item_id/related_todo_id` | 两阶段：解析→待确认表单→用户确认→写入业务表；confirm 前不写业务表（Q2） |
| 8. 数据备份恢复：本地导出、导入、恢复 | `backup_record`【技术设计】、`operation_log`【技术设计】、所有业务表 | `operation_type='EXPORT'/'IMPORT'/'RESTORE'`、`file_path`、`checksum`、`row_counts_json`、`restored_from_id` | 记录文件与校验值；所有表使用稳定主键和软删除便于恢复 |

---

## 6. 数据一致性与性能

### 6.1 索引建议与查询场景优化（均【技术设计】）

| 查询场景 | 推荐索引 | 说明 |
|---|---|---|
| 首页/列表按空间查物品 | `idx_item_space_category(family_id, category_id, deleted_at)`、`idx_item_space_name(family_id, name)` | 覆盖常见筛选与搜索 |
| 即将过期/保修/耗材提醒扫描 | `idx_item_expiry`、`idx_item_warranty`、`idx_item_next_replace` | 支持按日期范围扫描 |
| 提醒任务扫描待发送 | `idx_reminder_space_status_time(family_id, status, remind_at)`、`idx_reminder_next(family_id, status, next_remind_at)` | 避免全表扫描 |
| 按业务对象查提醒 | `idx_reminder_business(family_id, business_type, business_id, status)` | 多态关联必须靠索引保证效率 |
| 购买支出统计 | `idx_history_space_type_time(family_id, record_type, occurred_at)` | 按空间+类型+时间范围聚合 |
| 物品历史时间线 | `idx_history_item(family_id, item_id, record_type)` | 快速查某物品全部历史 |
| 待办完成情况 | `idx_todo_space_status_due(family_id, status, due_at)` | 按状态与截止时间筛选 |
| 操作审计 | `idx_operation_log_space_time`、`idx_operation_log_operator` | 按空间/操作人追溯 |
| AI 草稿待确认列表 | `idx_ai_draft_space_status(family_id, status, created_at)` | 只查 `PENDING` 草稿 |
| 公告展示 | `idx_announcement_status(status, published_at)`、`idx_announcement_published(published_at, expires_at)` | 全局公告按状态与时间查询，全体可见 |

补充建议：

- 所有业务查询都应以 `family_id` 作为最左前缀或强制过滤条件。
- 历史记录表数据量增长快，可按 `occurred_at` 做分区（【技术设计】）或定期归档；本阶段表结构已预留时间字段。
- 多态字段（`business_type + business_id`、`target_type + target_id`）不建物理外键，需在事务内由应用层校验存在性和空间归属一致性。
- 金额用 `DECIMAL`，避免浮点误差；统计结果如需展示“元”，统一保留两位小数。

### 6.2 数据一致性策略（【技术设计】）

1. **事务边界**：创建物品时同时写入购买历史；确认 AI 草稿时同时写业务表、历史表、草稿状态、操作日志，必须放在同一事务。
2. **空间归属校验**：所有子表写入前校验 `family_id` 与当前用户自己的家庭空间一致（每用户唯一一个空间），防止跨用户写入；AI 草稿确认时才落业务表（Q2）。
3. **状态一致性**：`todo.status='COMPLETED'` 时要求 `completed_at` 非空；`todo.status!='COMPLETED'` 时 `completed_at` 应为空；由应用层保证（MySQL 8 也可用 CHECK 扩展）。
4. **提醒一致性**：物品/待办软删除时，其提醒也应软删除或置为 `CANCELLED`，避免继续推送。
5. **历史不可变**：历史记录原则上不修改、不删除；如确需冲正，新增一条反向记录，而不是覆盖原记录。
6. **密码安全**：`password_hash` 存 bcrypt/argon2 结果，不存明文；本设计不限制算法版本，字段长度预留 255。

### 6.3 备份恢复对表结构的要求（【技术设计】）

- 所有表使用 `BIGINT UNSIGNED` 自增主键，导入时保留 ID，避免外键引用断裂。
- 软删除字段 `deleted_at` 随备份一并导出，恢复后保留删除状态。
- `backup_record.checksum` 用于校验文件完整性；`row_counts_json` 记录各表行数，便于恢复后核对。
- 用户仅可备份/恢复自己家庭空间的数据：`family_id` 非空且等于本人空间，`owner_user_id` 为本人；系统级全库备份（`family_id IS NULL`）与清理由管理员执行，与用户备份严格隔离（Q3）。
- 导入前必须预览，默认跳过冲突，禁止未经用户确认的覆盖（Q10）；单空间恢复时需处理目标空间 ID 映射冲突。
- 恢复前必须检查外键依赖和主键冲突；建议在事务中执行，失败整体回滚。
- 管理员执行的全库备份/恢复必须写入 `operation_log`（module='BACKUP'，含 scope 与目标范围），保证越权与敏感操作可审计。
- `operation_log` 可选择是否参与恢复：若需完整审计恢复，则参与；若只为业务回滚，可不覆盖新日志。
- 本地导出文件应存放在服务端受控目录，`file_path` 不暴露给前端绝对路径；敏感数据导出需记录操作日志。

### 6.4 多用户数据隔离（每用户一个空间，天然隔离，【技术设计】）

- 用户注册时自动创建唯一家庭空间，用户与空间 1:1；**每用户一个空间，天然隔离**。不做成员邀请、共享与空间内成员权限管理（Q1，`family_member` 已删除）。
- `family_space` 是唯一隔离边界；所有业务表均含 `family_id`，隔离键取当前用户自己的空间 ID。
- 用户端查询固定带 `family_id = 当前用户家庭空间ID`；用户 `role='ADMIN'` 仅代表系统管理员端，系统级操作（全库备份、全局公告、数据清理）与用户家庭数据严格隔离（Q3、Q9）。
- AI 会话按 `user_id` 归属，用户仅可查看/删除自己的会话与消息（Q12）。
- SQLAlchemy 可通过基础 Query 类、Session 事件或视图层统一注入 `family_id`/`user_id` 条件，降低漏写过滤条件的风险。
- 多态关联查询（提醒、历史、AI 草稿）必须额外校验被引用对象的 `family_id` 与当前空间一致。

---

## 7. 已确认结论（原待确认问题，2026-12-07 用户拍板）

| 编号 | 议题 | 已确认结论 | 本设计落实位置 |
|---:|---|---|---|
| Q1 | 单人使用还是多人共享？ | **单人家庭空间**：多用户各自注册、各有独立空间；不做成员邀请、共享、成员权限管理 | 删除 `family_member`；`family_space` 与用户 1:1、注册自动创建（3.2、6.4、ER §2） |
| Q2 | AI 辅助录入入库时机 | **两阶段**：自然语言解析→待确认表单→用户确认→写入 MySQL；confirm 前禁止自动入库 | `ai_capture_draft` 保留，`status='PENDING'` 不落业务表（3.13、4.4） |
| Q3 | 备份/恢复权限边界 | **用户只能备份/恢复自己的家庭数据**；系统级备份与清理由管理员执行，两者严格隔离 | `backup_record.family_id + owner_user_id` 限定（3.15、6.3） |
| Q4 | 多端兼容优先级 | uni-app 多端兼容：H5 优先开发调试→Android→微信小程序，不作为首期阻塞 | 表结构无端相关字段，不涉及变更 |
| Q5 | 物品照片单张还是多张？ | **单张图片** | `item.image_url` 仅单张，不建附件表（3.5） |
| Q6 | 耗材独立子系统？ | **耗材为物品属性**，不做独立耗材子系统 | `item.is_consumable` + 周期字段（3.5、4.2） |
| Q7 | 提醒渠道 | **仅系统内提醒**，不接短信/微信订阅消息 | `reminder.channel` 仅 `IN_APP`（3.7） |
| Q8 | 购买支出币种 | **统一人民币**，无 `currency` 字段 | `item.purchase_amount`、`history_record.amount`（1.5、3.5） |
| Q9 | 公告范围 | **管理员发布全局公告**，全体可见 | `announcement` 去掉 `family_id`（3.10、ER §2） |
| Q10 | 导入冲突策略 | **导入前必须预览，默认跳过冲突，禁止未确认覆盖** | `backup_record` 导入流程与 6.3 说明 |
| Q11 | 历史记录删除 | **软删除保留追溯**，不做物理删除 | `history_record.deleted_at`（1.4、3.9） |
| Q12 | AI 对话留存/权限 | 会话持久化保存；**用户可查看/删除自己的会话**，权限隔离 | `ai_chat_session.user_id` 归属（3.11、3.12、6.4） |

---

## 8. 与后端/前端衔接建议（【技术设计】）

- SQLAlchemy 模型建议按表名一一映射，字段名与数据库保持一致，减少转换成本。
- 所有列表接口默认过滤 `deleted_at IS NULL` 与 `family_id`。
- 状态枚举建议在后端定义常量，与数据库 `ENUM` 保持一致；如担心枚举变更成本，可将 `ENUM` 改为 `TINYINT` + 字典表（需后续确认）。
- 前端表单字段命名建议直接使用数据库字段名（如 `purchaseAmount` 对应 `purchase_amount` 的驼峰转换），降低联调成本。

### 8.1 与后端方案（04-后端API与AI方案）字段对齐说明（【技术设计】）

| 后端方案中的名称 | 本设计对应 | 说明 |
|---|---|---|
| 业务表 `family_id` | 各业务表 `family_id` | 已统一命名，语义为家庭空间ID（`family_space.id`） |
| `item.purchase_info` | `item.purchase_amount`（DECIMAL，唯一金额来源）+ `item.purchase_info`（文本备注）+ `item.purchase_channel/purchase_date` | 已增加 purchase_info 文本字段，与金额分离 |
| `item.warranty_period / warranty_end_at` | `item.warranty_start_date + warranty_end_date` | 用起止日期表达保修期限 |
| `todo.remind_at` | `reminder`（`business_type='TODO'`） | 提醒统一放 `reminder` 表，待办表不冗余 `remind_at` |
| `reminder` 去重键 `user_id+source_type+source_id+remind_date` | `reminder` 唯一性由 `idx_reminder_business + remind_at` 在应用层控制；本设计以 `family_id` 为隔离主键，`created_by` 记录用户 | 如需强制防重，可加 `uk_reminder_dedup(family_id, business_type, business_id, reminder_type, remind_at)` |
| `reminder.status 未读/已读` | `reminder.status ENUM('PENDING','SENT','DONE','CANCELLED')` + `reminder.level ENUM('UPCOMING','OVERDUE')` | “已读”用 DONE 表达；level 对应后端 upcoming/overdue |
| `reminder_config(lead_days/enabled)` | `reminder_config` 表（新增） | 已按后端需求补充 |
| `draft 表` | `ai_capture_draft` | `intent`→`target_type+form_type`，`payload_json`→`suggested_json`，其余字段齐备 |
| `ai_conversation` | `ai_chat_session` | 同义；字段齐备 |
| `ai_message(trace_id/sources_json/prompt_version/token)` | `ai_chat_message`（已补 `trace_id/prompt_version`，`reference_json`=sources_json，`token_count`=token 用量） | 已对齐 |
| `history(type/amount/happened_at)` | `history_record(record_type/amount/occurred_at)` | 同义，字段名以本设计为准 |
| `notice` | `announcement` | 同义 |
| `backup_task` | `backup_record`（含 `scope`、`owner_user_id`、`family_id`、`status`、`progress`） | 任务进行态用 status='RUNNING'+progress 表达，本阶段不单独拆表；管理员全库恢复写入 operation_log |
| `audit_log` | `operation_log` | 同义 |

### 8.2 与产品需求（01-产品需求与页面清单）对齐说明（【技术设计】）

1. 物品字段并集（名称、分类、位置、数量、购买日期/信息、购买支出、保质期、保修期限）均已覆盖：见 `item` 表对应字段。
2. 待办字段并集（标题、分类、优先级、截止时间、完成状态）已覆盖：见 `todo` 表。
3. 历史记录区分购买/维修/更换/待办完成：`history_record.record_type` 四值枚举已覆盖。
4. 提醒四类：`reminder.reminder_type` + `reminder_config` 已覆盖。
5. 分类字典由管理员端统一维护（用户端只读）：`item_category.family_id` 支持 `NULL`（全局预设分类）；**家庭自定义分类仅为预留扩展位（family_id 可非空），当前版本无用户端维护入口、暂不启用**；删除分类时 `item.category_id` 置 `NULL`（未分类），与产品/后端结论一致。
6. Q1 已确认单人模式：每用户注册时自动创建一个 `family_space`，用户与空间 1:1，天然隔离；已删除 `family_member`，不做成员邀请/共享/空间内权限管理。

---

**文档结束。**
