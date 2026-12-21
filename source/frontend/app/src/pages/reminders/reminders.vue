<template>
  <view class="page reminders-page">
    <view v-if="loading" class="state-line">正在加载提醒…</view>
    <view v-else-if="loadError" class="state-line error" @click="reload">{{ loadError }} · 点击重试</view>
    <!-- 类型筛选 -->
    <view class="filter-bar">
      <view v-for="f in filters" :key="f.value" class="filter"
            :class="{ active: type === f.value }" @click="setType(f.value)">
        {{ f.label }}
      </view>
    </view>

    <view class="rem-card" v-for="r in list" :key="r.id">
      <view class="rem-icon" :class="r.level === 'OVERDUE' ? 'danger' : 'warn'">
        <app-icon :name="reminderIcon(r.reminder_type)" :size="56" :color="r.level === 'OVERDUE' ? 'danger' : 'warn'" />
      </view>
      <view class="rem-main">
        <view class="rem-title">{{ r.title }}</view>
        <view class="rem-meta">
          <text class="tag" :class="levelClass(r.level)">{{ r.level === "OVERDUE" ? "已逾期" : "临近" }}</text>
          <text class="tag plain">{{ typeText[r.reminder_type] }}</text>
        </view>
        <view class="rem-time"><app-icon name="clock" :size="22" color="ink" /> 提醒时间：{{ formatDate(r.remind_at, true) }}</view>
      </view>
      <view class="rem-actions" v-if="r.status !== 'DONE' && r.status !== 'CANCELLED'">
        <view class="mini-btn" @click="mark(r, 'read')"><app-icon name="check" :size="22" /> 已处理</view>
        <view class="mini-btn danger" @click="mark(r, 'cancel')">忽略</view>
      </view>
      <text v-else class="tag plain">已结束</text>
    </view>

    <empty-state v-if="!loading && !loadError && !list.length" image="/static/illustrations/reminders-empty.png" icon="bell" title="暂无提醒"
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
      type: "", list: [], total: 0, page: 1, loading: false, loadError: "", requestSeq: 0, markingId: null,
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
  onUnload() { this.requestSeq += 1; },
  methods: {
    formatDate,
    levelClass: (l) => (l === "OVERDUE" ? "danger" : "warn"),
    setType(v) {
      this.type = v;
      this.reload();
    },
    reminderIcon(t) { return ({ TODO_DUE: "calendar-check", ITEM_EXPIRY: "apple", WARRANTY_EXPIRY: "shield", CONSUMABLE_REPLACE: "refresh" })[t] || "bell"; },
    async reload() {
      const seq = ++this.requestSeq; const type = this.type;
      this.loading = true; this.loadError = ""; this.list = []; this.total = 0;
      try {
        const data = await apiReminders({ page: 1, page_size: 50, type });
        if (seq !== this.requestSeq) return;
        this.list = data.list; this.total = data.total;
      } catch (e) { if (seq === this.requestSeq) this.loadError = "提醒加载失败"; }
      finally { if (seq === this.requestSeq) this.loading = false; }
    },
    async mark(r, action) {
      if (this.markingId !== null) return;
      this.markingId = r.id;
      try { await apiMarkRead(r.id, action); await this.reload(); }
      catch (e) { uni.showToast({ title: "处理失败，请重试", icon: "none" }); }
      finally { this.markingId = null; }
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.reminders-page { padding: 20rpx 0 64rpx; background: #f8f7f3; }
.filter-bar { gap: 14rpx; flex-wrap: nowrap; padding: 0 32rpx 30rpx; }
.filter-bar .filter { flex: 1; padding: 16rpx 0; text-align: center; font-size: 26rpx; border-radius: 28rpx; color: #727a72; box-shadow: 0 4rpx 10rpx #d9ddd333; background: #fff; }
.filter-bar .filter.active { background: #759174; box-shadow: 0 6rpx 12rpx #73856c33; }
.state-line { padding: 22rpx 32rpx; color: #8b9588; font-size: 24rpx; }.error { color: #bc7462; }

.rem-card {
  display: flex; align-items: center; gap: 20rpx; margin: 0 $pad 20rpx;
  padding: 28rpx 22rpx; background: #fffefa; border: 1rpx solid #e9eae2; border-radius: 30rpx;
  box-shadow: $shadow-card; box-sizing: border-box;
}
.rem-icon {
  width: 98rpx; height: 98rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  border-radius: $radius;
  &.warn { background: $color-warn-bg; }
  &.danger { background: $color-danger-bg; }
}
.rem-main { flex: 1; min-width: 0; }
.rem-title { font-size: 29rpx; font-weight: 600; color: #3f483d; }
.tag { font-size: 20rpx; padding: 7rpx 14rpx; border-radius: 10rpx; box-shadow: none; }
.rem-actions .mini-btn { display: flex; align-items: center; justify-content: center; padding: 12rpx 16rpx; font-size: 22rpx; border-radius: 20rpx; background: #edf2e9; box-shadow: none; }
.rem-actions .mini-btn.danger { background: #f8f5ee; color: #95988b; }
.rem-meta { margin-top: 10rpx; display: flex; gap: 10rpx; }
.rem-time { display: flex; align-items: center; gap: 6rpx; margin-top: 16rpx; font-size: 20rpx; color: #8e9488; }
.rem-actions { display: flex; flex-direction: column; gap: 12rpx; }
/* 业务图标与卡片使用相同 rpx 尺度，避免宽屏内联 px 挤压内容。 */
.rem-icon :deep(.app-icon) { width: 56rpx !important; height: 56rpx !important; }
.rem-time :deep(.app-icon), .rem-actions .mini-btn :deep(.app-icon) { width: 22rpx !important; height: 22rpx !important; }
</style>
