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
            @click="toggle(t)">
        <app-icon v-if="t.status === 'COMPLETED'" name="check" :size="26" color="white" />
      </view>
      <view class="todo-main" @click="goEdit(t)">
        <view class="todo-title" :class="{ done: t.status === 'COMPLETED' }">{{ t.title }}</view>
        <view class="todo-meta">
          <text v-if="t.category_name" class="tag">{{ t.category_name }}</text>
          <text class="tag" :class="priorityClass(t.priority)">{{ priorityText[t.priority] }}</text>
          <text class="due" :class="{ overdue: isOverdue(t) }">
            <app-icon v-if="isOverdue(t)" name="clock" :size="24" color="danger" />
            {{ t.due_at ? formatDate(t.due_at, true) : "无截止" }}
          </text>
        </view>
      </view>
      <view class="del" @click="onDelete(t)">
        <app-icon name="trash" :size="34" color="danger" />
      </view>
    </view>

    <empty-state v-if="!list.length" image="/static/illustrations/todos-empty.png" icon="list-check" title="暂无待办"
      desc="点击右下角 + 新建一条待办" />
    <view v-if="hasMore" class="load-more" @click="loadMore">加载更多</view>

    <view class="fab" @click="goForm()">
      <app-icon name="plus" :size="52" color="white" />
    </view>

    <custom-tabbar :tab-index="2" />
  </view>
</template>

<script>
import { apiTodos, apiCompleteTodo, apiDeleteTodo } from "../../api";
import { formatDate, PRIORITY_TEXT, PRIORITY_CLASS, TODO_STATUS_TEXT } from "../../utils/format";
import AppIcon from "../../components/app-icon/app-icon.vue";
import EmptyState from "../../components/empty-state/empty-state.vue";
import CustomTabbar from "../../components/custom-tabbar/custom-tabbar.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { AppIcon, EmptyState, CustomTabbar },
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
    if (!ensureUser()) return;
    // 通知自定义 TabBar：本页显示，重放滑动胶囊/图标动效（参数为本 tab 序号）
    uni.$emit("tabbar-show", 2);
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

.todos-page { padding: 16rpx 0 160rpx; }

.todo-card {
  display: flex; align-items: center; gap: 20rpx; margin: 0 $pad 20rpx;
  padding: 28rpx 26rpx; background: $color-card; border-radius: $radius-lg;
  box-shadow: $shadow-card; box-sizing: border-box;
}
.todo-check {
  width: 48rpx; height: 48rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  border: 2rpx solid $color-primary-light; border-radius: 50%;
  &.done { background: $color-primary; border-color: $color-primary; }
}
.todo-main { flex: 1; min-width: 0; }
.todo-title {
  font-size: $fs-subtitle; font-weight: 500;
  &.done { color: $color-text-hint; text-decoration: line-through; }
}
.todo-meta {
  margin-top: 12rpx; display: flex; gap: 12rpx; align-items: center; flex-wrap: wrap;
}
.due {
  font-size: $fs-caption; color: $color-text-sub;
  display: inline-flex; align-items: center; gap: 4rpx;
  &.overdue { color: $color-danger; font-weight: 600; }
}
.del {
  width: 64rpx; height: 64rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
}
.fab { line-height: 1; }
.load-more { text-align: center; color: $color-primary; padding: 28rpx; font-size: $fs-sub; }
</style>
