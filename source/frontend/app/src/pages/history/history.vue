<template>
  <view class="page history-page">
    <!-- 类型筛选 -->
    <view class="filter-bar">
      <view v-for="f in filters" :key="f.value" class="filter"
            :class="{ active: recordType === f.value }" @click="setType(f.value)">
        {{ f.label }}
      </view>
    </view>

    <!-- 时间轴列表 -->
    <view class="timeline" v-if="list.length">
      <view class="tl-item" v-for="h in list" :key="h.id">
        <view class="tl-dot" :class="dotClass(h.record_type)"></view>
        <view class="tl-card" @click="expand(h)">
          <view class="tl-head">
            <text class="tag" :class="tagClass(h.record_type)">{{ typeText[h.record_type] }}</text>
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
    <view v-else class="empty">暂无记录</view>
    <view v-if="hasMore" class="load-more" @click="loadMore">加载更多</view>
  </view>
</template>

<script>
import { apiHistory } from "../../api";
import { formatDate, formatMoney, RECORD_TYPE_TEXT } from "../../utils/format";

export default {
  data() {
    return {
      recordType: "", list: [], page: 1, total: 0, itemId: null,
      expandedId: null,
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
    this.reload();
  },
  methods: {
    formatDate, formatMoney,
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
      this.page = 1;
      const data = await apiHistory({
        page: 1, page_size: 20, record_type: this.recordType, item_id: this.itemId,
      });
      this.list = data.list;
      this.total = data.total;
    },
    async loadMore() {
      this.page += 1;
      const data = await apiHistory({
        page: this.page, page_size: 20, record_type: this.recordType, item_id: this.itemId,
      });
      this.list = this.list.concat(data.list);
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.history-page { padding: 24rpx 0 40rpx; }
.filter-bar { display: flex; gap: 12rpx; padding: 0 $pad 24rpx; flex-wrap: wrap; }
.filter {
  padding: 12rpx 30rpx; background: #fff; border-radius: 999rpx;
  font-size: 26rpx; color: $color-text-sub;
  &.active { background: $color-primary; color: #fff; }
}
.timeline { padding: 0 $pad; }
.tl-item { display: flex; gap: 20rpx; }
.tl-dot {
  width: 20rpx; height: 20rpx; border-radius: 50%; background: $color-primary;
  margin-top: 40rpx; flex-shrink: 0;
  &.w { background: $color-warn; }
  &.d { background: $color-danger; }
}
.tl-card {
  flex: 1; background: #fff; border-radius: $radius-lg; padding: 24rpx;
  margin-bottom: 20rpx; box-shadow: 0 2rpx 12rpx rgba(94, 128, 104, 0.06);
}
.tl-head { display: flex; justify-content: space-between; align-items: center; }
.tl-time { font-size: 22rpx; color: $color-text-sub; }
.tl-title { margin-top: 12rpx; font-size: 28rpx; font-weight: 500; }
.tl-sub { margin-top: 8rpx; font-size: 24rpx; color: $color-text-sub; }
.tl-detail {
  margin-top: 12rpx; padding: 16rpx; background: rgba(94, 128, 104, 0.06);
  border-radius: $radius; font-size: 24rpx; color: $color-text;
}
.load-more { text-align: center; color: $color-primary; padding: 24rpx; font-size: 26rpx; }
</style>
