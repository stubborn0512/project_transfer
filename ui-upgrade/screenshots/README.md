# 全站 UI/UX 视觉升级 · 视觉验收截图

> 截图环境：Chrome headless 430×900（H5），真实登录态，后端真实数据。
> 截图时间：2026-12-07

## 目录说明

- `before/` — 改造前基线（7 个关键页面）
- `after/` — 改造后全站截图（20 个页面 + 1 个错误态）
- `compare/` — 前后对比拼图（7 组，答辩展示用）

## 改造后页面索引（after/）

| 文件 | 页面 |
|---|---|
| 01-home.png | 首页（欢迎区/公告/统计/待办概览/快捷入口） |
| 02-items.png | 物品列表（搜索/分类筛选/卡片/FAB） |
| 03-todos.png | 待办列表（状态筛选/空态） |
| 04-ai.png | AI 助手（星火 logo/建议 chips/输入栏） |
| 05-profile.png | 个人中心（用户卡/图标入口/退出） |
| 06-stats.png | 数据统计（横条图/柱状图/完成率） |
| 07-admin-dashboard.png | 管理控制台（数据网格/功能导航） |
| 08-item-detail.png | 物品详情 |
| 09-item-form.png | 物品新增/编辑（AI 一句话录入） |
| 10-todo-form.png | 待办新增/编辑 |
| 11-reminders.png | 提醒中心 |
| 12-history.png | 历史记录（时间轴） |
| 13-backup.png | 数据备份恢复 |
| 15-admin-users.png | 管理端·用户管理 |
| 16-admin-categories.png | 管理端·分类管理 |
| 17-admin-system.png | 管理端·系统数据管理 |
| 18-admin-notices.png | 管理端·公告维护 |
| 19-login.png | 用户登录页 |
| 20-register.png | 注册页 |
| 21-admin-login.png | 管理员登录页 |
| 22-item-detail-missing.png | 物品详情错误态（id 不存在时的兜底界面） |

## 设计规范要点

- 主色 `#5E8068` 低饱和绿，暖米白背景 `#F7F5F1`，纯白卡片 + 28rpx 圆角 + 柔和阴影
- 统一 Lucide 风格线性图标（scripts/gen_icons.py 生成，38 图标 × 6 色，TabBar 10 张）
- 底部导航：uni-app 原生 tabBar + iconPath/selectedIconPath（首页/物品/待办/AI助手/我的）
- 公共组件：app-icon（跨端 image 渲染）、empty-state（统一空态）
- 构建：`npm run build:h5` 通过；浏览器逐页截图回归通过
