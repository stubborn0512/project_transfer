# source/frontend · uni-app 前端工程

## 用途

家庭生活助手用户端与管理员端的 uni-app 工程，一套代码编译到 H5 / Android / 微信小程序。

## 技术栈（固定，不得变更）

- uni-app + Vue 3 + JavaScript（**非 TypeScript**）
- 状态管理：Pinia
- 构建：Vite（H5 快速调试）+ HBuilderX / 微信开发者工具打包
- 图表：uCharts
- 组件：自研轻量组件（贴合低饱和绿 + 米白设计系统）

## 目录规划（S3 后建立）

```
frontend/
├── pages/             主包页面（TabBar 页必须在主包）
│   ├── index/         首页
│   ├── item/          物品列表（含分类筛选）
│   ├── todo/          待办列表
│   ├── ai/            AI 助手（问答 + 辅助录入）
│   └── mine/          我的
├── pages-sub/         分包页面（提醒中心、统计、备份恢复等）
├── components/        公共组件（AiAssistForm、单图上传等）
├── api/               接口封装
├── store/             Pinia
├── utils/             工具
├── static/            静态资源
└── styles/            设计令牌与全局样式
```

## 状态

**已实现**：uni-app + Vue 3 工程位于 `app/`，`app/src/pages/` 含用户端 15 条与管理员端 6 条共 21 条路由（`admin/` 下 6 页），公共组件在 `app/src/components/`，插画与图标在 `app/src/static/`。目录以工程实际结构为准，根目录 `README.md` 第四节有完整说明。各页面验收状态见 `PROJECT_STATUS.md` 与 `ui-upgrade/第二次效果图逐页核验-2026-12-21.md`。

## 命名规则

- 页面/组件文件：小写短横线，如 `item-detail.vue`
- 变量与函数：小驼峰
- 设计令牌：`--brand-500`、`--bg-base` 等 CSS 变量

## 更新要求

- 每次提交前确认无 `.env` 泄露、无 `node_modules/` 被纳入。
- 页面新增须同步 `01_需求与系统设计/02_设计分册/03-前端架构设计.md` 的路由表。

## 对应论文用途

第 6 章前端实现小节；代码结构图；界面截图来源。
