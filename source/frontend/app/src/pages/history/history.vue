<template>
  <view class="page history-page">
    <!-- 类型筛选 -->
    <view class="filter-bar">
      <view v-for="f in filters" :key="f.value" class="filter"
            :class="{ active: recordType === f.value }" @click="setType(f.value)">
        {{ f.label }}
      </view>
    </view>

    <view v-if="loading" class="state-line">正在加载记录…</view>
    <view v-else-if="loadError" class="state-line error" @click="reload">{{ loadError }} · 点击重试</view>
    <!-- 时间轴列表 -->
    <view class="timeline" v-if="list.length">
      <view class="tl-item" v-for="h in list" :key="h.id">
        <view class="tl-dot" :class="dotClass(h.record_type)"></view>
        <view class="tl-card" @click="expand(h)">
          <view class="tl-head">
            <view class="record-icon" :class="tagClass(h.record_type)"><app-icon :name="recordIcon(h.record_type)" :size="40" :color="h.record_type === 'REPAIR' ? 'warn' : 'primary'" /></view>
            <text class="tl-time">{{ formatDate(h.occurred_at, true) }}</text>
          </view>
          <view class="tl-title">{{ h.title }}</view>
          <view class="tl-sub">
            <text v-if="h.category_name">{{ h.category_name }} · </text>
            <text v-if="h.amount !== null && h.amount !== undefined">{{ formatMoney(h.amount) }}</text>
          </view>
          <view v-if="expandedId === h.id && h.detail" class="tl-detail">{{ h.detail }}</view>
        </view>
      </view>
    </view>
    <view class="card" v-else-if="!loading && !loadError">
      <empty-state image="/static/illustrations/history-empty.png" icon="history" title="暂无记录" />
    </view>
    <view v-if="hasMore && !loading && !loadError" class="load-more" @click="loadMore">{{ moreLoading ? '加载中…' : moreError || '加载更多' }}</view>
  </view>
</template>

<script>
import { apiHistory } from "../../api";
import { formatDate, formatMoney, RECORD_TYPE_TEXT } from "../../utils/format";
import EmptyState from "../../components/empty-state/empty-state.vue";
import AppIcon from "../../components/app-icon/app-icon.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { EmptyState, AppIcon },
  data() {
    return {
      recordType: "", list: [], page: 1, total: 0, itemId: null,
      expandedId: null, loading: false, loadError: "", moreLoading: false, moreError: "", requestSeq: 0,
      filters: [
        { label: "全部", value: "" },
        { label: "购买", value: "PURCHASE" },
        { label: "维修", value: "REPAIR" },
        { label: "更换", value: "REPLACEMENT" },
        { label: "完成待办", value: "TODO_COMPLETE" },
      ],
      typeText: RECORD_TYPE_TEXT,
    };
  },
  computed: {
    hasMore() { return this.list.length < this.total; },
  },
  onLoad(query) {
    if (query.item_id) this.itemId = Number(query.item_id);
  },
  onShow() {
    if (!ensureUser()) return;
    this.reload();
  },
  onUnload() { this.requestSeq += 1; },
  methods: {
    formatDate, formatMoney,
    recordIcon(t) { return ({ PURCHASE: "box", REPAIR: "wrench", REPLACEMENT: "refresh", TODO_COMPLETE: "calendar-check" })[t] || "history"; },
    tagClass: (t) => (t === "PURCHASE" ? "" : t === "REPAIR" ? "warn" : t === "REPLACEMENT" ? "danger" : "plain"),
    dotClass: (t) => ({ PURCHASE: "g", REPAIR: "w", REPLACEMENT: "d", TODO_COMPLETE: "g" }[t] || "g"),
    setType(v) {
      this.recordType = v;
      this.reload();
    },
    expand(h) {
      this.expandedId = this.expandedId === h.id ? null : h.id;
    },
    async reload() {
      const seq = ++this.requestSeq; const recordType = this.recordType;
      this.loading = true; this.loadError = ""; this.moreError = ""; this.moreLoading = false; this.list = []; this.total = 0;
      try {
        const data = await apiHistory({ page: 1, page_size: 20, record_type: recordType, item_id: this.itemId });
        if (seq !== this.requestSeq) return;
        this.page = 1; this.list = data.list; this.total = data.total;
      } catch (e) { if (seq === this.requestSeq) this.loadError = "历史记录加载失败"; }
      finally { if (seq === this.requestSeq) this.loading = false; }
    },
    async loadMore() {
      if (this.loading || this.loadError || this.moreLoading || !this.hasMore) return;
      const seq = this.requestSeq; const nextPage = this.page + 1;
      this.moreLoading = true; this.moreError = "";
      try {
        const data = await apiHistory({ page: nextPage, page_size: 20, record_type: this.recordType, item_id: this.itemId });
        if (seq !== this.requestSeq) return;
        this.list = this.list.concat(data.list); this.page = nextPage; this.total = data.total;
      } catch (e) { if (seq === this.requestSeq) this.moreError = "加载失败，点击重试"; }
      finally { if (seq === this.requestSeq) this.moreLoading = false; }
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.history-page { padding: 20rpx 0 64rpx; background: #f8f7f3; }
.filter-bar { flex-wrap: nowrap; gap: 12rpx; padding: 0 32rpx 32rpx; }
.filter-bar .filter { flex: 1; padding: 16rpx 0; text-align: center; font-size: 24rpx; color: #838a7e; background: #fffefa; box-shadow: 0 4rpx 10rpx #d9ddd333; }
.filter-bar .filter.active { background: #779574; box-shadow: 0 6rpx 12rpx #73856c33; }
.state-line { padding: 22rpx 32rpx; color: #8b9588; font-size: 24rpx; }.error { color: #bc7462; }

.timeline { padding: 0 $pad; }
.tl-item { display: flex; gap: 20rpx; }
.tl-dot {
  width: 22rpx; height: 22rpx; border-radius: 50%; background: #829b82;
  margin-top: 36rpx; flex-shrink: 0; position: relative; z-index: 1;
  &.w, &.d { background: #829b82; }
}
.tl-item { position: relative; gap: 24rpx; }
.tl-item:not(:last-child)::before { content: ''; position: absolute; left: 10rpx; top: 48rpx; bottom: -36rpx; width: 2rpx; background: #dfe5d7; }
.tl-head .tag { box-shadow: none; font-size: 20rpx; padding: 8rpx 16rpx; border-radius: 10rpx; background: #eaf0e2; }
.tl-head .tag.warn { background: #f7ecd7; }
.tl-head .tag.danger { background: #edf0e4; color: #7f916e; }
.tl-card {
  flex: 1; min-width: 0; background: #fffefa; border-radius: 28rpx; padding: 24rpx 26rpx;
  margin-bottom: 24rpx; border: 1rpx solid #e9eae2; box-shadow: 0 8rpx 20rpx #7d8b6710; box-sizing: border-box;
}
.tl-head { display: flex; justify-content: space-between; align-items: center; }
.record-icon { display: flex; align-items: center; justify-content: center; width: 58rpx; height: 58rpx; border-radius: 50%; background: #edf3e8; }.record-icon.warn { background: #f8f0e2; }
.tl-time { font-size: $fs-caption; color: $color-text-sub; }
.tl-title { margin-top: 10rpx; font-size: 28rpx; font-weight: 600; color: #40493c; }
.tl-sub { margin-top: 8rpx; font-size: $fs-caption; color: $color-text-sub; }
.tl-detail {
  margin-top: 14rpx; padding: 18rpx; background: $color-primary-bg;
  border-radius: $radius-sm; font-size: $fs-caption; color: $color-text;
  line-height: 1.5;
}
/* 图标小于记录图标容器，且与时间轴使用相同 rpx 尺度。 */
.record-icon :deep(.app-icon) { width: 40rpx !important; height: 40rpx !important; }
</style>
