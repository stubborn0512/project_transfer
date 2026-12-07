# API 接口清单（自动提取自 Flask 路由表，与代码一致）

> 生成方式：`app.url_map.iter_rules()` 遍历，共 63 条路由。
> 统一响应信封：`{code, message, data, trace_id, timestamp}`；`code=0` 成功。
> 认证：`Authorization: Bearer <access_token>`（JWT 双令牌：access 2h / refresh 7d）。

## 角色权限

- `user_required`：仅 USER —— 家庭业务接口（物品/待办/提醒/AI/统计/历史/备份/分类/上传/空间）
- `admin_required`：仅 ADMIN —— `/admin/**` 系统管理接口
- `login_required`：登录即可 —— 登录/刷新/登出/me/公告
- ADMIN 的 `space=null`、`g.family_id=None`；USER 注册时创建唯一家庭空间

## 接口列表

| 方法 | 路径 |
|---|---|
| `POST` | `/api/v1/admin/backup/cleanup` |
| `GET` | `/api/v1/admin/backup/download/<token>` |
| `POST` | `/api/v1/admin/backup/full` |
| `GET` | `/api/v1/admin/categories` |
| `POST` | `/api/v1/admin/categories` |
| `PATCH` | `/api/v1/admin/categories/<int:cat_id>` |
| `DELETE` | `/api/v1/admin/categories/<int:cat_id>` |
| `GET` | `/api/v1/admin/logs` |
| `GET` | `/api/v1/admin/notices` |
| `POST` | `/api/v1/admin/notices` |
| `PATCH` | `/api/v1/admin/notices/<int:notice_id>` |
| `DELETE` | `/api/v1/admin/notices/<int:notice_id>` |
| `GET` | `/api/v1/admin/overview` |
| `GET` | `/api/v1/admin/users` |
| `POST` | `/api/v1/admin/users/<int:user_id>/reset-password` |
| `PATCH` | `/api/v1/admin/users/<int:user_id>/status` |
| `POST` | `/api/v1/ai/chat` |
| `GET` | `/api/v1/ai/conversations` |
| `DELETE` | `/api/v1/ai/conversations/<int:session_id>` |
| `GET` | `/api/v1/ai/conversations/<int:session_id>/messages` |
| `POST` | `/api/v1/ai/entry/confirm` |
| `POST` | `/api/v1/ai/parse` |
| `POST` | `/api/v1/auth/login` |
| `POST` | `/api/v1/auth/logout` |
| `GET` | `/api/v1/auth/me` |
| `PATCH` | `/api/v1/auth/password` |
| `POST` | `/api/v1/auth/refresh` |
| `POST` | `/api/v1/auth/register` |
| `GET` | `/api/v1/backup/download/<token>` |
| `POST` | `/api/v1/backup/export` |
| `POST` | `/api/v1/backup/import/apply` |
| `POST` | `/api/v1/backup/import/preview` |
| `GET` | `/api/v1/categories` |
| `GET` | `/api/v1/health` |
| `GET` | `/api/v1/history` |
| `GET` | `/api/v1/history/<int:history_id>` |
| `GET` | `/api/v1/items` |
| `POST` | `/api/v1/items` |
| `GET` | `/api/v1/items/<int:item_id>` |
| `PATCH` | `/api/v1/items/<int:item_id>` |
| `DELETE` | `/api/v1/items/<int:item_id>` |
| `POST` | `/api/v1/items/<int:item_id>/events` |
| `POST` | `/api/v1/items/<int:item_id>/restore` |
| `GET` | `/api/v1/notices` |
| `GET` | `/api/v1/notices/<int:notice_id>` |
| `GET` | `/api/v1/reminders` |
| `PATCH` | `/api/v1/reminders/<int:reminder_id>/read` |
| `GET` | `/api/v1/reminders/config` |
| `PATCH` | `/api/v1/reminders/config` |
| `GET` | `/api/v1/reminders/unread-count` |
| `GET` | `/api/v1/stats/items-count` |
| `GET` | `/api/v1/stats/overview` |
| `GET` | `/api/v1/stats/purchase-expense` |
| `GET` | `/api/v1/stats/todo-completion` |
| `GET` | `/api/v1/todos` |
| `POST` | `/api/v1/todos` |
| `GET` | `/api/v1/todos/<int:todo_id>` |
| `PATCH` | `/api/v1/todos/<int:todo_id>` |
| `DELETE` | `/api/v1/todos/<int:todo_id>` |
| `PATCH` | `/api/v1/todos/<int:todo_id>/complete` |
| `GET` | `/api/v1/todos/categories` |
| `PATCH` | `/api/v1/users/me` |
| `GET` | `/api/v1/users/me/space` |
| `PATCH` | `/api/v1/users/me/space` |

## 错误码（节选）

| code | HTTP | 含义 |
|---|---|---|
| 0 | 200 | 成功 |
| 1002 | 422 | 参数校验失败 |
| 2001/2002 | 401 | 未登录/令牌过期 |
| 2003 | 403 | 没有操作权限（含 ADMIN 访问家庭业务） |
| 2004 | 401 | 用户名或密码错误 |
| 2005 | 403 | 账号被禁用 |
| 3001 | 404 | 资源不存在（含跨家庭访问） |
| 3002 | 409 | 资源重复（重名/重复条码） |
| 4001-4004 | 503/422/403/429 | AI 服务异常族 |
| 5002 | 400 | 备份文件校验失败 |
| 5003 | 409 | 导入冲突未确认覆盖 |
