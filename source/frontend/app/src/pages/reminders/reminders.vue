<template>
  <view class="page reminders-page">
    <!-- 类型筛选 -->
    <view class="filter-bar">
      <view v-for="f in filters" :key="f.value" class="filter"
            :class="{ active: type === f.value }" @click="setType(f.value)">
        {{ f.label }}
      </view>
    </view>

    <view class="rem-card" v-for="r in list" :key="r.id">
      <view class="rem-left">
        <text class="tag" :class="levelClass(r.level)">{{ r.level === "OVERDUE" ? "已逾期" : "临近" }}</text>
        <text class="tag plain">{{ typeText[r.reminder_type] }}</text>
      </view>
      <view class="rem-main">
        <view class="rem-title">{{ r.title }}</view>
        <view class="rem-time">提醒时间：{{ formatDate(r.remind_at, true) }}</view>
      </view>
      <view class="rem-actions" v-if="r.status !== 'DONE' && r.status !== 'CANCELLED'">
        <view class="mini-btn" @click="mark(r, 'read')">已处理</view>
        <view class="mini-btn danger" @click="mark(r, 'cancel')">忽略</view>
      </view>
      <text v-else class="tag plain">已结束</text>
    </view>

    <view v-if="!list.length" class="empty">暂无提醒。设置物品有效期/保修/耗材周期或待办截止时间后，系统会自动生成提醒。</view>
  </view>
</template>

<script>
import { apiReminders, apiMarkRead } from "../../api";
import { formatDate, REMINDER_TYPE_TEXT } from "../../utils/format";

export default {
  data() {
    return {
      type: "", list: [], total: 0, page: 1,
      filters: [
        { label: "全部", value: "" },
        { label: "待办", value: "TODO_DUE" },
        { label: "有效期", value: "ITEM_EXPIRY" },
        { label: "保修", value: "WARRANTY_EXPIRY" },
        { label: "耗材", value: "CONSUMABLE_REPLACE" },
      ],
      typeText: REMINDER_TYPE_TEXT,
    };
  },
  onShow() {
    this.reload();
  },
  methods: {
    formatDate,
    levelClass: (l) => (l === "OVERDUE" ? "danger" : "warn"),
    setType(v) {
      this.type = v;
      this.reload();
    },
    async reload() {
      const data = await apiReminders({ page: 1, page_size: 50, type: this.type });
      this.list = data.list;
      this.total = data.total;
    },
    async mark(r, action) {
      await apiMarkRead(r.id, action);
      this.reload();
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.reminders-page { padding: 24rpx 0 40rpx; }
.filter-bar { display: flex; gap: 12rpx; padding: 0 $pad 24rpx; flex-wrap: wrap; }
.filter {
  padding: 12rpx 30rpx; background: #fff; border-radius: 999rpx;
  font-size: 26rpx; color: $color-text-sub;
  &.active { background: $color-primary; color: #fff; }
}
.rem-card {
  display: flex; align-items: center; gap: 16rpx; margin: 0 $pad 20rpx;
  padding: 24rpx; background: #fff; border-radius: $radius-lg;
  box-shadow: 0 2rpx 12rpx rgba(94, 128, 104, 0.06);
}
.rem-left { display: flex; flex-direction: column; gap: 8rpx; }
.rem-main { flex: 1; }
.rem-title { font-size: 28rpx; }
.rem-time { margin-top: 6rpx; font-size: 22rpx; color: $color-text-sub; }
.rem-actions { display: flex; flex-direction: column; gap: 10rpx; }
.mini-btn {
  font-size: 22rpx; color: $color-primary; border: 1rpx solid $color-primary;
  padding: 6rpx 20rpx; border-radius: 999rpx; text-align: center;
  &.danger { color: $color-danger; border-color: $color-danger; }
}
</style>
