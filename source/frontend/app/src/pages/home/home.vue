<template>
  <view class="page home">
    <!-- 欢迎行 -->
    <view class="welcome">
      <view class="welcome-left">
        <view class="hello">家庭生活助手</view>
        <view class="space">
          <app-icon name="home" :size="24" color="grey" />
          <text class="space-text">{{ spaceName }}</text>
        </view>
      </view>
      <image class="avatar" src="/static/illustrations/default-avatar.png" mode="aspectFill" @click="goProfile" />
    </view>

    <!-- 大横幅 -->
    <view class="hero" @click="goItems">
      <view class="hero-title">让家庭生活<br />更有秩序</view>
      <view class="hero-caps">
        <text class="cap">已登记 {{ overview.item_total || 0 }} 件物品</text>
        <text class="cap">今日待办 {{ overview.todo_pending || 0 }} 项</text>
        <text class="cap">临期提醒 {{ overview.expiring_soon || 0 }} 件</text>
      </view>
    </view>

    <!-- 搜索 -->
    <view class="search-row">
      <view class="search-box" @click="goItemsSearch">
        <app-icon name="search" :size="32" color="grey" />
        <text class="search-ph">搜索物品、待办或收纳位置...</text>
      </view>
      <view class="scan-btn" @click="onScan" aria-label="扫码">
        <view class="scan-corner tl" />
        <view class="scan-corner tr" />
        <view class="scan-corner bl" />
        <view class="scan-corner br" />
        <view class="scan-line" />
      </view>
    </view>

    <!-- 分类九宫格 -->
    <view class="cat-grid">
      <view class="cat-item" v-for="c in categories" :key="c.key" @click="goCategory(c)">
        <view class="cat-img-wrap"><image class="cat-img" :src="c.icon" mode="aspectFit" /></view>
        <text class="cat-label">{{ c.label }}</text>
      </view>
    </view>

    <!-- 今日待办 -->
    <view class="section-head">今日待办</view>
    <view class="module-error" v-if="errors.todos" @click="loadTodos">
      待办加载失败，点击重试（{{ errorText(errors.todos) }}）
    </view>
    <view class="card" v-else-if="loading.todos">
      <view class="empty-inline">待办加载中…</view>
    </view>
    <view class="card" v-else-if="todayTodos.length">
      <view class="todo-row" v-for="t in todayTodos" :key="t.id">
        <view class="todo-check" :class="{ done: t.status === 'COMPLETED' }" @click="toggleTodo(t)">
          <app-icon v-if="t.status === 'COMPLETED'" name="check" :size="24" color="white" />
        </view>
        <view class="todo-main" @click="goTodos">
          <view class="todo-title" :class="{ done: t.status === 'COMPLETED' }">{{ t.title }}</view>
          <view class="todo-due">{{ t.due_at ? formatDate(t.due_at, true) : '无截止时间' }}</view>
        </view>
        <text class="tag" :class="priorityClass(t.priority)">{{ priorityText[t.priority] }}</text>
      </view>
      <view class="more-link" @click="goTodos">
        <text>查看全部待办</text>
        <app-icon name="chevron-right" :size="26" color="primary" />
      </view>
    </view>
    <view class="card" v-else>
      <empty-state image="/static/illustrations/home-empty-todo.png" icon="list-check" title="今天没有待办" desc="安排点什么事吧" action-text="新建待办" @action="goTodoForm" />
    </view>

    <!-- 临期预警 -->
    <view class="section-head">临期预警</view>
    <view class="card expiry-card">
      <view v-if="errors.stats" class="inline-error" @click="loadStats">统计加载失败，点击重试</view>
      <view v-else class="expiry-row">
        <text class="expiry-pill danger" @click="goReminders">临期物品 {{ overview.expiring_soon || 0 }} 件 · 查看</text>
        <text class="expiry-pill warn" @click="goTodos">待办 {{ overview.todo_pending || 0 }} 项 · 查看</text>
      </view>
    </view>

    <!-- AI 生活助手 -->
    <view class="ai-banner" @click="goAI">
      <view class="ai-left">
        <view class="ai-title">AI 生活助手</view>
        <view class="ai-sub">问问AI：备用电池放在哪里了？</view>
      </view>
      <view class="ai-bubble"><app-icon name="sparkles" :size="44" color="primary" /></view>
    </view>

    <!-- 全局公告（保留） -->
    <view v-if="topNotice" class="notice-bar" @click="showNoticeDetail">
      <app-icon name="megaphone" :size="30" :color="topNotice.level === 'IMPORTANT' ? 'danger' : 'primary'" />
      <text class="notice-title">{{ topNotice.title }}</text>
      <app-icon name="chevron-right" :size="26" color="grey" />
    </view>

    <custom-tabbar />
  </view>
</template>

<script>
import {
  apiStatsOverview, apiUnreadCount, apiNotices, apiTodos, apiCompleteTodo,
} from "../../api";
import { formatDate, PRIORITY_TEXT, PRIORITY_CLASS } from "../../utils/format";
import { getUser } from "../../api/request";
import { ensureUser } from "../../utils/auth";
import AppIcon from "../../components/app-icon/app-icon.vue";
import EmptyState from "../../components/empty-state/empty-state.vue";
import CustomTabbar from "../../components/custom-tabbar/custom-tabbar.vue";

export default {
  components: { AppIcon, EmptyState, CustomTabbar },
  data() {
    return {
      overview: {},
      unread: 0,
      topNotice: null,
      todayTodos: [],
      priorityText: PRIORITY_TEXT,
      loading: { stats: true, unread: true, notice: true, todos: true },
      errors: { stats: null, unread: null, notice: null, todos: null },
      // 图标先指向现有线性图标占位；AI 立体图标生成后把 icon 改为 /static/illustrations/cat-*.png
      categories: [
        { key: "kitchen",   label: "厨房用品", kw: "厨房", icon: "/static/icons/box-primary.png" },
        { key: "clothing",  label: "衣服服饰", kw: "服饰", icon: "/static/icons/tag-primary.png" },
        { key: "medicine",  label: "医药急救", kw: "医药", icon: "/static/icons/shield-primary.png" },
        { key: "tools",     label: "五金工具", kw: "五金", icon: "/static/icons/wrench-primary.png" },
        { key: "docs",      label: "证件档案", kw: "证件", icon: "/static/icons/inbox-primary.png" },
        { key: "food",      label: "食品干货", kw: "食品", icon: "/static/icons/apple-primary.png" },
      ],
    };
  },
  computed: {
    nickname() {
      const u = getUser();
      return (u && (u.nickname || u.username)) || "朋友";
    },
    spaceName() {
      const u = getUser();
      return (u && u.username ? `${u.nickname || u.username}的家` : "") || "我的家庭空间";
    },
  },
  onShow() {
    if (!ensureUser()) return;
    this.refresh();
  },
  methods: {
    formatDate,
    priorityClass: (p) => PRIORITY_CLASS[p],
    errorText(err) {
      if (!err) return "";
      const msg = err.message || "请求失败";
      const code = err.code ? ` ${err.code}` : "";
      const trace = err.trace_id ? ` trace=${String(err.trace_id).slice(0, 8)}` : "";
      return `${msg}${code}${trace}`;
    },
    /** 单模块加载：失败只影响本模块，保留其他模块数据 */
    async loadModule(key, action) {
      this.loading[key] = true;
      this.errors[key] = null;
      try {
        await action();
      } catch (err) {
        this.errors[key] = err;
      } finally {
        this.loading[key] = false;
      }
    },
    loadStats() {
      return this.loadModule("stats", async () => {
        this.overview = await apiStatsOverview();
      });
    },
    loadUnread() {
      return this.loadModule("unread", async () => {
        const data = await apiUnreadCount();
        this.unread = data.unread_count || 0;
      });
    },
    loadNotices() {
      return this.loadModule("notice", async () => {
        const data = await apiNotices({ page_size: 1 });
        this.topNotice = (data.list && data.list[0]) || null;
      });
    },
    loadTodos() {
      return this.loadModule("todos", async () => {
        const data = await apiTodos({ status: "PENDING", page_size: 3 });
        this.todayTodos = data.list || [];
      });
    },
    async refresh() {
      await Promise.all([this.loadStats(), this.loadUnread(), this.loadNotices(), this.loadTodos()]);
    },
    async toggleTodo(t) {
      const next = t.status === "COMPLETED" ? "PENDING" : "COMPLETED";
      try {
        await apiCompleteTodo(t.id, next);
        await this.loadTodos();
        await this.loadStats();
      } catch (err) {
        this.errors.todos = err;
      }
    },
    showNoticeDetail() {
      if (!this.topNotice) return;
      uni.showModal({
        title: this.topNotice.title,
        content: this.topNotice.content,
        showCancel: false,
      });
    },
    goProfile() { uni.switchTab({ url: "/pages/profile/profile" }); },
    goItems() { uni.switchTab({ url: "/pages/items/items" }); },
    goItemsSearch() {
      uni.setStorageSync("homePreFillKeyword", "");
      uni.switchTab({ url: "/pages/items/items" });
    },
    goCategory(c) {
      uni.setStorageSync("homePreFillKeyword", c.kw);
      uni.switchTab({ url: "/pages/items/items" });
    },
    onScan() {
      uni.showToast({ title: "扫一扫功能开发中", icon: "none" });
    },
    goReminders() { uni.navigateTo({ url: "/pages/reminders/reminders" }); },
    goTodos() { uni.switchTab({ url: "/pages/todos/todos" }); },
    goTodoForm() { uni.navigateTo({ url: "/pages/todo-form/todo-form" }); },
    goAI() { uni.switchTab({ url: "/pages/ai/ai" }); },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.home { padding: 24rpx 0 150rpx; }

/* 欢迎行 */
.welcome {
  display: flex; justify-content: space-between; align-items: center;
  margin: 0 $pad 24rpx;
}
.hello { font-size: 42rpx; font-weight: 600; line-height: 1.3; color: $color-text; letter-spacing: 1rpx; }
.space {
  margin-top: 10rpx; display: flex; align-items: center; gap: 8rpx;
  .space-text { font-size: $fs-sub; color: $color-text-sub; }
}
.avatar {
  width: 88rpx; height: 88rpx; border-radius: 50%;
  border: 4rpx solid #fff; box-shadow: $shadow-card; background: $color-primary-bg;
}

/* 大横幅 */
.hero {
  position: relative; overflow: hidden;
  margin: 0 $pad $gap; min-height: 260rpx;
  border-radius: $radius-lg; box-shadow: $shadow-card;
  background-color: #EFE7DA;
  background-image: url("/static/illustrations/home-hero-bg.png");
  background-size: cover; background-position: right center;
  padding: 40rpx 32rpx 28rpx;
  display: flex; flex-direction: column; justify-content: space-between;
  box-sizing: border-box;
}
.hero-title { font-size: 40rpx; font-weight: 600; line-height: 1.35; color: #2F3A33; }
.hero-caps { display: flex; flex-wrap: wrap; gap: 12rpx; margin-top: 28rpx; }
.cap {
  font-size: $fs-caption; color: $color-text;
  background: rgba(255, 255, 255, 0.82);
  padding: 10rpx 18rpx; border-radius: $radius-full;
  box-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.04);
}

/* 搜索 */
.search-row { display: flex; align-items: center; gap: 16rpx; margin: 0 $pad $gap; }
.search-box {
  flex: 1; display: flex; align-items: center; gap: 14rpx;
  height: 84rpx; padding: 0 28rpx;
  background: $color-card; border-radius: $radius-full; box-shadow: $shadow-card;
  box-sizing: border-box;
}
.search-ph { flex: 1; font-size: $fs-sub; color: $color-text-hint; }
.scan-btn {
  position: relative; width: 84rpx; height: 84rpx; flex-shrink: 0;
  background: $color-card; border-radius: 50%; box-shadow: $shadow-card;
}
.scan-corner { position: absolute; width: 20rpx; height: 20rpx; border-color: $color-primary; border-style: solid; }
.scan-corner.tl { top: 24rpx; left: 24rpx; border-width: 4rpx 0 0 4rpx; border-top-left-radius: 6rpx; }
.scan-corner.tr { top: 24rpx; right: 24rpx; border-width: 4rpx 4rpx 0 0; border-top-right-radius: 6rpx; }
.scan-corner.bl { bottom: 24rpx; left: 24rpx; border-width: 0 0 4rpx 4rpx; border-bottom-left-radius: 6rpx; }
.scan-corner.br { bottom: 24rpx; right: 24rpx; border-width: 0 4rpx 4rpx 0; border-bottom-right-radius: 6rpx; }
.scan-line { position: absolute; top: 41rpx; left: 30rpx; right: 30rpx; height: 3rpx; background: $color-primary-light; }

/* 分类九宫格 */
.cat-grid {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 18rpx;
  padding: 0 $pad $gap;
}
.cat-item {
  background: $color-card; border-radius: $radius; box-shadow: $shadow-card;
  padding: 24rpx 8rpx 20rpx; display: flex; flex-direction: column; align-items: center; gap: 14rpx;
  box-sizing: border-box;
}
.cat-img-wrap {
  width: 92rpx; height: 92rpx; border-radius: 24rpx;
  background: $color-primary-bg;
  display: flex; align-items: center; justify-content: center;
}
.cat-img { width: 72rpx; height: 72rpx; }
.cat-label { font-size: $fs-sub; color: $color-text; font-weight: 500; }

/* 区块标题 */
.section-head { margin: 8rpx $pad 16rpx; font-size: $fs-title; font-weight: 600; color: $color-text; }

/* 卡片通用 */
.card {
  margin: 0 $pad $gap; padding: 28rpx; background: $color-card;
  border-radius: $radius-lg; box-shadow: $shadow-card; box-sizing: border-box;
}
.todo-row {
  display: flex; align-items: center; gap: 20rpx; padding: 18rpx 0;
  & + .todo-row { border-top: 1rpx solid $color-line; }
}
.todo-check {
  width: 44rpx; height: 44rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  border: 2rpx solid $color-primary-light; border-radius: 50%;
  &.done { background: $color-primary; border-color: $color-primary; }
}
.todo-main { flex: 1; min-width: 0; }
.todo-title { font-size: $fs-body; font-weight: 500;
  &.done { color: $color-text-hint; text-decoration: line-through; } }
.todo-due { margin-top: 6rpx; font-size: $fs-caption; color: $color-text-sub; }
.tag {
  font-size: $fs-caption; color: $color-primary; background: $color-primary-bg;
  padding: 6rpx 14rpx; border-radius: $radius-full; flex-shrink: 0;
  &.HIGH { color: $color-danger; background: $color-danger-bg; }
  &.MEDIUM { color: $color-warn; background: $color-warn-bg; }
}
.more-link {
  margin-top: 16rpx; padding-top: 20rpx; border-top: 1rpx solid $color-line;
  color: $color-primary; font-size: $fs-sub; font-weight: 500;
  display: flex; align-items: center; justify-content: center; gap: 4rpx;
}
.empty-inline { color: $color-text-sub; font-size: $fs-sub; padding: 12rpx 0; }
.inline-error { font-size: $fs-caption; color: $color-danger; }
.module-error {
  margin: 0 $pad $gap; padding: 28rpx; background: $color-card; border-radius: $radius;
  font-size: $fs-caption; color: $color-danger; box-sizing: border-box;
}

/* 临期预警 */
.expiry-card { padding: 24rpx 28rpx; }
.expiry-row { display: flex; flex-wrap: wrap; gap: 16rpx; }
.expiry-pill {
  font-size: $fs-sub; padding: 14rpx 22rpx; border-radius: $radius-full; font-weight: 500;
  &.danger { color: $color-danger; background: $color-danger-bg; }
  &.warn { color: $color-warn; background: $color-warn-bg; }
}

/* AI 横幅 */
.ai-banner {
  margin: 0 $pad $gap; padding: 30rpx 32rpx;
  display: flex; align-items: center; justify-content: space-between;
  background: linear-gradient(135deg, #EAF0E8 0%, #DCE8DA 100%);
  border-radius: $radius-lg; box-shadow: $shadow-card-pale; box-sizing: border-box;
}
.ai-title { font-size: $fs-title; font-weight: 600; color: $color-primary-dark; }
.ai-sub { margin-top: 8rpx; font-size: $fs-sub; color: $color-text-sub; }
.ai-bubble {
  width: 84rpx; height: 84rpx; flex-shrink: 0; border-radius: 50%;
  background: rgba(255, 255, 255, 0.75);
  display: flex; align-items: center; justify-content: center;
}

/* 公告栏 */
.notice-bar {
  display: flex; align-items: center; gap: 12rpx;
  margin: 0 $pad; padding: 22rpx 26rpx;
  background: $color-card; border-radius: $radius;
  box-shadow: $shadow-card; box-sizing: border-box;
}
.notice-title {
  flex: 1; font-size: $fs-sub; color: $color-text;
  overflow: hidden; white-space: nowrap; text-overflow: ellipsis;
}
</style>
