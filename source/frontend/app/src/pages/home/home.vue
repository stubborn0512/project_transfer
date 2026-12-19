<template>
  <view class="page home">
    <!-- 欢迎行 -->
    <view class="welcome">
      <view class="welcome-left">
        <view class="hello">家庭生活助手</view>
        <view class="space">
          <app-icon name="map-pin" :size="26" color="grey" />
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

    <!-- 今日待办（标题在卡内，对齐预览图） -->
    <view class="card todo-card" v-if="errors.todos">
      <view class="card-title">今日待办</view>
      <view class="inline-error" @click="loadTodos">待办加载失败，点击重试（{{ errorText(errors.todos) }}）</view>
    </view>
    <view class="card todo-card" v-else-if="loading.todos">
      <view class="card-title">今日待办</view>
      <view class="empty-inline">待办加载中…</view>
    </view>
    <view class="card todo-card" v-else-if="todayTodos.length">
      <view class="card-title" @click="goTodos">今日待办</view>
      <view class="todo-row" v-for="t in todayTodos" :key="t.id">
        <view class="todo-check" :class="{ done: t.status === 'COMPLETED' }" @click="toggleTodo(t)">
          <app-icon v-if="t.status === 'COMPLETED'" name="check" :size="24" color="white" />
        </view>
        <view class="todo-main" @click="goTodos">
          <view class="todo-title" :class="{ done: t.status === 'COMPLETED' }">{{ t.title }}</view>
        </view>
        <text class="todo-time" v-if="t.due_at">{{ shortTime(t.due_at) }}</text>
      </view>
    </view>
    <view class="card todo-card" v-else>
      <view class="card-title">今日待办</view>
      <empty-state image="/static/illustrations/home-empty-todo.png" icon="list-check" title="今天没有待办" desc="安排点什么事吧" action-text="新建待办" @action="goTodoForm" />
    </view>

    <!-- 临期预警（物品胶囊：最紧急的实心红，其余白底） -->
    <view class="section-head">临期预警</view>
    <view class="expiry-row">
      <view v-if="errors.expiring" class="inline-error" @click="loadExpiring">临期加载失败，点击重试</view>
      <template v-else>
        <view
          class="expiry-pill"
          :class="i === 0 ? 'danger' : 'plain'"
          v-for="(it, i) in expiringItems"
          :key="it.id"
          @click="goReminders"
        >
          <app-icon name="clock" :size="26" :color="i === 0 ? 'white' : 'primary'" />
          <text>{{ it.name }}（{{ expiryText(it) }}）</text>
        </view>
        <view v-if="!expiringItems.length" class="expiry-pill plain" @click="goReminders">
          <app-icon name="clock" :size="26" color="primary" />
          <text>临期物品 {{ overview.expiring_soon || 0 }} 件</text>
        </view>
        <view v-if="expiringItems.length < 2" class="expiry-pill plain" @click="goTodos">
          <app-icon name="clock" :size="26" color="primary" />
          <text>待办 {{ overview.todo_pending || 0 }} 项</text>
        </view>
      </template>
    </view>

    <!-- AI 生活助手（深绿胶囊按钮） -->
    <view class="ai-banner" @click="goAI">
      <view class="ai-left">
        <view class="ai-title">AI 生活助手</view>
        <view class="ai-cta">
          <app-icon name="sparkles" :size="26" color="white" />
          <text class="ai-cta-text">问问AI：备用电池放在哪里了？</text>
        </view>
      </view>
      <image class="ai-bubble" src="/static/illustrations/ai-helper-bubble.png" mode="aspectFit" />
    </view>

    <!-- 全局公告（保留） -->
    <view v-if="topNotice" class="notice-bar" @click="showNoticeDetail">
      <app-icon name="megaphone" :size="30" :color="topNotice.level === 'IMPORTANT' ? 'danger' : 'primary'" />
      <text class="notice-title">{{ topNotice.title }}</text>
      <app-icon name="chevron-right" :size="26" color="grey" />
    </view>

    <custom-tabbar :tab-index="0" />
  </view>
</template>

<script>
import {
  apiStatsOverview, apiUnreadCount, apiNotices, apiTodos, apiItems, apiCompleteTodo,
} from "../../api";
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
      expiringItems: [],
      loading: { stats: true, unread: true, notice: true, todos: true, expiring: true },
      errors: { stats: null, unread: null, notice: null, todos: null, expiring: null },
      // 6 宫格立体分类图标（2026-12-18 生成的风格C 静物图标）
      categories: [
        { key: "kitchen",   label: "厨房用品", kw: "厨房", icon: "/static/illustrations/cat-kitchen.png" },
        { key: "clothing",  label: "衣服服饰", kw: "服饰", icon: "/static/illustrations/cat-clothing.png" },
        { key: "medicine",  label: "医药急救", kw: "医药", icon: "/static/illustrations/cat-medicine.png" },
        { key: "tools",     label: "五金工具", kw: "五金", icon: "/static/illustrations/cat-tools.png" },
        { key: "docs",      label: "证件档案", kw: "证件", icon: "/static/illustrations/cat-documents.png" },
        { key: "food",      label: "食品干货", kw: "食品", icon: "/static/illustrations/cat-food.png" },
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
    // 通知自定义 TabBar：本页显示，重放滑动胶囊/图标动效（参数为本 tab 序号）
    uni.$emit("tabbar-show", 0);
    this.refresh();
  },
  methods: {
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
    /** 临期物品（7 天内到期）：给"临期预警"药丸标签显示真实物品名与剩余天数 */
    loadExpiring() {
      return this.loadModule("expiring", async () => {
        const data = await apiItems({ expiry_soon_days: 7, page_size: 5 });
        const today = new Date();
        today.setHours(0, 0, 0, 0);
        const list = (data.list || []).map((it) => {
          let daysLeft = 0;
          if (it.expiry_date) {
            const parts = String(it.expiry_date).split("-").map(Number);
            const d = new Date(parts[0], (parts[1] || 1) - 1, parts[2] || 1);
            daysLeft = Math.round((d - today) / 86400000);
          }
          return { ...it, daysLeft };
        });
        list.sort((a, b) => a.daysLeft - b.daysLeft);
        this.expiringItems = list.slice(0, 2);
      });
    },
    expiryText(it) {
      const d = it.daysLeft;
      if (d > 0) return `剩 ${d} 天过期`;
      if (d === 0) return "今天到期";
      return `已过期 ${Math.abs(d)} 天`;
    },
    /** 今日待办右侧时间：当天只显示 HH:mm，非当天显示 MM-DD */
    shortTime(iso) {
      if (!iso) return "";
      const d = new Date(iso);
      if (isNaN(d.getTime())) return "";
      const pad = (n) => String(n).padStart(2, "0");
      const now = new Date();
      const sameDay = d.getFullYear() === now.getFullYear()
        && d.getMonth() === now.getMonth()
        && d.getDate() === now.getDate();
      return sameDay
        ? `${pad(d.getHours())}:${pad(d.getMinutes())}`
        : `${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
    },
    async refresh() {
      await Promise.all([
        this.loadStats(), this.loadUnread(), this.loadNotices(),
        this.loadTodos(), this.loadExpiring(),
      ]);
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

.home { padding: calc(var(--status-bar-height, 0px) + 16rpx) 0 160rpx; }

/* 欢迎行 */
.welcome {
  display: flex; justify-content: space-between; align-items: center;
  margin: 0 $pad 16rpx;
}
.hello { font-size: 46rpx; font-weight: 700; line-height: 1.3; color: $color-text; letter-spacing: 1rpx; }
.space {
  margin-top: 10rpx; display: flex; align-items: center; gap: 8rpx;
  .space-text { font-size: $fs-sub; color: $color-text-sub; }
}
.avatar {
  width: 76rpx; height: 76rpx; border-radius: 50%;
  border: 4rpx solid #EFE8DC; box-shadow: $shadow-card; background: $color-primary-bg;
}

/* 大横幅 */
.hero {
  position: relative; overflow: hidden;
  margin: 0 $pad $gap; height: 300rpx;
  border-radius: $radius-lg; box-shadow: $shadow-card;
  background-color: #F7F5F1;
  background-image: url("/static/illustrations/home-banner-scene.png");
  background-size: cover; background-position: center;
  padding: 24rpx 24rpx 20rpx;
  display: flex; flex-direction: column; justify-content: space-between;
  box-sizing: border-box;
}
.hero-title { font-size: 40rpx; font-weight: 700; line-height: 1.32; color: #2F3A33; max-width: 48%; }
.hero-caps { display: flex; flex-direction: row; flex-wrap: nowrap; gap: 10rpx; margin-top: 16rpx; }
.cap {
  font-size: 21rpx; color: $color-text; white-space: nowrap;
  background: rgba(255, 255, 255, 0.86);
  padding: 8rpx 14rpx; border-radius: $radius-full;
  box-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.05);
}

/* 搜索 */
.search-row { display: flex; align-items: center; gap: 16rpx; margin: 0 $pad $gap; }
.search-box {
  flex: 1; display: flex; align-items: center; gap: 14rpx;
  height: 76rpx; padding: 0 24rpx;
  background: #F2EFE8; border-radius: $radius-full;
  box-sizing: border-box;
}
.search-ph { flex: 1; font-size: $fs-sub; color: $color-text-hint; }
.scan-btn {
  position: relative; width: 76rpx; height: 76rpx; flex-shrink: 0;
  background: #F2EFE8; border-radius: 50%;
}
.scan-corner { position: absolute; width: 18rpx; height: 18rpx; border-color: $color-text-sub; border-style: solid; }
.scan-corner.tl { top: 21rpx; left: 21rpx; border-width: 4rpx 0 0 4rpx; border-top-left-radius: 6rpx; }
.scan-corner.tr { top: 21rpx; right: 21rpx; border-width: 4rpx 4rpx 0 0; border-top-right-radius: 6rpx; }
.scan-corner.bl { bottom: 21rpx; left: 21rpx; border-width: 0 0 4rpx 4rpx; border-bottom-left-radius: 6rpx; }
.scan-corner.br { bottom: 21rpx; right: 21rpx; border-width: 0 4rpx 4rpx 0; border-bottom-right-radius: 6rpx; }
.scan-line { position: absolute; top: 37rpx; left: 27rpx; right: 27rpx; height: 3rpx; background: $color-text-sub; }

/* 分类九宫格 */
.cat-grid {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 12rpx;
  padding: 0 $pad $gap;
}
.cat-item {
  background: $color-card; border-radius: $radius; box-shadow: $shadow-card;
  padding: 14rpx 8rpx 10rpx; display: flex; flex-direction: column; align-items: center; gap: 8rpx;
  box-sizing: border-box;
}
.cat-img-wrap {
  width: 96rpx; height: 96rpx;
  display: flex; align-items: center; justify-content: center;
}
.cat-img { width: 96rpx; height: 96rpx; }
.cat-label { font-size: $fs-sub; color: $color-text; font-weight: 600; }

/* 区块标题 */
.section-head { margin: 2rpx $pad 10rpx; font-size: $fs-title; font-weight: 700; color: $color-text; }

/* 卡片通用 */
.card {
  margin: 0 $pad $gap; padding: 22rpx; background: $color-card;
  border-radius: $radius-lg; box-shadow: $shadow-card; box-sizing: border-box;
}
.card-title { font-size: $fs-title; font-weight: 700; color: $color-text; margin-bottom: 6rpx; }
.todo-row {
  display: flex; align-items: center; gap: 16rpx; padding: 10rpx 0;
  & + .todo-row { border-top: 1rpx solid $color-line; }
}
.todo-check {
  width: 40rpx; height: 40rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  border: 2rpx solid $color-primary-light; border-radius: 10rpx;
  &.done { background: $color-primary; border-color: $color-primary; }
}
.todo-main { flex: 1; min-width: 0; }
.todo-title { font-size: $fs-body; font-weight: 500;
  overflow: hidden; white-space: nowrap; text-overflow: ellipsis;
  &.done { color: $color-text-hint; text-decoration: line-through; } }
.todo-time { font-size: $fs-sub; color: $color-text-sub; flex-shrink: 0; }
.empty-inline { color: $color-text-sub; font-size: $fs-sub; padding: 12rpx 0; }
.inline-error { font-size: $fs-caption; color: $color-danger; }

/* 临期预警 */
.expiry-row {
  display: flex; flex-wrap: wrap; align-items: center; gap: 12rpx;
  padding: 0 $pad $gap;
}
.expiry-pill {
  display: inline-flex; align-items: center; gap: 10rpx;
  font-size: $fs-sub; padding: 12rpx 20rpx; border-radius: $radius-full; font-weight: 500;
  &.danger { color: #fff; background: $color-danger; box-shadow: 0 4rpx 12rpx rgba(197, 101, 90, 0.28); }
  &.plain { color: $color-text; background: $color-card; box-shadow: $shadow-card; }
}

/* AI 横幅 */
.ai-banner {
  margin: 0 $pad 18rpx; padding: 20rpx 24rpx;
  display: flex; align-items: center; justify-content: space-between; gap: 16rpx;
  background: linear-gradient(135deg, #E9F1E8 0%, #DDE9DC 100%);
  border-radius: $radius-lg; box-shadow: $shadow-card-pale; box-sizing: border-box;
}
.ai-left { flex: 1; min-width: 0; }
.ai-title { font-size: $fs-title; font-weight: 700; color: $color-primary-dark; }
.ai-cta {
  margin-top: 10rpx; display: inline-flex; align-items: center; gap: 8rpx;
  max-width: 100%; padding: 8rpx 18rpx; border-radius: $radius-full;
  background: #4E7A62;
}
.ai-cta-text {
  font-size: 23rpx; color: #fff; font-weight: 500;
  overflow: hidden; white-space: nowrap; text-overflow: ellipsis;
}
.ai-bubble {
  width: 92rpx; height: 92rpx; flex-shrink: 0;
}

/* 公告栏 */
.notice-bar {
  display: flex; align-items: center; gap: 12rpx;
  margin: 0 $pad 12rpx; padding: 16rpx 22rpx;
  background: $color-card; border-radius: $radius;
  box-shadow: $shadow-card; box-sizing: border-box;
}
.notice-title {
  flex: 1; font-size: $fs-sub; color: $color-text;
  overflow: hidden; white-space: nowrap; text-overflow: ellipsis;
}
</style>
