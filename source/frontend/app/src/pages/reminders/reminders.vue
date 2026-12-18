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
      <view class="rem-icon" :class="r.level === 'OVERDUE' ? 'danger' : 'warn'">
        <app-icon name="bell" :size="36" :color="r.level === 'OVERDUE' ? 'danger' : 'warn'" />
      </view>
      <view class="rem-main">
        <view class="rem-title">{{ r.title }}</view>
        <view class="rem-meta">
          <text class="tag" :class="levelClass(r.level)">{{ r.level === "OVERDUE" ? "已逾期" : "临近" }}</text>
          <text class="tag plain">{{ typeText[r.reminder_type] }}</text>
        </view>
        <view class="rem-time">提醒时间：{{ formatDate(r.remind_at, true) }}</view>
      </view>
      <view class="rem-actions" v-if="r.status !== 'DONE' && r.status !== 'CANCELLED'">
        <view class="mini-btn" @click="mark(r, 'read')">已处理</view>
        <view class="mini-btn danger" @click="mark(r, 'cancel')">忽略</view>
      </view>
      <text v-else class="tag plain">已结束</text>
    </view>

    <empty-state v-if="!list.length" image="/static/illustrations/reminders-empty.png" icon="bell" title="暂无提醒"
      desc="设置物品有效期/保修/耗材周期或待办截止时间后，系统会自动生成提醒" />
  </view>
</template>

<script>
import { apiReminders, apiMarkRead } from "../../api";
import { formatDate, REMINDER_TYPE_TEXT } from "../../utils/format";
import AppIcon from "../../components/app-icon/app-icon.vue";
import EmptyState from "../../components/empty-state/empty-state.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { AppIcon, EmptyState },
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
    if (!ensureUser()) return;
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

.reminders-page { padding: 16rpx 0 48rpx; }

.rem-card {
  display: flex; align-items: center; gap: 20rpx; margin: 0 $pad 20rpx;
  padding: 26rpx; background: $color-card; border-radius: $radius-lg;
  box-shadow: $shadow-card; box-sizing: border-box;
}
.rem-icon {
  width: 76rpx; height: 76rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  border-radius: $radius;
  &.warn { background: $color-warn-bg; }
  &.danger { background: $color-danger-bg; }
}
.rem-main { flex: 1; min-width: 0; }
.rem-title { font-size: $fs-body; font-weight: 500; }
.rem-meta { margin-top: 10rpx; display: flex; gap: 10rpx; }
.rem-time { margin-top: 8rpx; font-size: $fs-caption; color: $color-text-sub; }
.rem-actions { display: flex; flex-direction: column; gap: 12rpx; }
</style>
