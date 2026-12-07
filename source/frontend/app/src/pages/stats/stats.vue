<template>
  <view class="page stats-page">
    <!-- 物品分类占比 -->
    <view class="section-title">物品分类占比</view>
    <view class="card">
      <view v-if="catStats.length" class="bars">
        <view class="bar-row" v-for="s in catStats" :key="s.name">
          <text class="bar-name">{{ s.name }}</text>
          <view class="bar-track">
            <view class="bar-fill" :style="{ width: s.percentage + '%' }"></view>
          </view>
          <text class="bar-num">{{ s.count }} ({{ s.percentage }}%)</text>
        </view>
      </view>
      <view v-else class="empty">暂无物品数据</view>
    </view>

    <!-- 购买支出（近6个月） -->
    <view class="section-title">购买支出（近6个月）</view>
    <view class="card">
      <view class="total-line">合计支出 <text class="money">{{ formatMoney(expenseTotal) }}</text></view>
      <view class="chart" v-if="expense.length">
        <view class="col" v-for="m in expense" :key="m.month">
          <view class="col-bar" :style="{ height: barHeight(m.expense) + 'rpx' }">
            <text class="col-num" v-if="m.expense > 0">{{ m.expense }}</text>
          </view>
          <text class="col-label">{{ m.month.slice(5) }}月</text>
        </view>
      </view>
      <view v-else class="empty">暂无支出数据</view>
    </view>

    <!-- 待办完成情况 -->
    <view class="section-title">待办完成情况（近7天）</view>
    <view class="card">
      <view class="rate-line">
        <view class="rate-num">{{ todoStats.overall_rate || 0 }}%</view>
        <view class="rate-sub">累计完成率（{{ todoStats.todo_done || 0 }}/{{ todoStats.todo_total || 0 }}）</view>
      </view>
      <view class="chart" v-if="completion.length">
        <view class="col" v-for="d in completion" :key="d.date">
          <view class="col-bar todo" :style="{ height: cBarHeight(d.completed) + 'rpx' }">
            <text class="col-num" v-if="d.completed > 0">{{ d.completed }}</text>
          </view>
          <text class="col-label">{{ d.date.slice(5) }}</text>
        </view>
      </view>
    </view>

    <!-- 提醒统计 -->
    <view class="section-title">提醒统计</view>
    <view class="card">
      <view class="rem-stats">
        <view class="rem-stat"><view class="rn">{{ overview.unread_reminders || 0 }}</view><view class="rl">未读提醒</view></view>
        <view class="rem-stat"><view class="rn">{{ overview.expiring_soon || 0 }}</view><view class="rl">临期物品</view></view>
        <view class="rem-stat"><view class="rn">{{ overview.item_total || 0 }}</view><view class="rl">物品总数</view></view>
      </view>
    </view>
  </view>
</template>

<script>
import {
  apiStatsOverview, apiStatsItemsCount, apiStatsPurchaseExpense, apiStatsTodoCompletion,
} from "../../api";
import { formatMoney } from "../../utils/format";

export default {
  data() {
    return {
      overview: {}, catStats: [], expense: [], expenseTotal: 0,
      completion: [], todoStats: {},
    };
  },
  onShow() {
    this.refresh();
  },
  methods: {
    formatMoney,
    async refresh() {
      try {
        const [overview, cat, expense, completion] = await Promise.all([
          apiStatsOverview(),
          apiStatsItemsCount("category"),
          apiStatsPurchaseExpense(6),
          apiStatsTodoCompletion(7),
        ]);
        this.overview = overview;
        this.catStats = cat.list;
        this.expense = expense.list;
        this.expenseTotal = expense.total;
        this.completion = completion.list;
        this.todoStats = completion;
      } catch (e) {}
    },
    barHeight(v) {
      const max = Math.max(...this.expense.map((x) => x.expense), 1);
      return Math.max(8, Math.round((v / max) * 200));
    },
    cBarHeight(v) {
      const max = Math.max(...this.completion.map((x) => x.completed), 1);
      return Math.max(8, Math.round((v / max) * 200));
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.stats-page { padding: 24rpx 0 40rpx; }
.bars { display: flex; flex-direction: column; gap: 20rpx; }
.bar-row { display: flex; align-items: center; gap: 16rpx; }
.bar-name { width: 160rpx; font-size: 26rpx; flex-shrink: 0; }
.bar-track {
  flex: 1; height: 24rpx; background: rgba(94, 128, 104, 0.1); border-radius: 999rpx;
  overflow: hidden;
}
.bar-fill { height: 100%; background: $color-primary; border-radius: 999rpx; transition: width 0.4s; }
.bar-num { width: 150rpx; text-align: right; font-size: 22rpx; color: $color-text-sub; }

.total-line { font-size: 26rpx; color: $color-text-sub; margin-bottom: 20rpx;
  .money { color: $color-primary; font-size: 34rpx; font-weight: 600; } }
.chart {
  display: flex; justify-content: space-between; align-items: flex-end;
  height: 300rpx; padding: 10rpx 0;
}
.col { display: flex; flex-direction: column; align-items: center; justify-content: flex-end; flex: 1; }
.col-bar {
  width: 40rpx; background: rgba(94, 128, 104, 0.75); border-radius: 8rpx 8rpx 0 0;
  position: relative; min-height: 8rpx;
  &.todo { background: rgba(201, 154, 91, 0.75); }
}
.col-num {
  position: absolute; top: -34rpx; left: 50%; transform: translateX(-50%);
  font-size: 20rpx; color: $color-text-sub; white-space: nowrap;
}
.col-label { margin-top: 10rpx; font-size: 20rpx; color: $color-text-sub; }

.rate-line { display: flex; align-items: baseline; gap: 20rpx; margin-bottom: 20rpx; }
.rate-num { font-size: 56rpx; font-weight: 600; color: $color-primary; }
.rate-sub { font-size: 24rpx; color: $color-text-sub; }

.rem-stats { display: flex; justify-content: space-around; padding: 10rpx 0; }
.rem-stat { text-align: center; }
.rn { font-size: 44rpx; font-weight: 600; color: $color-primary; }
.rl { margin-top: 8rpx; font-size: 22rpx; color: $color-text-sub; }
</style>
