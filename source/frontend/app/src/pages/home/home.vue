<template>
  <view class="page home">
    <!-- 欢迎区 -->
    <view class="welcome">
      <view>
        <view class="hello">{{ greeting }}，{{ nickname }}</view>
        <view class="space">
          <app-icon name="home" :size="26" color="grey" />
          <text class="space-text">{{ spaceName }}</text>
        </view>
      </view>
      <view class="bell" @click="goReminders">
        <app-icon name="bell" :size="44" color="primary" />
        <view v-if="unread > 0" class="badge">{{ unread > 99 ? "99+" : unread }}</view>
      </view>
    </view>
    <view v-if="errors.unread" class="inline-error" @click="loadUnread">
      角标加载失败，点击重试（{{ errorText(errors.unread) }}）
    </view>

    <!-- 全局公告 -->
    <view v-if="topNotice" class="notice-bar" @click="showNoticeDetail">
      <app-icon name="megaphone" :size="32" :color="topNotice.level === 'IMPORTANT' ? 'danger' : 'primary'" />
      <text class="notice-level" :class="{ important: topNotice.level === 'IMPORTANT' }">
        {{ topNotice.level === "IMPORTANT" ? "重要" : "公告" }}
      </text>
      <text class="notice-title">{{ topNotice.title }}</text>
      <app-icon name="chevron-right" :size="28" color="grey" />
    </view>
    <view v-else-if="errors.notice" class="module-error" @click="loadNotices">
      公告加载失败，点击重试（{{ errorText(errors.notice) }}）
    </view>

    <!-- 统计概览 -->
    <view v-if="errors.stats" class="module-error" @click="loadStats">
      统计加载失败，点击重试（{{ errorText(errors.stats) }}）
    </view>
    <view v-else class="card stats-card">
      <view class="stat" @click="goItems">
        <view class="num">{{ loading.stats ? "…" : (overview.item_total || 0) }}</view>
        <view class="label">物品</view>
      </view>
      <view class="stat" @click="goReminders">
        <view class="num warn-num">{{ loading.stats ? "…" : (overview.expiring_soon || 0) }}</view>
        <view class="label">临期</view>
      </view>
      <view class="stat" @click="goStats">
        <view class="num">{{ loading.stats ? "…" : (overview.month_expense || 0) }}</view>
        <view class="label">本月支出(元)</view>
      </view>
      <view class="stat" @click="goTodos">
        <view class="num">{{ loading.stats ? "…" : (overview.todo_pending || 0) }}</view>
        <view class="label">待办</view>
      </view>
    </view>

    <!-- 今日待办 -->
    <view class="section-title">待办概览</view>
    <view class="card module-error" v-if="errors.todos" @click="loadTodos">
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
          <view class="todo-due">{{ t.due_at ? formatDate(t.due_at, true) : "无截止时间" }}</view>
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

    <!-- 快捷入口 -->
    <view class="section-title">快捷入口</view>
    <view class="quick-grid">
      <view class="quick" @click="goItems">
        <view class="q-icon"><app-icon name="box" :size="40" color="primary" /></view>
        <text class="q-label">物品管理</text>
      </view>
      <view class="quick" @click="goHistory">
        <view class="q-icon"><app-icon name="history" :size="40" color="primary" /></view>
        <text class="q-label">历史记录</text>
      </view>
      <view class="quick" @click="goStats">
        <view class="q-icon"><app-icon name="chart" :size="40" color="primary" /></view>
        <text class="q-label">数据统计</text>
      </view>
      <view class="quick" @click="goBackup">
        <view class="q-icon"><app-icon name="database" :size="40" color="primary" /></view>
        <text class="q-label">备份恢复</text>
      </view>
    </view>
  </view>
</template>

<script>
import {
  apiStatsOverview, apiUnreadCount, apiNotices, apiTodos, apiCompleteTodo,
} from "../../api";
import { formatDate, PRIORITY_TEXT, PRIORITY_CLASS } from "../../utils/format";
import { getUser } from "../../api/request";
import AppIcon from "../../components/app-icon/app-icon.vue";
import EmptyState from "../../components/empty-state/empty-state.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { AppIcon, EmptyState },
  data() {
    return {
      overview: {},
      unread: 0,
      topNotice: null,
      todayTodos: [],
      priorityText: PRIORITY_TEXT,
      loading: { stats: true, unread: true, notice: true, todos: true },
      errors: { stats: null, unread: null, notice: null, todos: null },
    };
  },
  computed: {
    nickname() {
      const u = getUser();
      return (u && (u.nickname || u.username)) || "朋友";
    },
    greeting() {
      const h = new Date().getHours();
      if (h < 6) return "夜深了";
      if (h < 12) return "早上好";
      if (h < 14) return "中午好";
      if (h < 18) return "下午好";
      return "晚上好";
    },
    spaceName() {
      const u = getUser();
      return (u && u.username ? `${u.nickname || u.username}的家庭空间` : "") || "我的家庭空间";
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
    goReminders() { uni.navigateTo({ url: "/pages/reminders/reminders" }); },
    goItems() { uni.switchTab({ url: "/pages/items/items" }); },
    goTodos() { uni.switchTab({ url: "/pages/todos/todos" }); },
    goTodoForm() { uni.navigateTo({ url: "/pages/todo-form/todo-form" }); },
    goHistory() { uni.navigateTo({ url: "/pages/history/history" }); },
    goStats() { uni.navigateTo({ url: "/pages/stats/stats" }); },
    goBackup() { uni.navigateTo({ url: "/pages/backup/backup" }); },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.home { padding: 16rpx 0 48rpx; }

/* 欢迎区 */
.welcome {
  display: flex; justify-content: space-between; align-items: center;
  margin: 0 $pad $gap; padding: 36rpx 30rpx;
  border-radius: $radius-lg;
  background-color: $color-bg;
  background-image: url("/static/illustrations/home-hero-bg.png");
  background-size: cover; background-position: right center;
  box-shadow: $shadow-card;
}
.hello { font-size: $fs-display; font-weight: 600; line-height: 1.3; }
.space {
  margin-top: 12rpx; display: flex; align-items: center; gap: 8rpx;
  .space-text { font-size: $fs-sub; color: $color-text-sub; }
}
.bell {
  position: relative;
  width: 88rpx; height: 88rpx;
  display: flex; align-items: center; justify-content: center;
  background: $color-card; border-radius: 50%;
  box-shadow: $shadow-card;
}
.badge {
  position: absolute; top: -4rpx; right: -4rpx; min-width: 34rpx; height: 34rpx;
  line-height: 34rpx; text-align: center; background: $color-danger; color: #fff;
  border-radius: $radius-full; font-size: 20rpx; padding: 0 8rpx; box-sizing: border-box;
}
.inline-error {
  margin: -12rpx $pad 12rpx; font-size: $fs-caption; color: $color-danger;
}

/* 公告栏 */
.notice-bar {
  display: flex; align-items: center; gap: 14rpx;
  margin: 0 $pad $gap; padding: 22rpx 26rpx;
  background: $color-card; border-radius: $radius;
  box-shadow: $shadow-card;
  box-sizing: border-box;
}
.notice-level {
  font-size: $fs-caption; color: $color-primary; font-weight: 500; flex-shrink: 0;
  &.important { color: $color-danger; }
}
.notice-title {
  flex: 1; font-size: $fs-sub; color: $color-text;
  overflow: hidden; white-space: nowrap; text-overflow: ellipsis;
}

/* 统计卡片 */
.stats-card {
  display: flex; padding: 36rpx 0;
}
.stat {
  flex: 1; text-align: center;
  & + .stat { border-left: 1rpx solid $color-line; }
}
.num { font-size: 44rpx; font-weight: 600; color: $color-primary; line-height: 1.1; }
.warn-num { color: $color-warn; }
.label { margin-top: 12rpx; font-size: $fs-caption; color: $color-text-sub; }

/* 待办概览 */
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
.more-link {
  margin-top: 16rpx; padding-top: 20rpx; border-top: 1rpx solid $color-line;
  color: $color-primary; font-size: $fs-sub; font-weight: 500;
  display: flex; align-items: center; justify-content: center; gap: 4rpx;
}
.empty-inline { color: $color-text-sub; font-size: $fs-sub; padding: 12rpx 0; }
.module-error {
  margin: 0 $pad $gap; padding: 28rpx; background: $color-card; border-radius: $radius;
  font-size: $fs-caption; color: $color-danger; box-sizing: border-box;
}

/* 快捷入口 */
.quick-grid {
  display: flex; flex-wrap: wrap; gap: $gap; padding: 0 $pad;
}
.quick {
  width: calc(50% - 12rpx); background: $color-card; border-radius: $radius-lg;
  padding: 32rpx; display: flex; align-items: center; gap: 22rpx;
  box-shadow: $shadow-card; box-sizing: border-box;
}
.q-icon {
  width: 76rpx; height: 76rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  background: $color-primary-bg; border-radius: $radius;
}
.q-label { font-size: $fs-body; font-weight: 500; }
</style>
