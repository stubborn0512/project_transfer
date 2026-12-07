<template>
  <view class="page home">
    <!-- 欢迎/空间标识 -->
    <view class="welcome">
      <view>
        <view class="hello">{{ greeting }}，{{ nickname }}</view>
        <view class="space">{{ spaceName }}</view>
      </view>
      <view class="bell" @click="goReminders">
        <text class="bell-icon">铃</text>
        <view v-if="unread > 0" class="badge">{{ unread > 99 ? "99+" : unread }}</view>
      </view>
    </view>

    <!-- 全局公告 -->
    <view v-if="topNotice" class="notice-bar" @click="showNoticeDetail">
      <text class="notice-level" :class="{ important: topNotice.level === 'IMPORTANT' }">
        {{ topNotice.level === "IMPORTANT" ? "重要" : "公告" }}
      </text>
      <text class="notice-title">{{ topNotice.title }}</text>
    </view>

    <!-- 统计概览 -->
    <view class="card stats-grid">
      <view class="stat" @click="goItems">
        <view class="num">{{ overview.item_total || 0 }}</view>
        <view class="label">物品</view>
      </view>
      <view class="stat" @click="goReminders">
        <view class="num warn-num">{{ overview.expiring_soon || 0 }}</view>
        <view class="label">临期</view>
      </view>
      <view class="stat" @click="goStats">
        <view class="num">{{ overview.month_expense || 0 }}</view>
        <view class="label">本月支出(元)</view>
      </view>
      <view class="stat" @click="goTodos">
        <view class="num">{{ overview.todo_pending || 0 }}</view>
        <view class="label">待办</view>
      </view>
    </view>

    <!-- 今日待办 -->
    <view class="section-title">待办概览</view>
    <view class="card" v-if="todayTodos.length">
      <view class="todo-row" v-for="t in todayTodos" :key="t.id">
        <view class="todo-check" :class="{ done: t.status === 'COMPLETED' }" @click="toggleTodo(t)">
          {{ t.status === "COMPLETED" ? "✓" : "" }}
        </view>
        <view class="todo-main">
          <view class="todo-title" :class="{ done: t.status === 'COMPLETED' }">{{ t.title }}</view>
          <view class="todo-due">{{ t.due_at ? formatDate(t.due_at, true) : "无截止时间" }}</view>
        </view>
        <text class="tag" :class="priorityClass(t.priority)">{{ priorityText[t.priority] }}</text>
      </view>
      <view class="more-link" @click="goTodos">查看全部待办 →</view>
    </view>
    <view class="card" v-else>
      <view class="empty-inline">今天没有待办，安排点什么事吧</view>
      <view class="more-link" @click="goTodoForm">+ 新建待办</view>
    </view>

    <!-- 快捷入口 -->
    <view class="section-title">快捷入口</view>
    <view class="quick-grid">
      <view class="quick" @click="goItems"><text class="q-icon">物</text><text>物品管理</text></view>
      <view class="quick" @click="goHistory"><text class="q-icon">史</text><text>历史记录</text></view>
      <view class="quick" @click="goStats"><text class="q-icon">统</text><text>数据统计</text></view>
      <view class="quick" @click="goBackup"><text class="q-icon">备</text><text>备份恢复</text></view>
    </view>
  </view>
</template>

<script>
import {
  apiStatsOverview, apiUnreadCount, apiNotices, apiTodos, apiCompleteTodo,
} from "../../api";
import { formatDate, PRIORITY_TEXT, PRIORITY_CLASS } from "../../utils/format";
import { getUser } from "../../api/request";

export default {
  data() {
    return {
      overview: {},
      unread: 0,
      topNotice: null,
      todayTodos: [],
      priorityText: PRIORITY_TEXT,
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
    this.refresh();
  },
  methods: {
    formatDate,
    priorityClass: (p) => PRIORITY_CLASS[p],
    async refresh() {
      try {
        const [overview, unread, notices] = await Promise.all([
          apiStatsOverview(), apiUnreadCount(), apiNotices({ page_size: 1 }),
        ]);
        this.overview = overview;
        this.unread = unread.unread_count;
        this.topNotice = (notices.list && notices.list[0]) || null;
        const todos = await apiTodos({ status: "PENDING", page_size: 3 });
        this.todayTodos = todos.list || [];
      } catch (e) {
        // 静默：登录态异常由 request 处理
      }
    },
    async toggleTodo(t) {
      const next = t.status === "COMPLETED" ? "PENDING" : "COMPLETED";
      await apiCompleteTodo(t.id, next);
      this.refresh();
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

.home { padding: 24rpx 0 40rpx; }
.welcome {
  display: flex; justify-content: space-between; align-items: center;
  padding: 24rpx $pad 32rpx;
}
.hello { font-size: 38rpx; font-weight: 600; }
.space { margin-top: 8rpx; font-size: 24rpx; color: $color-text-sub; }
.bell { position: relative; width: 80rpx; height: 80rpx; }
.bell-icon {
  display: block; width: 80rpx; height: 80rpx; line-height: 80rpx; text-align: center;
  background: #fff; border-radius: 50%; color: $color-primary; font-size: 34rpx;
}
.badge {
  position: absolute; top: -6rpx; right: -6rpx; min-width: 34rpx; height: 34rpx;
  line-height: 34rpx; text-align: center; background: $color-danger; color: #fff;
  border-radius: 999rpx; font-size: 20rpx; padding: 0 8rpx;
}
.notice-bar {
  display: flex; align-items: center; gap: 16rpx;
  margin: 0 $pad 24rpx; padding: 20rpx 24rpx;
  background: rgba(94, 128, 104, 0.08); border-radius: $radius;
}
.notice-level {
  font-size: 22rpx; color: $color-primary;
  &.important { color: $color-danger; font-weight: 600; }
}
.notice-title { flex: 1; font-size: 26rpx; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }

.stats-grid {
  display: flex; justify-content: space-around; padding: 30rpx 0;
}
.stat { text-align: center; }
.num { font-size: 40rpx; font-weight: 600; color: $color-primary; }
.warn-num { color: $color-warn; }
.label { margin-top: 8rpx; font-size: 22rpx; color: $color-text-sub; }

.todo-row {
  display: flex; align-items: center; gap: 20rpx; padding: 16rpx 0;
}
.todo-check {
  width: 44rpx; height: 44rpx; line-height: 40rpx; text-align: center;
  border: 2rpx solid $color-primary; border-radius: 50%; color: $color-primary;
  &.done { background: $color-primary; color: #fff; }
}
.todo-main { flex: 1; }
.todo-title { font-size: 28rpx; &.done { color: $color-text-sub; text-decoration: line-through; } }
.todo-due { margin-top: 4rpx; font-size: 22rpx; color: $color-text-sub; }
.more-link { margin-top: 16rpx; color: $color-primary; font-size: 26rpx; }
.empty-inline { color: $color-text-sub; font-size: 26rpx; padding: 12rpx 0; }

.quick-grid {
  display: flex; gap: 20rpx; padding: 0 $pad; flex-wrap: wrap;
}
.quick {
  width: calc(50% - 10rpx); background: #fff; border-radius: $radius-lg;
  padding: 30rpx; display: flex; align-items: center; gap: 20rpx;
  box-shadow: 0 2rpx 12rpx rgba(94, 128, 104, 0.06); box-sizing: border-box;
}
.q-icon {
  width: 64rpx; height: 64rpx; line-height: 64rpx; text-align: center;
  background: rgba(94, 128, 104, 0.12); color: $color-primary; border-radius: 50%;
}
</style>
