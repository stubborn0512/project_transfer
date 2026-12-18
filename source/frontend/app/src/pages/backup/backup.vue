<template>
  <view class="page backup-page">
    <view class="hero-banner">
      <view class="hb-title">数据备份恢复</view>
      <view class="hb-sub">导出 JSON 归档 · 导入预检 · 冲突可控</view>
    </view>
    <!-- 导出 -->
    <view class="section-title">数据导出（JSON）</view>
    <view class="card">
      <view class="scope-row">
        <view v-for="s in scopes" :key="s.value" class="scope"
              :class="{ active: scope === s.value }" @click="scope = s.value">
          {{ s.label }}
        </view>
      </view>
      <button class="btn-primary" @click="onExport" :disabled="exporting">
        {{ exporting ? "导出中…" : "生成备份文件" }}
      </button>
      <view v-if="lastExport" class="export-result">
        导出成功：{{ lastExport.file_name }}（{{ lastRecord.row_counts_text }}）
      </view>
    </view>

    <!-- 导入 -->
    <view class="section-title">数据导入（预览 → 确认，默认跳过冲突）</view>
    <view class="card">
      <button class="btn-ghost" @click="chooseImport">选择备份文件并预检</button>
      <view v-if="preview" class="preview">
        <view class="p-row">文件包含：物品 {{ preview.summary.items }} · 待办 {{ preview.summary.todos }} · 历史 {{ preview.summary.history }}</view>
        <view class="p-row" :class="{ warn: preview.conflicts.total > 0 }">
          冲突记录：{{ preview.conflicts.total }} 条（同ID已存在）
        </view>
        <view class="p-row strategy">
          冲突策略：
          <text :class="{ active: strategy === 'skip' }" @click="strategy = 'skip'">跳过（默认）</text>
          <text :class="{ active: strategy === 'overwrite' }" @click="strategy = 'overwrite'">覆盖</text>
        </view>
        <button class="btn-primary" @click="onApply" :disabled="importing">
          {{ importing ? "导入中…" : "确认导入" }}
        </button>
        <view class="p-note" v-if="strategy === 'overwrite'">
          覆盖将替换同 ID 记录的数据，请谨慎操作。
        </view>
      </view>
    </view>

    <view v-if="importResult" class="card result">
      <view class="r-title">导入完成</view>
      <view class="r-row">导入：物品 {{ importResult.imported.items }} · 待办 {{ importResult.imported.todos }}</view>
      <view class="r-row">跳过：物品 {{ importResult.skipped.items }} · 待办 {{ importResult.skipped.todos }}</view>
    </view>
  </view>
</template>

<script>
import { apiBackupExport, apiBackupPreview, apiBackupApply } from "../../api";
import config from "../../config";
import { ensureUser } from "../../utils/auth";

export default {
  data() {
    return {
      scopes: [
        { label: "全部", value: "all" },
        { label: "仅物品", value: "items" },
        { label: "仅待办", value: "todos" },
        { label: "仅历史", value: "history" },
      ],
      scope: "all", exporting: false, lastExport: null, lastRecord: null,
      preview: null, strategy: "skip", importing: false, importResult: null,
    };
  },
  onShow() {
    if (!ensureUser()) return;
  },
  methods: {
    async onExport() {
      this.exporting = true;
      try {
        const data = await apiBackupExport(this.scope);
        this.lastExport = data;
        const counts = data.row_counts || {};
        const items = counts.items ?? 0;
        const todos = counts.todos ?? 0;
        const history = counts.history ?? 0;
        this.lastRecord = {
          file_name: data.record.file_name,
          row_counts_text: `物品${items}/待办${todos}/历史${history}`,
        };
        uni.showToast({ title: "导出成功，文件已生成", icon: "success" });
      } catch (e) {
      } finally {
        this.exporting = false;
      }
    },
    chooseImport() {
      uni.chooseMessageFile({
        count: 1,
        extension: [".json", "json"],
        success: async (res) => {
          const file = res.tempFiles[0];
          if (!file) return;
          try {
            const data = await apiBackupPreview(file.path);
            this.preview = data;
            this.importResult = null;
          } catch (e) {}
        },
        fail: () => {
          // H5 端 fallback：使用 input[type=file] 不可用时提示
          uni.showToast({ title: "请选择 JSON 备份文件", icon: "none" });
        },
      });
    },
    async onApply() {
      uni.showModal({
        title: "确认导入",
        content: this.strategy === "overwrite"
          ? "覆盖模式将替换同 ID 记录，确定继续？"
          : "将导入备份文件中的数据（冲突跳过），确定继续？",
        success: async (res) => {
          if (!res.confirm) return;
          this.importing = true;
          try {
            const data = await apiBackupApply({
              upload_token: this.preview.upload_token,
              confirm: true,
              conflict_strategy: this.strategy,
              overwrite_confirmed: this.strategy === "overwrite",
            });
            this.importResult = data;
            this.preview = null;
            uni.showToast({ title: "导入完成", icon: "success" });
          } catch (e) {
          } finally {
            this.importing = false;
          }
        },
      });
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.backup-page { padding: 16rpx 0 48rpx; }
.hero-banner { margin: 0 $pad $gap; padding: 38rpx 30rpx; border-radius: $radius-lg; background-color: $color-bg; background-image: url("/static/illustrations/backup-hero.png"); background-size: cover; background-position: right center; box-shadow: $shadow-card; }
.hb-title { font-size: $fs-title; font-weight: 600; color: $color-text; }
.hb-sub { margin-top: 8rpx; font-size: $fs-caption; color: $color-text-sub; max-width: 60%; }
.scope-row { display: flex; gap: 16rpx; margin-bottom: 28rpx; }
.scope {
  flex: 1; text-align: center; padding: 18rpx 0; background: $color-bg;
  border: 1rpx solid $color-line; border-radius: $radius;
  font-size: $fs-sub; color: $color-text-sub;
  transition: all 0.2s;
  &.active {
    background: $color-primary; color: #fff; border-color: $color-primary;
    font-weight: 500;
  }
}
.export-result {
  margin-top: 22rpx; font-size: $fs-caption; color: $color-primary;
  background: $color-primary-bg; border-radius: $radius-sm; padding: 16rpx 20rpx;
}
.preview { margin-top: 28rpx; }
.p-row {
  font-size: $fs-sub; color: $color-text-sub; padding: 10rpx 0;
  &.warn { color: $color-warn; font-weight: 500; }
}
.strategy {
  text {
    margin-right: 24rpx; color: $color-text-sub;
    &.active { color: $color-primary; font-weight: 600; }
  }
}
.p-note {
  margin-top: 18rpx; font-size: $fs-caption; color: $color-danger;
  background: $color-danger-bg; border-radius: $radius-sm; padding: 14rpx 20rpx;
}
.result {
  .r-title { font-size: $fs-subtitle; font-weight: 600; margin-bottom: 14rpx; }
  .r-row { font-size: $fs-sub; color: $color-text-sub; padding: 6rpx 0; }
}
</style>
