/** API 层：与《04-后端API与AI方案》接口清单一一对应 */
import { get, post, patch, del, request, uploadFile } from "./request";

// ---------- 认证 F01 ----------
export const apiRegister = (data) => post("/auth/register", data);
export const apiLogin = (data) => post("/auth/login", data);
export const apiLogout = () => post("/auth/logout");
export const apiMe = () => get("/auth/me");
export const apiChangePassword = (data) => patch("/auth/password", data);

// ---------- 用户与空间 ----------
export const apiMySpace = () => get("/users/me/space");
export const apiUpdateSpace = (data) => patch("/users/me/space", data);
export const apiUpdateProfile = (data) => patch("/users/me", data);

// ---------- 物品 F02 ----------
export const apiItems = (params) => get("/items", params);
export const apiItem = (id) => get(`/items/${id}`);
export const apiCreateItem = (data) => post("/items", data);
export const apiUpdateItem = (id, data) => patch(`/items/${id}`, data);
export const apiDeleteItem = (id) => del(`/items/${id}`);
export const apiRestoreItem = (id) => post(`/items/${id}/restore`);
export const apiItemEvent = (id, data) => post(`/items/${id}/events`, data);

// ---------- 分类 F11 ----------
export const apiCategories = () => get("/categories");
export const apiAdminCategories = () => get("/admin/categories");
export const apiAdminCreateCategory = (data) => post("/admin/categories", data);
export const apiAdminUpdateCategory = (id, data) => patch(`/admin/categories/${id}`, data);
export const apiAdminDeleteCategory = (id) => del(`/admin/categories/${id}`);

// ---------- 待办 F03 ----------
export const apiTodos = (params) => get("/todos", params);
export const apiTodo = (id) => get(`/todos/${id}`);
export const apiCreateTodo = (data) => post("/todos", data);
export const apiUpdateTodo = (id, data) => patch(`/todos/${id}`, data);
export const apiDeleteTodo = (id) => del(`/todos/${id}`);
export const apiCompleteTodo = (id, status) => patch(`/todos/${id}/complete`, { status });

// ---------- 待办分类（R3 预置字典，用户端只读） ----------
export const apiTodoCategories = () => get("/todos/categories");

// ---------- 提醒 F04 ----------
export const apiReminders = (params) => get("/reminders", params);
export const apiUnreadCount = () => get("/reminders/unread-count");
export const apiMarkRead = (id, action) => patch(`/reminders/${id}/read`, { action });
export const apiReminderConfig = () => get("/reminders/config");
export const apiUpdateReminderConfig = (items) => patch("/reminders/config", { items });

// ---------- 历史 F05 ----------
export const apiHistory = (params) => get("/history", params);
export const apiHistoryDetail = (id) => get(`/history/${id}`);

// ---------- 统计 F06（P1-1：4条） ----------
export const apiStatsOverview = () => get("/stats/overview");
export const apiStatsItemsCount = (groupBy) => get("/stats/items-count", { group_by: groupBy });
export const apiStatsPurchaseExpense = (months) => get("/stats/purchase-expense", { months });
export const apiStatsTodoCompletion = (days) => get("/stats/todo-completion", { days });

// ---------- AI F07/F08 ----------
export const apiAiChat = (data) => post("/ai/chat", data);
export const apiAiConversations = (params) => get("/ai/conversations", params);
export const apiAiMessages = (sessionId, params) => get(`/ai/conversations/${sessionId}/messages`, params);
export const apiAiDeleteConversation = (id) => del(`/ai/conversations/${id}`);
export const apiAiParse = (data) => post("/ai/parse", data);
export const apiAiConfirm = (data) => post("/ai/entry/confirm", data);

// ---------- 备份 F09 ----------
export const apiBackupExport = (scope) => post("/backup/export", { scope });
export const apiBackupPreview = (filePath) => uploadFile("/backup/import/preview", filePath);
export const apiBackupApply = (data) => post("/backup/import/apply", data);

// ---------- 公告 ----------
export const apiNotices = (params) => get("/notices", params);
export const apiAdminNotices = () => get("/admin/notices");
export const apiAdminCreateNotice = (data) => post("/admin/notices", data);
export const apiAdminUpdateNotice = (id, data) => patch(`/admin/notices/${id}`, data);
export const apiAdminDeleteNotice = (id) => del(`/admin/notices/${id}`);

// ---------- 上传 ----------
export const apiUploadImage = (filePath) => uploadFile("/uploads/image", filePath);

// ---------- 管理员 F10/F12 ----------
export const apiAdminOverview = () => get("/admin/overview");
export const apiAdminUsers = (params) => get("/admin/users", params);
export const apiAdminUserStatus = (id, status, reason) =>
  patch(`/admin/users/${id}/status`, { status, reason });
export const apiAdminResetPassword = (id) => post(`/admin/users/${id}/reset-password`);
export const apiAdminFullBackup = () => post("/admin/backup/full");
export const apiAdminCleanup = (data) => post("/admin/backup/cleanup", data);
export const apiAdminLogs = (params) => get("/admin/logs", params);
