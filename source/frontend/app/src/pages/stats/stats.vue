<template>
  <view class="page stats-page">
    <view class="stats-intro"><text>让家庭生活更有条理</text><image class="stats-deco" src="/static/illustrations/stats-hero.png" mode="aspectFit" /></view>
    <view v-if="loading" class="state-line">正在加载统计…</view>
    <view v-else-if="loadError" class="state-line error" @click="refresh">{{ loadError }} · 点击重试</view>
    <template v-if="!loading && !loadError">
    <view class="card category-card">
      <view class="panel-title">物品分类占比</view>
      <view v-if="catStats.length" class="category-chart">
        <view class="donut" :style="{ background: donutBackground }"><view class="donut-hole"><text class="donut-label">总计</text><view><text class="donut-total">{{ categoryTotal }}</text><text class="donut-unit">件</text></view></view></view>
        <view class="legend"><view class="legend-row" v-for="(s, i) in catStats" :key="s.name"><view class="legend-dot" :style="{ background: palette[i % palette.length] }"></view><text class="legend-name">{{ s.name }}</text><text class="legend-count">{{ s.count }}件</text><text class="legend-num">{{ s.percentage }}%</text></view></view>
      </view>
      <empty-state v-else-if="!loading && !loadError" image="/static/illustrations/stats-empty.png" icon="chart" title="暂无物品数据" />
    </view>

    <!-- 购买支出（近6个月） -->
    <view class="card expense-card">
      <view class="panel-title">购买支出（近6个月）</view>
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
    <view class="card completion-card">
      <view class="panel-title">待办完成情况（近7天）</view>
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
    <view class="card reminder-card">
      <view class="panel-title">提醒统计</view>
      <view class="rem-stats" v-if="overview.unread_reminders || overview.expiring_next_7_days">
        <view class="rem-stat">
          <view class="rn">{{ overview.unread_reminders || 0 }}</view>
          <view class="rl">未读提醒</view>
        </view>
        <view class="rem-stat">
          <view class="rn warn-num">{{ overview.expiring_next_7_days || 0 }}</view>
          <view class="rl">临期物品（未来7天）</view>
        </view>
        <view class="rem-stat">
          <view class="rn">{{ overview.item_total || 0 }}</view>
          <view class="rl">物品总数</view>
        </view>
      </view>
      <empty-state v-else icon="bell" title="暂无提醒数据" />
    </view>
    </template>
  </view>
</template>

<script>
import {
  apiStatsOverview, apiStatsItemsCount, apiStatsPurchaseExpense, apiStatsTodoCompletion,
} from "../../api";
import { formatMoney } from "../../utils/format";
import EmptyState from "../../components/empty-state/empty-state.vue";
import AppIcon from "../../components/app-icon/app-icon.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { EmptyState, AppIcon },
  data() {
    return {
      overview: {}, catStats: [], expense: [], expenseTotal: 0,
      completion: [], todoStats: {}, loading: true, loadError: "", requestSeq: 0,
      palette: ["#7d9775", "#b2c19e", "#d6c398", "#c9d5bc", "#e2dbc5", "#98af99"],
    };
  },
  computed: {
    categoryTotal() { return this.catStats.reduce((sum, s) => sum + (Number(s.count) || 0), 0); },
    donutBackground() {
      let offset = 0;
      const stops = this.catStats.map((s, i) => { const start = offset; offset += this.categoryTotal ? (Number(s.count) || 0) / this.categoryTotal * 100 : 0; return `${this.palette[i % this.palette.length]} ${start}% ${offset}%`; });
      return stops.length ? `conic-gradient(${stops.join(',')})` : '#edf1e7';
    },
  },
  onUnload() { this.requestSeq += 1; },
  onShow() {
    if (!ensureUser()) return;
    this.refresh();
  },
  methods: {
    formatMoney,
    async refresh() {
      const seq = ++this.requestSeq; this.loading = true; this.loadError = "";
      try {
        const [overview, cat, expense, completion] = await Promise.all([
          apiStatsOverview(),
          apiStatsItemsCount("category"),
          apiStatsPurchaseExpense(6),
          apiStatsTodoCompletion(7),
        ]);
        if (seq !== this.requestSeq) return;
        if (!overview || !cat || !Array.isArray(cat.list) || !expense || !Array.isArray(expense.list) || !completion || !Array.isArray(completion.list)) {
          throw new Error("统计响应无效");
        }
        this.overview = overview;
        this.catStats = cat.list;
        this.expense = expense.list;
        this.expenseTotal = expense.total;
        this.completion = completion.list;
        this.todoStats = completion;
      } catch (e) { if (seq === this.requestSeq) this.loadError = "统计加载失败"; }
      finally { if (seq === this.requestSeq) this.loading = false; }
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
.stats-intro { position: relative; display: flex; align-items: flex-start; justify-content: space-between; min-height: 76rpx; margin: 0 36rpx 4rpx; padding-top: 10rpx; color: #68736a; font-size: 24rpx; }
.stats-intro > text { position: relative; z-index: 1; }
.stats-intro .stats-deco { width: 300rpx; height: 113rpx; display: block; opacity: .92; flex-shrink: 0; margin: -30rpx -14rpx -10rpx 0; }
.stats-page .card { margin: 0 24rpx 24rpx; padding: 24rpx; background: #ffffff; border: 0; border-radius: 28rpx; }
.stats-page .panel-title { border-left: 7rpx solid #6d8c73; padding-left: 18rpx; font-size: 28rpx; color: #303d34; line-height: 1.1; }
.stats-page .category-chart { gap: 30rpx; padding: 18rpx 12rpx 8rpx; }
.stats-page .donut { width: 228rpx; height: 228rpx; }
.stats-page .donut-hole { background: #ffffff; width: 136rpx; height: 136rpx; }
.stats-page .donut-label { font-size: 22rpx; margin: 0 0 4rpx; color: #8e958f; }
.stats-page .donut-total { font-size: 48rpx; color: #587361; }
.stats-page .donut-unit { font-size: 26rpx; color: #303d34; }
.stats-page .legend-row { margin: 18rpx 0; font-size: 23rpx; gap: 14rpx; }
.stats-page .legend-dot { width: 14rpx; height: 14rpx; border-radius: 50%; }
.stats-page .legend-name { overflow-wrap: anywhere; }
.stats-page .legend-count { width: 58rpx; text-align: right; }
.stats-page .legend-num { width: 58rpx; color: #303d34; text-align: right; }
.stats-page .total-line { margin: 36rpx 0 8rpx; }
.stats-page .total-line .tl-label { font-size: 26rpx; }
.stats-page .total-line .money { font-size: 46rpx; color: #5e7b68; }
.stats-page .chart { height: 232rpx; padding-top: 24rpx; background: none; }
.stats-page .col-bar { width: 48rpx; background: #829e8b; border-radius: 7rpx 7rpx 0 0; }
.stats-page .col-bar.todo { background: #e6cb9d; border-radius: 8rpx; }
.stats-page .col-num { font-size: 22rpx; top: -34rpx; color: #303d34; }
.stats-page .col-label { background: transparent; font-size: 22rpx; color: #8d948e; }
.stats-page .rate-line { margin-top: 36rpx; }
.stats-page .rate-num { font-size: 62rpx; color: #55725f; }
.stats-page .rate-sub { font-size: 23rpx; color: #303d34; }

@import "../../styles/theme.scss";

.stats-page { padding: 20rpx 0 48rpx; background: #f8f7f3; color: #424b3e; }
.card { margin: 0 32rpx 22rpx; padding: 28rpx; border: 1rpx solid #e8ebe1; border-radius: 30rpx; background: #fffefa; box-shadow: 0 8rpx 20rpx #73826712; }
.panel-title { font-size: 28rpx; font-weight: 600; }
.category-chart { display: flex; align-items: center; gap: 32rpx; padding: 24rpx 0 8rpx; }
.donut { width: 238rpx; height: 238rpx; border-radius: 50%; flex-shrink: 0; display: flex; align-items: center; justify-content: center; }
.donut-hole { width: 150rpx; height: 150rpx; border-radius: 50%; background: #fffefa; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.donut-total { font-size: 42rpx; font-weight: 600; color: #607759; }.donut-label { font-size: 20rpx; color: #93998a; margin-top: 4rpx; }
.legend { flex: 1; min-width: 0; }.legend-row { display: flex; align-items: center; gap: 10rpx; margin: 16rpx 0; font-size: 21rpx; }.legend-dot { width: 14rpx; height: 14rpx; border-radius: 4rpx; flex-shrink: 0; }.legend-name { flex: 1; }.legend-num { color: #929989; white-space: nowrap; }
.state-line { padding: 20rpx 32rpx; font-size: 24rpx; color: #919a87; }.error { color: #ba7a66; }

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
.total-line { margin: 16rpx 0 12rpx; }.total-line .tl-label { font-size: 22rpx; color: #969d8f; }.total-line .money { font-size: 34rpx; color: #7b9470; }
.chart { height: 232rpx; padding: 28rpx 0 0; background: repeating-linear-gradient(to top, transparent 0, transparent 63rpx, #f0f1e9 64rpx, transparent 65rpx); }.col-bar { background: linear-gradient(#9fb591, #78966e); border-radius: 8rpx 8rpx 0 0; }.col-bar.todo { background: linear-gradient(#d6c292, #c4a773); }.col-label { color: #979e8f; background: #fffefa; }.col-num { color: #8a9380; font-size: 18rpx; top: -28rpx; }
.rate-line { margin-top: 16rpx; margin-bottom: 0; gap: 14rpx; }.rate-num { color: #7b9570; font-size: 42rpx; }.rate-sub { font-size: 21rpx; color: #929988; }.completion-card .chart { height: 232rpx; }.rem-stats { padding: 24rpx 0 8rpx; }.rn { color: #7d9674; font-size: 38rpx; }.rn.warn-num { color: #c3a476; }.rl { color: #959d8d; font-size: 21rpx; }
/* 装饰图标沿用调用尺寸，与页面 rpx 的换算基准一致。 */
.stats-intro :deep(.app-icon) { width: 62rpx !important; height: 62rpx !important; }
</style>
