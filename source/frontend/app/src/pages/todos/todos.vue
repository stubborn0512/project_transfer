<template>
  <view class="page todos-page">
    <!-- 状态筛选 -->
    <view class="filter-bar">
      <view v-for="f in filters" :key="f.value" class="filter"
            :class="{ active: status === f.value }" @click="setStatus(f.value)">
        {{ f.label }}
      </view>
    </view>

    <!-- 待办卡片 -->
    <view class="todo-card" v-for="t in list" :key="t.id">
      <view class="todo-check" :class="{ done: t.status === 'COMPLETED' }"
            @click="toggle(t)">{{ t.status === "COMPLETED" ? "✓" : "" }}</view>
      <view class="todo-main" @click="goEdit(t)">
        <view class="todo-title" :class="{ done: t.status === 'COMPLETED' }">{{ t.title }}</view>
        <view class="todo-meta">
          <text v-if="t.category_name" class="tag">{{ t.category_name }}</text>
          <text class="tag" :class="priorityClass(t.priority)">{{ priorityText[t.priority] }}</text>
          <text class="due" :class="{ overdue: isOverdue(t) }">
            {{ t.due_at ? formatDate(t.due_at, true) : "无截止" }}
          </text>
        </view>
      </view>
      <view class="del" @click="onDelete(t)">删</view>
    </view>

    <view v-if="!list.length" class="empty">暂无待办，点击 + 新建</view>
    <view v-if="hasMore" class="load-more" @click="loadMore">加载更多</view>

    <view class="fab" @click="goForm()">+</view>
  </view>
</template>

<script>
import { apiTodos, apiCompleteTodo, apiDeleteTodo } from "../../api";
import { formatDate, PRIORITY_TEXT, PRIORITY_CLASS, TODO_STATUS_TEXT } from "../../utils/format";

export default {
  data() {
    return {
      status: "", list: [], page: 1, total: 0, pageSize: 20,
      filters: [
        { label: "全部", value: "" },
        { label: "未完成", value: "PENDING" },
        { label: "已完成", value: "COMPLETED" },
        { label: "已取消", value: "CANCELLED" },
      ],
      priorityText: PRIORITY_TEXT,
    };
  },
  computed: {
    hasMore() { return this.list.length < this.total; },
  },
  onShow() {
    this.reload();
  },
  onPullDownRefresh() {
    this.reload().finally(() => uni.stopPullDownRefresh());
  },
  methods: {
    formatDate,
    priorityClass: (p) => PRIORITY_CLASS[p],
    isOverdue(t) {
      return t.due_at && t.status !== "COMPLETED" && new Date(t.due_at) < new Date();
    },
    setStatus(v) {
      this.status = v;
      this.reload();
    },
    async reload() {
      this.page = 1;
      const data = await apiTodos({ page: 1, page_size: this.pageSize, status: this.status });
      this.list = data.list;
      this.total = data.total;
    },
    async loadMore() {
      this.page += 1;
      const data = await apiTodos({ page: this.page, page_size: this.pageSize, status: this.status });
      this.list = this.list.concat(data.list);
    },
    async toggle(t) {
      const next = t.status === "COMPLETED" ? "PENDING" : "COMPLETED";
      await apiCompleteTodo(t.id, next);
      this.reload();
    },
    onDelete(t) {
      uni.showModal({
        title: "删除确认",
        content: `确定删除「${t.title}」吗？`,
        success: async (res) => {
          if (res.confirm) {
            await apiDeleteTodo(t.id);
            this.reload();
          }
        },
      });
    },
    goForm() {
      uni.navigateTo({ url: "/pages/todo-form/todo-form" });
    },
    goEdit(t) {
      uni.navigateTo({ url: `/pages/todo-form/todo-form?id=${t.id}` });
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.todos-page { padding: 24rpx 0 120rpx; }
.filter-bar {
  display: flex; gap: 16rpx; padding: 0 $pad 20rpx;
}
.filter {
  flex: 1; text-align: center; padding: 14rpx 0; background: #fff;
  border-radius: 999rpx; font-size: 26rpx; color: $color-text-sub;
  &.active { background: $color-primary; color: #fff; }
}
.todo-card {
  display: flex; align-items: center; gap: 20rpx; margin: 0 $pad 20rpx;
  padding: 24rpx; background: #fff; border-radius: $radius-lg;
  box-shadow: 0 2rpx 12rpx rgba(94, 128, 104, 0.06);
}
.todo-check {
  width: 48rpx; height: 48rpx; line-height: 44rpx; text-align: center; flex-shrink: 0;
  border: 2rpx solid $color-primary; border-radius: 50%; color: $color-primary;
  &.done { background: $color-primary; color: #fff; }
}
.todo-main { flex: 1; min-width: 0; }
.todo-title { font-size: 30rpx; font-weight: 500; &.done { color: $color-text-sub; text-decoration: line-through; } }
.todo-meta { margin-top: 10rpx; display: flex; gap: 12rpx; align-items: center; flex-wrap: wrap; }
.due { font-size: 22rpx; color: $color-text-sub; &.overdue { color: $color-danger; font-weight: 600; } }
.del {
  color: $color-danger; font-size: 24rpx; padding: 8rpx 16rpx;
  border: 1rpx solid $color-danger; border-radius: 999rpx;
}
.fab {
  position: fixed; right: 40rpx;
  bottom: calc(60rpx + var(--window-bottom, 0px));
  width: 108rpx; height: 108rpx;
  line-height: 100rpx; text-align: center; background: $color-primary; color: #fff;
  border-radius: 50%; font-size: 56rpx; box-shadow: 0 8rpx 24rpx rgba(94, 128, 104, 0.35);
}
.load-more { text-align: center; color: $color-primary; padding: 24rpx; font-size: 26rpx; }
</style>
