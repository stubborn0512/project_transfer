<template>
  <view class="page todos-page">
    <view class="page-head"><text class="page-heading">待办</text><view class="head-sub">管理家庭事务，让生活更有条理</view></view>
    <view class="todo-overview">
      <image class="overview-decor" src="/static/illustrations/todos-overview-decor.png" mode="aspectFit" aria-hidden="true" />
      <view class="overview-icon"><app-icon name="calendar-check" :size="74" color="primary" /></view>
      <view class="overview-cell"><text class="count">{{ overview ? overview.all : '—' }}</text><text>全部任务</text></view>
      <view class="overview-cell"><text class="count">{{ overview ? overview.pending : '—' }}</text><text>未完成</text></view>
      <view class="overview-cell"><text class="count">{{ overview ? overview.completed : '—' }}</text><text>已完成</text></view>
    </view>
    <view v-if="overviewError" class="overview-retry" @click="loadOverview">统计加载失败，点击重试</view>
    <view class="filter-bar">
      <button v-for="f in filters" :key="f.value" class="filter" :class="{ active: status === f.value }" @click="setStatus(f.value)">{{ f.label }}</button>
    </view>
    <view v-if="listError" class="error-panel"><text>{{ listError }}</text><button @click="retryList">重新加载</button></view>
    <view v-if="loading && !list.length" class="loading-panel">正在加载家庭待办…</view>
    <view v-for="t in list" :key="t.id" class="todo-card" :class="{ completed: t.status === 'COMPLETED', cancelled: t.status === 'CANCELLED' }">
      <button class="todo-check" :class="{ done: t.status === 'COMPLETED' }" :disabled="busyActionId !== null" :aria-label="t.status === 'COMPLETED' ? `重新打开${t.title}` : `完成${t.title}`" @click="toggle(t)">
        <app-icon v-if="t.status === 'COMPLETED'" name="check" :size="28" color="white" />
      </button>
      <view class="todo-main" role="button" tabindex="0" @click="goEdit(t)" @keydown.enter="goEdit(t)">
        <view class="todo-title">{{ t.title }}</view>
        <view class="todo-meta">
          <text v-if="t.category_name" class="tag category-tag">{{ t.category_name }}</text>
          <text class="tag priority-tag" :class="priorityClass(t.priority)">{{ priorityText[t.priority] || '未设优先级' }}</text>
          <text v-if="t.status === 'CANCELLED'" class="tag cancelled-tag">已取消</text>
          <view class="due" :class="{ overdue: isOverdue(t) }"><app-icon name="clock" :size="21" :color="isOverdue(t) ? 'danger' : 'grey'" /><text>{{ t.due_at ? formatDate(t.due_at, true) : '无截止时间' }}</text></view>
        </view>
      </view>
      <button class="del" :disabled="busyActionId !== null" :aria-label="`删除${t.title}`" @click="onDelete(t)"><app-icon name="trash" :size="32" color="danger" /></button>
    </view>
    <empty-state v-if="!loading && !listError && !list.length" image="/static/illustrations/todos-empty.png" icon="list-check" title="暂无待办" desc="点击右下角 + 新建一条待办" />
    <button v-if="hasMore && !listError" class="load-more" :disabled="loading" @click="loadMore">{{ loading ? '正在加载…' : '加载更多' }}</button>
    <view v-else-if="list.length && !loading && !listError" class="list-end">已展示全部 {{ total }} 条待办</view>
    <button class="fab" aria-label="新建待办" @click="goForm()"><app-icon name="plus" :size="52" color="white" /></button>
    <custom-tabbar :tab-index="2" />
  </view>
</template>

<script>
import { apiTodos, apiCompleteTodo, apiDeleteTodo } from "../../api";
import { formatDate, PRIORITY_TEXT, PRIORITY_CLASS } from "../../utils/format";
import AppIcon from "../../components/app-icon/app-icon.vue";
import EmptyState from "../../components/empty-state/empty-state.vue";
import CustomTabbar from "../../components/custom-tabbar/custom-tabbar.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { AppIcon, EmptyState, CustomTabbar },
  data() {
    return {
      status: "", list: [], page: 1, total: 0, pageSize: 20,
      loading: false, listError: "", requestSerial: 0, overviewSerial: 0, actionSerial: 0, unloaded: false,
      overview: null, overviewError: false, loadedStatus: null, failedRequest: null, busyActionId: null,
      filters: [{ label: "全部", value: "" }, { label: "未完成", value: "PENDING" }, { label: "已完成", value: "COMPLETED" }, { label: "已取消", value: "CANCELLED" }],
      priorityText: PRIORITY_TEXT,
    };
  },
  computed: { hasMore() { return this.list.length < this.total; } },
  onShow() {
    if (!ensureUser()) return;
    uni.$emit("tabbar-show", 2);
    this.reload();
  },
  onPullDownRefresh() { this.reload().finally(() => uni.stopPullDownRefresh()); },
  onUnload() { this.unloaded = true; this.actionSerial += 1; this.busyActionId = null; this.requestSerial += 1; this.overviewSerial += 1; },
  methods: {
    validCount(value) { return Number.isSafeInteger(value) && value >= 0; },
    validId(value) { return Number.isSafeInteger(value) && value > 0; },
    validPage(data) { return !!(data && Array.isArray(data.list) && this.validCount(data.total) && data.list.every(t => t && this.validId(t.id) && typeof t.title === "string")); },
    formatDate,
    priorityClass: (p) => PRIORITY_CLASS[p],
    isOverdue(t) { return !!(t.due_at && t.status === "PENDING" && new Date(t.due_at) < new Date()); },
    setStatus(v) {
      if (this.status === v) return;
      this.status = v;
      this.reload();
    },
    async loadOverview() {
      const serial = ++this.overviewSerial;
      try {
        // 使用各状态真实总数，不把本页条数冒充全量统计。
        const results = await Promise.all(["", "PENDING", "COMPLETED"].map(status => apiTodos({ page: 1, page_size: 1, status })));
        if (serial !== this.overviewSerial) return;
        if (!results.every(this.validPage)) throw new Error("待办概览响应无效");
        this.overview = { all: results[0].total, pending: results[1].total, completed: results[2].total };
        this.overviewError = false;
      } catch (e) { if (serial === this.overviewSerial) this.overviewError = true; }
    },
    async reload() {
      if (this.loadedStatus !== this.status) { this.list = []; this.page = 1; this.total = 0; }
      await Promise.all([this.fetchPage(true, 1), this.loadOverview()]);
    },
    retryList() {
      if (this.loading || !this.failedRequest) return;
      return this.fetchPage(this.failedRequest.reset, this.failedRequest.page);
    },
    loadMore() {
      if (this.loading || this.listError || !this.hasMore) return;
      return this.fetchPage(false, this.page + 1);
    },
    async fetchPage(reset, nextPage) {
      const serial = ++this.requestSerial;
      const status = this.status;
      this.loading = true; this.listError = ""; this.failedRequest = null;
      try {
        const data = await apiTodos({ page: nextPage, page_size: this.pageSize, status });
        if (serial !== this.requestSerial) return;
        if (!this.validPage(data)) throw new Error("待办列表响应无效");
        this.list = reset ? data.list : this.list.concat(data.list);
        this.total = data.total; this.page = nextPage; this.loadedStatus = status;
      } catch (e) {
        if (serial === this.requestSerial) {
          this.failedRequest = { reset, page: nextPage };
          this.listError = this.list.length ? "加载失败，已保留现有待办，请重试。" : "待办加载失败，请检查网络后重试。";
        }
      } finally { if (serial === this.requestSerial) this.loading = false; }
    },
    async toggle(t) {
      if (this.unloaded || this.busyActionId !== null || !t || !this.validId(t.id)) return;
      const id = t.id, next = t.status === "COMPLETED" ? "PENDING" : "COMPLETED", serial = ++this.actionSerial;
      this.busyActionId = id;
      try {
        await apiCompleteTodo(id, next);
        if (!this.unloaded && serial === this.actionSerial) await this.reload();
      } catch (e) { /* 请求层保留真实错误提示。 */ }
      finally { if (serial === this.actionSerial) this.busyActionId = null; }
    },
    onDelete(t) {
      if (this.unloaded || this.busyActionId !== null || !t || !this.validId(t.id)) return;
      const id = t.id, title = t.title, serial = ++this.actionSerial;
      this.busyActionId = id;
      let handled = false;
      const release = () => { if (serial === this.actionSerial) this.busyActionId = null; };
      const fail = () => { if (!handled) { handled = true; release(); } };
      try {
        uni.showModal({
          title: "删除确认", content: `确定删除「${title}」吗？`, fail,
          success: async (res) => {
            if (handled) return;
            handled = true;
            if (!res || !res.confirm || this.unloaded || serial !== this.actionSerial) { release(); return; }
            try {
              await apiDeleteTodo(id);
              if (!this.unloaded && serial === this.actionSerial) await this.reload();
            } catch (e) { /* 删除失败时不移除本地条目。 */ }
            finally { release(); }
          },
        });
      } catch (e) { fail(); }
    },
    goForm() { uni.navigateTo({ url: "/pages/todo-form/todo-form" }); },
    goEdit(t) { uni.navigateTo({ url: `/pages/todo-form/todo-form?id=${t.id}` }); },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";
.todos-page { background:#f8f6f0; color:#34413a; padding:calc(var(--status-bar-height, 0px) + 24rpx) 0 calc(280rpx + env(safe-area-inset-bottom,0px)); overflow-x:hidden; }
button { margin:0; padding:0; font-family:inherit; line-height:normal; &::after { border:0; } &[disabled] { opacity:.55; } }
.page-head { margin:0 28rpx 34rpx; }.page-heading { font-size:54rpx; line-height:1.15; font-weight:700; }.head-sub { color:#7a8d79; font-size:24rpx; line-height:1.5; margin-top:8rpx; }
.todo-overview { position:relative; overflow:hidden; display:flex; align-items:center; margin:0 28rpx 30rpx; padding:24rpx 20rpx; min-height:140rpx; box-sizing:border-box; background:#edf3e6; border-radius:28rpx; }
.overview-decor { position:absolute; right:-8rpx; bottom:-6rpx; width:330rpx; height:158rpx; z-index:0; pointer-events:none; opacity:.7; }
.overview-icon, .overview-cell { position:relative; z-index:1; }
.overview-icon { width:112rpx; flex-shrink:0; display:flex; align-items:center; justify-content:center; }
.overview-cell { display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8rpx; flex:1; font-size:22rpx; color:#7f8b79; border-right:1rpx solid #dce6d4; &:last-child { border:0; } }.count { font-size:46rpx; line-height:1.1; font-weight:650; color:#344139; }
.overview-retry { margin:-14rpx 28rpx 24rpx; font-size:22rpx; color:$color-danger; }
.filter-bar { display:flex; flex-wrap:nowrap; gap:4rpx; padding:0 28rpx; margin-bottom:28rpx; }.filter-bar .filter { flex:1; min-width:0; height:72rpx; padding:0; display:flex; align-items:center; justify-content:center; font-size:25rpx; background:#fff; color:#37433d; border:0; box-shadow:none; border-radius:40rpx; &.active { color:white; background:#779b7d; box-shadow:0 8rpx 16rpx rgba(90,124,90,.14); font-weight:600; } }
.todo-card { display:flex; align-items:center; gap:26rpx; margin:0 28rpx 18rpx; padding:28rpx 26rpx; min-height:140rpx; box-sizing:border-box; background:#fff; border-radius:28rpx; box-shadow:0 8rpx 18rpx rgba(61,75,50,.035); }
.todo-check { width:48rpx; height:48rpx; background:transparent; border:2rpx solid #bdcfb3; border-radius:50%; display:flex; align-items:center; justify-content:center; flex-shrink:0; &.done { background:#6e9675; border-color:#6e9675; } }
.todo-main { flex:1; min-width:0; }.todo-title { font-size:30rpx; font-weight:650; line-height:1.4; overflow-wrap:anywhere; }.completed .todo-title,.cancelled .todo-title { color:#9da69b; }.cancelled .todo-title { text-decoration:line-through; }
.todo-meta { display:flex; align-items:center; flex-wrap:wrap; gap:10rpx; margin-top:12rpx; }.tag { font-size:21rpx; line-height:1.2; padding:7rpx 10rpx; border-radius:12rpx; box-shadow:none; background:#edf4e5; color:#638069; }.priority-tag { color:#bb9552; background:#fff2df; &.danger { color:#e4953c; background:#fff1dc; } &.plain { color:#80a163; background:#eff6e4; } }.cancelled-tag { color:#90968c; background:#f0f1ed; }
.due { display:flex; align-items:center; gap:7rpx; font-size:22rpx; color:#979f98; line-height:1.4; text { overflow-wrap:anywhere; } &.overdue { color:#ef514e; } }
.del { width:50rpx; height:64rpx; display:flex; align-items:center; justify-content:center; flex-shrink:0; background:transparent; }
.error-panel { display:flex; align-items:center; gap:16rpx; margin:0 28rpx 22rpx; padding:24rpx; border-radius:22rpx; color:$color-danger; background:$color-danger-bg; font-size:23rpx; text { flex:1; } button { padding:14rpx; color:$color-danger; background:white; font-size:22rpx; border-radius:16rpx; } }
.loading-panel,.list-end { padding:28rpx; text-align:center; font-size:23rpx; color:#8c9789; }.load-more { background:transparent; width:100%; }
.todos-page .fab { width:116rpx; height:116rpx; right:36rpx; bottom:calc(212rpx + env(safe-area-inset-bottom,0px)); background:#739b7b; box-shadow:0 12rpx 24rpx rgba(61,85,51,.18); }
/* 与页面 rpx 保持同一尺度，仅约束本页业务图标，不影响公共底栏。 */
.overview-icon :deep(.app-icon) { width:74rpx !important; height:74rpx !important; }
.todo-check :deep(.app-icon) { width:28rpx !important; height:28rpx !important; }
.due :deep(.app-icon) { width:21rpx !important; height:21rpx !important; }
.del :deep(.app-icon) { width:32rpx !important; height:32rpx !important; }
.fab :deep(.app-icon) { width:52rpx !important; height:52rpx !important; }
@media screen and (max-width:360px) { .todo-card { gap:18rpx; padding:24rpx 22rpx; }.todo-title { font-size:29rpx; }.due { font-size:20rpx; }.overview-icon { width:94rpx; } }
</style>
