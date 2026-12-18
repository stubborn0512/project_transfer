<template>
  <view class="page sys-page">
    <!-- 全库备份 -->
    <view class="section-title">全库备份</view>
    <view class="card">
      <button class="btn-primary" @click="onFullBackup" :disabled="backing">
        {{ backing ? "备份中…" : "执行全库备份（JSON）" }}
      </button>
      <view v-if="lastBackup" class="result">
        备份完成：{{ lastBackup.file_name }}（{{ lastBackup.row_counts_text }}），10 分钟内有效下载链接已生成。
      </view>
    </view>

    <!-- 系统清理 -->
    <view class="section-title">系统清理（不可逆，需二次确认）</view>
    <view class="card">
      <view class="target-row">
        <view v-for="t in targets" :key="t.value" class="target"
              :class="{ active: target === t.value }" @click="target = t.value">
          {{ t.label }}
        </view>
      </view>
      <view class="days-row">
        <text class="d-label">清理范围：</text>
        <picker class="d-picker" :range="[30, 60, 90, 180]" :value="dayIndex" @change="e => dayIndex = Number(e.detail.value)">
          <view class="picker-text">{{ days }} 天前
            <app-icon name="chevron-right" :size="26" color="grey" />
          </view>
        </picker>
      </view>
      <button class="btn-danger-ghost" @click="onCleanup" :disabled="cleaning">
        {{ cleaning ? "清理中…" : "执行清理" }}
      </button>
      <view v-if="cleanupResult" class="result">清理完成：共处理 {{ cleanupResult.removed }} 条记录。</view>
    </view>

    <!-- 操作日志 -->
    <view class="section-title">操作日志（审计）</view>
    <view class="card">
      <view class="log-row" v-for="l in logs" :key="l.id">
        <text class="tag" :class="{ danger: l.result === 'FAILED' }">{{ l.module }}</text>
        <view class="log-main">
          <view class="log-action">{{ l.action }}</view>
          <view class="log-time">{{ formatDate(l.created_at, true) }}</view>
        </view>
      </view>
      <empty-state v-if="!logs.length" image="/static/illustrations/admin-system-logs-empty.png" icon="history" title="暂无日志" />
    </view>
  </view>
</template>

<script>
import { apiAdminFullBackup, apiAdminCleanup, apiAdminLogs } from "../../api";
import { formatDate } from "../../utils/format";
import { ensureAdmin } from "../../utils/auth";
import AppIcon from "../../components/app-icon/app-icon.vue";
import EmptyState from "../../components/empty-state/empty-state.vue";

export default {
  components: { AppIcon, EmptyState },
  data() {
    return {
      backing: false, lastBackup: null,
      targets: [
        { label: "AI草稿", value: "draft" },
        { label: "操作日志", value: "log" },
        { label: "已删数据", value: "deleted" },
      ],
      target: "draft", dayIndex: 0, days: 30,
      cleaning: false, cleanupResult: null, logs: [],
    };
  },
  onShow() {
    if (!ensureAdmin()) return;
    this.loadLogs();
  },
  methods: {
    formatDate,
    async onFullBackup() {
      this.backing = true;
      try {
        const data = await apiAdminFullBackup();
        const rc = data.record.row_counts_json || {};
        const text = Object.entries(rc).map(([k, v]) => `${k}:${v}`).join(" / ");
        this.lastBackup = { file_name: data.record.file_name, row_counts_text: text };
        uni.showToast({ title: "备份完成", icon: "success" });
        this.loadLogs();
      } catch (e) {
      } finally {
        this.backing = false;
      }
    },
    onCleanup() {
      const label = this.targets.find((t) => t.value === this.target).label;
      uni.showModal({
        title: "清理确认（不可逆）",
        content: `确定清理「${label}」中 ${this.days} 天前的数据吗？此操作不可恢复。`,
        confirmColor: "#C5655A",
        success: async (res) => {
          if (!res.confirm) return;
          // 二次确认
          uni.showModal({
            title: "再次确认",
            content: "请再次确认执行清理操作。",
            confirmColor: "#C5655A",
            success: async (res2) => {
              if (!res2.confirm) return;
              this.cleaning = true;
              try {
                const data = await apiAdminCleanup({
                  target: this.target, days: this.days, confirm: true,
                });
                this.cleanupResult = data;
                this.loadLogs();
              } catch (e) {
              } finally {
                this.cleaning = false;
              }
            },
          });
        },
      });
    },
    async loadLogs() {
      try {
        const data = await apiAdminLogs({ page: 1, page_size: 30 });
        this.logs = data.list;
      } catch (e) {}
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.sys-page { padding: 16rpx 0 48rpx; }
.target-row { display: flex; gap: 16rpx; margin-bottom: 28rpx; }
.target {
  flex: 1; text-align: center; padding: 18rpx 0; background: $color-bg;
  border: 1rpx solid $color-line; border-radius: $radius;
  font-size: $fs-sub; color: $color-text-sub;
  transition: all 0.2s;
  &.active {
    background: $color-primary; color: #fff; border-color: $color-primary;
    font-weight: 500;
  }
}
.days-row { display: flex; align-items: center; margin-bottom: 28rpx; }
.d-label { font-size: $fs-sub; color: $color-text-sub; margin-right: 16rpx; flex-shrink: 0; }
.d-picker { flex: 1; }
.picker-text {
  display: flex; align-items: center; justify-content: space-between;
  font-size: $fs-body; color: $color-text;
  background: $color-bg; border-radius: $radius; padding: 18rpx 24rpx;
}
.result {
  margin-top: 22rpx; font-size: $fs-caption; color: $color-primary;
  background: $color-primary-bg; border-radius: $radius-sm; padding: 16rpx 20rpx;
}
.log-row {
  display: flex; gap: 16rpx; align-items: center; padding: 18rpx 0;
  & + .log-row { border-top: 1rpx solid $color-line; }
}
.log-main { flex: 1; min-width: 0; }
.log-action { font-size: $fs-sub; }
.log-time { margin-top: 6rpx; font-size: 20rpx; color: $color-text-sub; }
</style>
