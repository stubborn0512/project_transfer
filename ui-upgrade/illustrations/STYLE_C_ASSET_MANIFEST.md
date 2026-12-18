> 风格 C 视觉资源包交付说明（来源：family-life-assistant-style-c-v1.zip，2026-12-18）
> 前端已按此接入，静态资源位于 source/frontend/app/src/static/。

# 家庭生活助手 · 风格 C（低饱和磨砂轻立体静物风）完整交付包

本压缩包已整合 **25 项风格 C 视觉静态资源**（24 张 AI 生成定稿 + 1 张程序化匹配的 `ai-assistant-avatar.png`）、**多端 App 图标切图包（iOS / Android / Web）**、**1024×1024 原始母图备份**，以及**已完成接入的完整 `uni-app` 前端源码（`frontend/app/`）**。

> 所有资源均严格遵循统一配色令牌：`#5E8068`（鼠尾草绿）、`#486653`（深绿）、`#7FA088`（浅绿）、`#EEF2EC`（浅绿底）、`#F7F5F1`（暖米白）、`#C99A5B`（暖金黄）。

---

## 一、目录结构说明

```text
family-life-assistant-style-c-v1/
├── README.md                              # 本说明文档（页面与资源一一对应表）
├── preview/
│   ├── style_c_contact_sheet.png          # 25 张资源总览预览图（Contact Sheet）
│   └── assets_manifest.json               # 资源尺寸、格式、体积与用途元数据清单
├── assets/
│   ├── 01_raw_originals/                  # 24 张 1024×1024 / 1344×756 原始未抠图母图备份
│   ├── 02_solid_bg_variants/
│   │   ├── white/                         # 纯白底 #FFFFFF 备用版本
│   │   └── warm_F7F5F1/                   # 暖米白底 #F7F5F1 备用版本
│   └── 03_app_icons_multiplatform/
│       ├── ios/                           # iOS 1024/180/167/152/120/87/80/76/60/58/40（无透明白底）
│       ├── android/                       # Android 512/192/144/96/72/48（透明圆角方标）
│       └── web/                           # favicon.ico / 16 / 32 / 48 / 180 / 192 / 512
└── frontend/
    └── app/                               # 可直接覆盖运行的全套 uni-app 前端源码
        ├── index.html                     # 已切换为 /static/favicon-32x32.png
        └── src/
            ├── styles/theme.scss          # 风格 C 设计系统 v3（兼容原有全部变量与类名）
            ├── components/empty-state/    # 已升级支持 image 属性展示软陶插画
            ├── static/
            │   ├── logo.png               # 512×512 透明圆角方标（已替换旧 72×72 占位图）
            │   ├── favicon-32x32.png      # 浏览器标签页图标
            │   ├── icons/                 # 保留 gen_icons.py 参数化线性图标（38×6=228张）
            │   ├── tabbar/                # 保留 TabBar 线性图标（5×2=10张，小尺寸最清晰）
            │   └── illustrations/         # 24 张风格 C 业务插画 / 头图 / 默认封面 / 头像
            └── pages/                     # 全部 21 个页面（已完成静态资源路径接入）
```

---

## 二、页面 ↔ 静态资源一一对应总表

| 所属页面文件（相对 `frontend/app/src/`） | 使用的资源文件 | 尺寸 / 格式 | 触发位置与作用 |
| :--- | :--- | :--- | :--- |
| 全局 / `index.html` / 打包配置 | `static/logo.png`、`static/favicon-32x32.png` | 512×512 RGBA / 32×32 RGBA | App 桌面图标、浏览器 Favicon、品牌标识 |
| `pages/login/login.vue` | `static/illustrations/login-hero.png` | 512×512 RGBA（透明抠图） | 登录页顶部拱窗家居主视觉 |
| `pages/register/register.vue` | `static/illustrations/register-hero.png` | 512×512 RGBA（透明抠图） | 注册页顶部小屋钥匙主视觉 |
| `pages/home/home.vue` | `static/illustrations/home-hero-bg.png` | 960×540 RGB（`#F7F5F1` 调和背景） | 首页欢迎区顶部背景图（左 55% 留白放文字） |
| `pages/home/home.vue` | `static/illustrations/home-empty-todo.png` | 512×512 RGBA（透明抠图） | 首页「今天没有待办」空状态 |
| `pages/items/items.vue` | `static/illustrations/default-item-cover.png` | 512×512 RGB（`#EEF2EC` 实底） | 物品卡片未上传照片时的默认封面 |
| `pages/items/items.vue` | `static/illustrations/items-empty.png` | 512×512 RGBA（透明抠图） | 正常物品列表「还没有物品」空状态 |
| `pages/items/items.vue` | `static/illustrations/items-trash-empty.png` | 512×512 RGBA（透明抠图） | 回收站列表「回收站是空的」空状态 |
| `pages/item-detail/item-detail.vue` | `static/illustrations/default-item-cover.png` | 512×512 RGB（`#EEF2EC` 实底） | 物品详情顶部大图无图占位 |
| `pages/item-detail/item-detail.vue` | `static/illustrations/history-empty.png` | 512×512 RGBA（透明抠图） | 详情页「暂无变动记录」空状态 |
| `pages/item-detail/item-detail.vue` | `static/illustrations/item-detail-missing.png` | 512×512 RGBA（透明抠图） | 「物品不存在或已删除」兜底缺省页 |
| `pages/todos/todos.vue` | `static/illustrations/todos-empty.png` | 512×512 RGBA（透明抠图） | 待办列表「暂无待办」空状态（竖版便签） |
| `pages/reminders/reminders.vue` | `static/illustrations/reminders-empty.png` | 512×512 RGBA（透明抠图） | 提醒中心「暂无提醒」空状态 |
| `pages/history/history.vue` | `static/illustrations/history-empty.png` | 512×512 RGBA（透明抠图） | 历史记录「暂无记录」空状态 |
| `pages/stats/stats.vue` | `static/illustrations/stats-empty.png` | 512×512 RGBA（透明抠图） | 「物品分类占比」无数据空状态 |
| `pages/stats/stats.vue` | `static/illustrations/stats-expense-empty.png` | 512×512 RGBA（透明抠图） | 「购买支出」无数据空状态 |
| `pages/backup/backup.vue` | `static/illustrations/backup-hero.png` | 960×540 RGB（`#F7F5F1` 调和背景） | 数据备份恢复页顶部横幅 |
| `pages/space/space.vue` | `static/illustrations/space-hero.png` | 960×540 RGB（`#F7F5F1` 调和背景） | 我的家庭空间概览卡片背景 |
| `pages/ai/ai.vue` | `static/illustrations/ai-empty-chat.png` | 512×512 RGBA（透明抠图） | AI 问答新对话初始空状态 |
| `pages/ai/ai.vue` | `static/illustrations/ai-assistant-avatar.png` | 256×256 RGB（`#5E8068` 实底） | AI 消息气泡左侧头像（含思考中状态） |
| `pages/ai/ai.vue` | `static/illustrations/ai-history-empty.png` | 512×512 RGBA（透明抠图） | 历史会话弹层「暂无历史会话」空状态 |
| `pages/profile/profile.vue` | `static/illustrations/default-avatar.png` | 256×256 RGB（`#EEF2EC` 实底） | 个人中心用户默认头像 |
| `pages/admin/login.vue` | `static/illustrations/admin-shield-logo.png` | 512×512 RGBA（透明圆角方标） | 管理控制台登录页顶部盾牌标识 |
| `pages/admin/users.vue` | `static/illustrations/default-avatar.png` | 256×256 RGB（`#EEF2EC` 实底） | 管理端用户列表默认头像 |
| `pages/admin/users.vue` | `static/illustrations/admin-users-empty.png` | 512×512 RGBA（透明抠图） | 管理端「没有找到用户」空状态 |
| `pages/admin/categories.vue` | `static/illustrations/admin-categories-empty.png` | 512×512 RGBA（透明抠图） | 管理端「暂无分类」空状态 |
| `pages/admin/notices.vue` | `static/illustrations/admin-notices-empty.png` | 512×512 RGBA（透明抠图） | 管理端「暂无公告」空状态 |
| `pages/admin/system.vue` | `static/illustrations/admin-system-logs-empty.png` | 512×512 RGBA（透明抠图） | 管理端审计日志「暂无日志」空状态 |
| `pages/item-form/item-form.vue`、`pages/todo-form/todo-form.vue` | （遵循 `02-UI设计系统.md` §5.11，保留简洁虚线框与线性图标） | — | 表单与上传区保持克制 |

---

## 三、快速接入与运行步骤

1. **直接覆盖前端工程**：将 `frontend/app/` 下的文件合并覆盖到你仓库的 `source/frontend/app/` 目录中（`theme.scss` 完全保留了原有的色彩变量和公共类名，且保留了 `.input` 禁止 `box-sizing: border-box` 的真机聚焦保护）。
2. **关于 `ai-assistant-avatar.png`**：本包内置的是与风格 C 配色光影匹配的 `256×256` 程序化软陶星芒头像，可直接运行；你也可以将本轮对话中单独展示的 AI 生成版软陶星芒头像保存并覆盖 `frontend/app/src/static/illustrations/ai-assistant-avatar.png`。
3. **打包 App 图标**：使用 HBuilderX 打包 Android / iOS 时，直接从 `assets/03_app_icons_multiplatform/` 对应目录选取尺寸上传即可。
4. **本地启动验证**：
   ```bash
   cd source/frontend/app
   # 若尚未配置环境变量，先复制 .env.example 为 .env 并填写 VITE_LAN_HOST / VITE_DEFAULT_MODE
   npm install
   npm run dev:h5
   ```
