<template>
  <view class="page sys-page">
    <view class="panel backup-panel">
      <view class="panel-head"><view class="panel-icon db-icon"><image class="db-art" src="/static/illustrations/admin-database-3d.png" mode="aspectFit" /></view><view><view class="panel-title">全库备份</view><view class="panel-desc">备份系统数据，守护家庭生活记录</view></view></view>
      <view class="backup-note"><app-icon name="shield" :size="30" /><text>导出完整数据库备份，格式为 JSON</text></view>
      <button class="btn-primary" @click="onFullBackup" :disabled="backing"><app-icon name="download" :size="32" color="white" /><text>{{ backing ? '备份中…' : '执行全库备份（JSON）' }}</text></button>
      <view v-if="lastBackup" class="result">备份完成：{{ lastBackup.file_name }}（{{ lastBackup.row_counts_text }}）</view>
      <view v-if="backupError" class="load-state error">{{ backupError }}</view>
    </view>
    <view class="panel cleanup-panel">
      <view class="panel-head"><view class="panel-icon warn"><app-icon name="trash" :size="42" color="warn" /></view><view><view class="panel-title">系统清理</view><view class="panel-desc">释放存储空间，保持系统轻盈</view></view></view>
      <view class="warning"><app-icon name="alert" :size="30" color="warn" /><text>清理操作不可逆，请谨慎操作，需二次确认</text></view>
      <view class="field-label">清理对象</view>
      <view class="target-row"><view v-for="t in targets" :key="t.value" class="target" :class="{ active: target === t.value }" @click="!cleaning && (target = t.value)">{{ t.label }}</view></view>
      <view class="days-row"><text class="d-label">清理范围</text><picker class="d-picker" :disabled="cleaning" :range="[30, 60, 90, 180]" :value="dayIndex" @change="e => dayIndex = Number(e.detail.value)"><view class="picker-text">{{ days }} 天前的数据<app-icon name="chevron-right" style="transform: rotate(90deg)" :size="26" color="grey" /></view></picker></view>
      <button class="btn-danger-ghost" @click="onCleanup" :disabled="cleaning"><app-icon name="trash" :size="30" color="warn" /><text>{{ cleaning ? '清理中…' : '执行清理' }}</text></button>
      <view v-if="cleanupResult" class="result">清理完成：共处理 {{ cleanupResult.removed }} 条记录。</view>
      <view v-if="cleanupError" class="load-state error">{{ cleanupError }}</view>
    </view>
    <view class="panel log-panel">
      <view class="panel-head"><view class="panel-icon"><app-icon name="history" :size="42" /></view><view class="panel-title">操作日志 <text class="audit">审计</text></view><view class="refresh-log" @click="loadLogs"><app-icon name="refresh" :size="30" /></view></view>
      <view class="load-state" v-if="logsLoading">正在加载日志…</view>
      <view class="load-state error" v-else-if="logsError" @click="loadLogs">{{ logsError }} · 点击重试</view>
      <view class="log-row" v-for="l in logs" :key="l.id"><view class="log-dot" :class="{ failed: l.result === 'FAILED' }"></view><view class="log-main"><view class="log-action">{{ l.action }}</view><view class="log-time">{{ formatDate(l.created_at, true) }}</view></view><text class="module" :class="{ danger: l.result === 'FAILED' }">{{ l.module }}</text></view>
      <empty-state v-if="!logsLoading && !logsError && !logs.length" image="/static/illustrations/admin-system-logs-empty.png" icon="history" title="暂无日志" />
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
      backing: false, lastBackup: null, backupError: "", cleanupError: "",
      targets: [
        { label: "AI草稿", value: "draft" },
        { label: "操作日志", value: "log" },
        { label: "已删数据", value: "deleted" },
      ],
      target: "draft", dayIndex: 0,
      cleaning: false, cleanupResult: null, logs: [], logsLoading: false, logsError: "",
    };
  },
  computed: { days() { return [30, 60, 90, 180][this.dayIndex]; } },
  onShow() {
    if (!ensureAdmin()) return;
    this.loadLogs();
  },
  methods: {
    formatDate,
    confirmAction(options) {
      return new Promise((resolve, reject) => {
        uni.showModal({ ...options, success: res => resolve(!!res.confirm), fail: reject });
      });
    },
    async onFullBackup() {
      if (this.backing) return;
      this.backing = true;
      this.lastBackup = null;
      this.backupError = "";
      try {
        const data = await apiAdminFullBackup();
        const record = data && data.record;
        if (!record || typeof record.file_name !== "string" || !record.file_name.trim() ||
            !record.row_counts_json || typeof record.row_counts_json !== "object" || Array.isArray(record.row_counts_json)) {
          throw new Error("备份响应无效，请重新执行备份");
        }
        const text = Object.entries(record.row_counts_json).map(([k, v]) => `${k}:${v}`).join(" / ");
        this.lastBackup = { file_name: record.file_name, row_counts_text: text };
        uni.showToast({ title: "备份完成", icon: "success" });
        this.loadLogs();
      } catch (e) {
        this.backupError = (e && e.message) || "备份失败，请重试";
      } finally {
        this.backing = false;
      }
    },
    async onCleanup() {
      if (this.cleaning) return;
      this.cleaning = true;
      this.cleanupResult = null;
      this.cleanupError = "";
      const snapshot = { target: this.target, days: this.days };
      const selected = this.targets.find(t => t.value === snapshot.target);
      try {
        if (!selected || ![30, 60, 90, 180].includes(snapshot.days)) throw new Error("清理范围无效");
        const label = selected.label;
        if (!await this.confirmAction({
          title: "清理确认（不可逆）",
          content: `确定清理「${label}」中 ${snapshot.days} 天前的数据吗？此操作不可恢复。`,
          confirmColor: "#C5655A",
        })) return;
        if (!await this.confirmAction({
          title: "再次确认",
          content: `请再次确认清理「${label}」中 ${snapshot.days} 天前的数据，此操作不可恢复。`,
          confirmColor: "#C5655A",
        })) return;
        const data = await apiAdminCleanup({ ...snapshot, confirm: true });
        if (!data || !Number.isFinite(data.removed)) throw new Error("清理响应无效，请核对操作日志");
        this.cleanupResult = data;
        this.loadLogs();
      } catch (e) {
        this.cleanupError = (e && e.message) || "清理失败，请核对操作日志后重试";
      } finally {
        this.cleaning = false;
      }
    },
    async loadLogs() {
      if (this.logsLoading) return;
      this.logsLoading = true;
      this.logsError = "";
      try {
        const data = await apiAdminLogs({ page: 1, page_size: 30 });
        this.logs = data.list;
      } catch (e) { this.logsError = "日志加载失败"; }
      finally { this.logsLoading = false; }
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";
.sys-page { padding: 32rpx 30rpx 48rpx; background: #f6f5ef; color: #435442; }
.panel { background: #fffefa; border-radius: 30rpx; padding: 30rpx; margin-bottom: 28rpx; box-shadow: 0 7rpx 24rpx rgba(76,83,60,.06); }
.panel-head { display: flex; align-items: center; gap: 18rpx; margin-bottom: 26rpx; }.panel-icon { display: flex; align-items: center; justify-content: center; width: 70rpx; height: 70rpx; background: #e9eedf; border-radius: 22rpx; }.panel-icon.warn { background: #f5ecda; }.panel-icon.db-icon { width: 84rpx; height: 84rpx; background: transparent; }.db-art { width: 84rpx; height: 82rpx; display: block; }.panel-title { font-size: 32rpx; font-weight: 600; }.panel-desc { font-size: 23rpx; color: #939882; margin-top: 8rpx; }
.backup-note { display: flex; align-items: center; gap: 12rpx; padding: 20rpx 22rpx; margin-bottom: 26rpx; border-radius: 18rpx; background: #f1f4e9; font-size: 24rpx; color: #839171; }
.btn-primary,.btn-danger-ghost { display: flex; align-items: center; justify-content: center; gap: 12rpx; height: 84rpx; line-height: 1; padding: 0; border-radius: 24rpx; font-size: 28rpx; box-shadow: none; }
.btn-primary { background: #6c896f; }.btn-danger-ghost { background: #f0e3ca; color: #a98a52; border: none; }
.warning { display: flex; align-items: center; gap: 10rpx; background: #faf3e6; padding: 18rpx 16rpx; border-radius: 18rpx; font-size: 22rpx; color: #b79a65; margin-bottom: 24rpx; }
.field-label { font-size: 25rpx; color: #7d886d; margin-bottom: 16rpx; }.target-row { display: flex; gap: 16rpx; margin-bottom: 26rpx; }.target { flex: 1; text-align: center; padding: 16rpx 0; border-radius: 18rpx; background: #f2f3eb; font-size: 24rpx; color: #8d947e; border: 2rpx solid transparent; }.target.active { color: #6b8060; background: #e8efda; border-color: #c9d5b7; }
.days-row { display: flex; align-items: center; gap: 24rpx; margin-bottom: 26rpx; }.d-label { font-size: 25rpx; color: #7d886d; flex-shrink: 0; }.d-picker { flex: 1; }.picker-text { display: flex; align-items: center; justify-content: space-between; font-size: 24rpx; color: #8e957f; background: #f3f4ec; border-radius: 18rpx; padding: 16rpx 20rpx; }
.result { margin-top: 20rpx; font-size: 23rpx; color: #71885f; background: #eef3e5; border-radius: 16rpx; padding: 18rpx; word-break: break-all; }
.audit { display: inline-block; font-size: 22rpx; font-weight: 400; color: #99a088; margin-left: 12rpx; }.refresh-log { margin-left: auto; }.log-row { display: flex; gap: 16rpx; align-items: center; padding: 22rpx 0; }.log-row + .log-row { border-top: 1rpx solid #edece2; }.log-dot { width: 12rpx; height: 12rpx; background: #9cab88; border-radius: 50%; }.log-dot.failed { background: #c69b82; }.log-main { flex: 1; min-width: 0; }.log-action { font-size: 25rpx; }.log-time { margin-top: 8rpx; font-size: 21rpx; color: #a0a58e; }.module { font-size: 21rpx; color: #8c9b7a; background: #eef2e6; padding: 6rpx 14rpx; border-radius: 12rpx; }.module.danger { background: #f4ede4; color: #b18c74; }
.load-state { color: #7e8c79; font-size: 25rpx; padding: 20rpx 0; }.error { color: #b87761; }
@media (min-width: 600px) { .sys-page { max-width: 1000px; margin: auto; } }
</style>
