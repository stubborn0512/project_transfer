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
      <empty-state v-else image="/static/illustrations/stats-empty.png" icon="chart" title="暂无物品数据" />
    </view>

    <!-- 购买支出（近6个月） -->
    <view class="section-title">购买支出（近6个月）</view>
    <view class="card">
      <view class="total-line">
        <text class="tl-label">合计支出</text>
        <text class="money">{{ formatMoney(expenseTotal) }}</text>
      </view>
      <view class="chart" v-if="expense.length">
        <view class="col" v-for="m in expense" :key="m.month">
          <view class="col-bar" :style="{ height: barHeight(m.expense) + 'rpx' }">
            <text class="col-num" v-if="m.expense > 0">{{ m.expense }}</text>
          </view>
          <text class="col-label">{{ m.month.slice(5) }}月</text>
        </view>
      </view>
      <empty-state v-else image="/static/illustrations/stats-expense-empty.png" icon="wallet" title="暂无支出数据" />
    </view>

    <!-- 待办完成情况 -->
    <view class="section-title">待办完成情况（近7天）</view>
    <view class="card">
      <view class="rate-line">
        <view class="rate-num">{{ todoStats.overall_rate || 0 }}<text class="rate-unit">%</text></view>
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
        <view class="rem-stat">
          <view class="rn">{{ overview.unread_reminders || 0 }}</view>
          <view class="rl">未读提醒</view>
        </view>
        <view class="rem-stat">
          <view class="rn warn-num">{{ overview.expiring_soon || 0 }}</view>
          <view class="rl">临期物品</view>
        </view>
        <view class="rem-stat">
          <view class="rn">{{ overview.item_total || 0 }}</view>
          <view class="rl">物品总数</view>
        </view>
      </view>
    </view>
  </view>
</template>

<script>
import {
  apiStatsOverview, apiStatsItemsCount, apiStatsPurchaseExpense, apiStatsTodoCompletion,
} from "../../api";
import { formatMoney } from "../../utils/format";
import EmptyState from "../../components/empty-state/empty-state.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { EmptyState },
  data() {
    return {
      overview: {}, catStats: [], expense: [], expenseTotal: 0,
      completion: [], todoStats: {},
    };
  },
  onShow() {
    if (!ensureUser()) return;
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

.stats-page { padding: 16rpx 0 48rpx; }

/* 分类占比横条 */
.bars { display: flex; flex-direction: column; gap: 24rpx; }
.bar-row { display: flex; align-items: center; gap: 16rpx; }
.bar-name { width: 160rpx; font-size: $fs-sub; flex-shrink: 0; }
.bar-track {
  flex: 1; height: 22rpx; background: $color-primary-bg; border-radius: $radius-full;
  overflow: hidden;
}
.bar-fill {
  height: 100%; background: linear-gradient(90deg, $color-primary-light, $color-primary);
  border-radius: $radius-full; transition: width 0.4s;
}
.bar-num { width: 150rpx; text-align: right; font-size: $fs-caption; color: $color-text-sub; }

/* 支出柱状图 */
.total-line {
  display: flex; align-items: baseline; gap: 16rpx; margin-bottom: 24rpx;
  .tl-label { font-size: $fs-sub; color: $color-text-sub; }
  .money { color: $color-primary; font-size: 40rpx; font-weight: 600; }
}
.chart {
  display: flex; justify-content: space-between; align-items: flex-end;
  height: 300rpx; padding: 10rpx 0;
}
.col { display: flex; flex-direction: column; align-items: center; justify-content: flex-end; flex: 1; }
.col-bar {
  width: 44rpx; background: linear-gradient(180deg, $color-primary-light, $color-primary);
  border-radius: 12rpx 12rpx 4rpx 4rpx;
  position: relative; min-height: 8rpx;
  &.todo { background: linear-gradient(180deg, #DBB87E, $color-warn); }
}
.col-num {
  position: absolute; top: -36rpx; left: 50%; transform: translateX(-50%);
  font-size: 20rpx; color: $color-text-sub; white-space: nowrap;
}
.col-label { margin-top: 12rpx; font-size: 20rpx; color: $color-text-sub; }

/* 完成率 */
.rate-line { display: flex; align-items: baseline; gap: 20rpx; margin-bottom: 24rpx; }
.rate-num { font-size: 60rpx; font-weight: 600; color: $color-primary; line-height: 1;
  .rate-unit { font-size: 28rpx; font-weight: 500; } }
.rate-sub { font-size: $fs-sub; color: $color-text-sub; }

/* 提醒统计 */
.rem-stats { display: flex; padding: 12rpx 0; }
.rem-stat {
  flex: 1; text-align: center;
  & + .rem-stat { border-left: 1rpx solid $color-line; }
}
.rn { font-size: 44rpx; font-weight: 600; color: $color-primary; line-height: 1.1;
  &.warn-num { color: $color-warn; } }
.rl { margin-top: 10rpx; font-size: $fs-caption; color: $color-text-sub; }
</style>
