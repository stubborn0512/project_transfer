<template>
  <view class="page backup-page">
    <view class="hero-banner">
      <view class="hb-copy"><view class="hb-title">数据备份恢复</view>
      <view class="hb-sub">导出 JSON 归档、导入预检、冲突可控</view></view>
      <image class="hb-art" src="/static/illustrations/backup-hero.png" mode="aspectFit" />
    </view>
    <!-- 导出 -->
    <view class="card export-card">
      <view class="panel-title"><view class="panel-icon"><app-icon name="download" :size="34" color="white" /></view><text>数据导出（JSON）</text></view>
      <view class="panel-desc">选择需要备份的数据类型，生成 JSON 备份文件。</view>
      <view class="scope-row">
        <view v-for="s in scopes" :key="s.value" class="scope"
              :class="{ active: scope === s.value }" @click="scope = s.value">
          {{ s.label }}
        </view>
      </view>
      <button class="btn-primary" @click="onExport" :disabled="exporting || downloading">
        {{ exporting ? "导出中…" : "生成备份文件" }}
      </button>
      <view v-if="lastExport" class="export-result">
        <view>文件已生成：{{ lastRecord.file_name }}（{{ lastRecord.row_counts_text }}）</view>
        <button class="btn-ghost download-action" @click="downloadBackup" :disabled="downloading || exporting || downloadAttempted || !lastExport.download_token">{{ downloading ? '下载中…' : '下载备份' }}</button>
        <view class="download-note">下载凭据10分钟内有效且仅能使用一次；请求失败或过期请重新生成，生成不代表已下载。</view>
        <view v-if="downloadStatus" class="download-note">{{ downloadStatus }}</view>
        <!-- #ifdef MP-WEIXIN -->
        <button v-if="localBackupPath" class="btn-ghost download-action" @click="shareBackup" :disabled="sharing || downloading">{{ sharing ? '分享中…' : '分享 JSON 备份' }}</button>
        <!-- #endif -->
      </view>
    </view>

    <!-- 导入 -->
    <view class="card import-card">
      <view class="panel-title"><view class="panel-icon"><app-icon name="upload" :size="34" color="white" /></view><text>数据导入（预览 → 确认，默认跳过冲突）</text></view>
      <view class="panel-desc">选择已有的备份文件，进行预检并确认后恢复数据。</view>
      <view class="upload-zone" :class="{ busy: previewing || importing || confirming }" role="button" tabindex="0" aria-label="选择备份文件并预检" @click="chooseImport">
        <image class="folder-art" src="/static/illustrations/backup-import-folder.png" mode="aspectFit" />
        <text class="upload-label">{{ previewing ? '预检中…' : '选择备份文件并预检' }}</text>
      </view>
      <view class="import-note">
        <view class="note-row"><app-icon name="shield" :size="26" color="grey" /><text>导入前将先进行预检，帮助您了解数据内容和可能的冲突。</text></view>
        <view class="note-tip">仅支持本系统导出的 JSON 备份文件；确认恢复前不会写入任何数据。</view>
      </view>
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
        <button class="btn-primary" @click="onApply" :disabled="importing || confirming || previewing">
          {{ importing ? "导入中…" : "确认导入" }}
        </button>
        <view class="p-note" v-if="strategy === 'overwrite'">
          覆盖将替换同 ID 记录的数据，请谨慎操作。
        </view>
      </view>
    </view>

    <view v-if="actionError" class="action-error">{{ actionError }}</view>
    <view class="safe-note"><app-icon name="shield" :size="28" /><text>备份数据仅用于您的家庭空间，请妥善保管备份文件</text></view>
    <view v-if="importResult" class="card result">
      <view class="r-title">导入完成</view>
      <view class="r-row">导入：物品 {{ importResult.imported.items }} · 待办 {{ importResult.imported.todos }}</view>
      <view class="r-row">跳过：物品 {{ importResult.skipped.items }} · 待办 {{ importResult.skipped.todos }}</view>
    </view>
  </view>
</template>

<script>
import { apiBackupExport, apiBackupPreview, apiBackupApply } from "../../api";
import AppIcon from "../../components/app-icon/app-icon.vue";
import { ensureUser } from "../../utils/auth";
import config from "../../config";

export default {
  components: { AppIcon },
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
      previewing: false, confirming: false, actionError: "",
      downloading: false, downloadAttempted: false, downloadStatus: "",
      localBackupPath: "", sharing: false,
    };
  },
  onShow() {
    if (!ensureUser()) return;
  },
  onUnload() {
    this._unloaded = true;
    if (this._applyConfirmCancel) this._applyConfirmCancel();
    if (this._filePickerCancel) this._filePickerCancel();
    if (this._downloadAbort) this._downloadAbort();
    // #ifdef H5
    if (this._downloadObjectUrl) URL.revokeObjectURL(this._downloadObjectUrl);
    if (this._downloadRevokeTimer) clearTimeout(this._downloadRevokeTimer);
    // #endif
  },
  methods: {
    async onExport() {
      if (this.exporting || this.downloading) return;
      this.exporting = true; this.actionError = ""; this.lastExport = null; this.lastRecord = null;
      this.downloadAttempted = false; this.downloadStatus = ""; this.localBackupPath = "";
      try {
        const data = await apiBackupExport(this.scope);
        if (this._unloaded) return;
        if (!data || !data.record || !data.record.file_name || !data.download_token) throw new Error("备份响应缺少有效记录或下载凭据");
        const counts = data.row_counts || {};
        const items = counts.items ?? 0;
        const todos = counts.todos ?? 0;
        const history = counts.history ?? 0;
        this.lastRecord = {
          file_name: data.record.file_name,
          row_counts_text: `物品${items}/待办${todos}/历史${history}`,
        };
        this.lastExport = data;
        uni.showToast({ title: "导出成功，文件已生成", icon: "success" });
      } catch (e) {
        this.actionError = "备份导出失败，请重试";
      } finally {
        this.exporting = false;
      }
    },
    async downloadBackup() {
      if (this.downloading || this.exporting || this.downloadAttempted || !this.lastExport || !this.lastExport.download_token) return;
      this.downloading = true; this.actionError = "";
      const url = `${config.BASE_URL}/backup/download/${encodeURIComponent(this.lastExport.download_token)}`;
      const fileName = this.lastRecord.file_name.replace(/[\\/:*?"<>|]/g, "_");
      try {
        // #ifdef H5
        this.downloadAttempted = true;
        const controller = new AbortController();
        this._downloadAbort = () => controller.abort();
        const timer = setTimeout(() => controller.abort(), 30000);
        let blob;
        try {
          const res = await fetch(url, { signal: controller.signal });
          if (!res.ok) throw new Error("下载凭据已过期或已使用");
          blob = await res.blob();
          if (!blob.size) throw new Error("备份文件为空");
        } finally { clearTimeout(timer); this._downloadAbort = null; }
        if (this._unloaded) return;
        if (this._downloadObjectUrl) URL.revokeObjectURL(this._downloadObjectUrl);
        this._downloadObjectUrl = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = this._downloadObjectUrl; anchor.download = fileName;
        document.body.appendChild(anchor);
        try { anchor.click(); } finally { anchor.remove(); }
        const objectUrl = this._downloadObjectUrl;
        this._downloadRevokeTimer = setTimeout(() => {
          URL.revokeObjectURL(objectUrl);
          if (this._downloadObjectUrl === objectUrl) this._downloadObjectUrl = null;
        }, 1000);
        this.downloadStatus = "已交给浏览器下载，请检查下载列表；网页无法确认文件最终保存。";
        return;
        // #endif
        // #ifdef MP-WEIXIN
        this.downloadAttempted = true;
        const result = await new Promise((resolve, reject) => {
          const task = uni.downloadFile({ url, timeout: 30000, success: resolve, fail: reject });
          this._downloadAbort = () => task.abort();
        });
        this._downloadAbort = null;
        if (this._unloaded) return;
        if (result.statusCode !== 200 || !result.tempFilePath) throw new Error("下载凭据已过期或已使用");
        this.localBackupPath = result.tempFilePath;
        const savedPath = `${wx.env.USER_DATA_PATH}/${Date.now()}-${fileName}`;
        try {
          await new Promise((resolve, reject) => uni.getFileSystemManager().copyFile({ srcPath: result.tempFilePath, destPath: savedPath, success: resolve, fail: reject }));
          if (this._unloaded) return;
          this.localBackupPath = savedPath;
          this.downloadStatus = "JSON 已保存至小程序本地，可点击分享备份；清理小程序数据会删除本地文件。";
        } catch (e) {
          this.downloadStatus = "文件已下载，但本地持久保存失败；请立即分享临时文件，离开后可能失效。";
        }
        return;
        // #endif
        this.actionError = "当前平台不支持备份下载，请使用H5或微信小程序。";
      } catch (e) {
        if (!this._unloaded) this.actionError = "下载未完成，凭据可能已消耗或过期，请重新生成备份后下载。";
      } finally { this.downloading = false; this._downloadAbort = null; }
    },
    async shareBackup() {
      // #ifdef MP-WEIXIN
      if (this.sharing || this.downloading || !this.localBackupPath) return;
      if (typeof wx.shareFileMessage !== "function") { this.actionError = "当前微信版本不支持文件分享，请升级微信。"; return; }
      this.sharing = true; this.actionError = "";
      try {
        await new Promise((resolve, reject) => wx.shareFileMessage({ filePath: this.localBackupPath, fileName: this.lastRecord.file_name, success: resolve, fail: reject }));
      } catch (e) { if (!this._unloaded) this.actionError = "分享取消或失败，可重新分享已下载的本地文件。"; }
      finally { this.sharing = false; }
      // #endif
    },
    async previewFile(file) {
      this.preview = null;
      try {
        const data = await apiBackupPreview(file);
        if (this._unloaded) return;
        if (!data || !data.summary || !data.conflicts || !data.upload_token) throw new Error("无效预检响应");
        this.preview = data; this.importResult = null;
      } catch (e) { if (!this._unloaded) this.actionError = "备份预检失败，请重新选择文件"; }
      finally { this.previewing = false; }
    },
    chooseImport() {
      if (this.previewing || this.importing || this.confirming) return;
      this.previewing = true; this.actionError = "";
      try {
        // #ifdef H5
        this.chooseBrowserFile();
        return;
        // #endif
        // #ifdef MP-WEIXIN
        uni.chooseMessageFile({
          count: 1, type: "file", extension: ["json"],
          success: (res) => {
            const file = res.tempFiles && res.tempFiles[0];
            if (!file) { this.previewing = false; return; }
            if (!/\.json$/i.test(file.name || "")) { this.previewing = false; this.actionError = "请选择 JSON 备份文件"; return; }
            this.previewFile(file.path);
          },
          fail: () => { this.previewing = false; },
        });
        return;
        // #endif
        this.previewing = false; this.actionError = "当前平台不支持选择文件，请使用H5或微信小程序。";
      } catch (e) {
        if (this._filePickerCancel) this._filePickerCancel();
        this.previewing = false; this.actionError = "当前平台无法选择文件，请重试";
      }
    },
    chooseBrowserFile() {
      // #ifdef H5
      const input = document.createElement("input");
      input.type = "file"; input.accept = ".json,application/json";
      input.style.display = "none";
      let settled = false; let focusTimer;
      const cleanup = () => {
        clearTimeout(focusTimer); window.removeEventListener("focus", onFocus);
        input.remove(); this._filePickerCancel = null;
      };
      const cancel = () => { if (settled) return; settled = true; cleanup(); this.previewing = false; };
      const onFocus = () => { focusTimer = setTimeout(() => { if (!input.files || !input.files.length) cancel(); }, 500); };
      input.oncancel = cancel;
      input.onchange = () => {
        if (settled) return;
        const file = input.files && input.files[0];
        settled = true; cleanup();
        if (!file) { this.previewing = false; return; }
        if (!/\.json$/i.test(file.name)) { this.previewing = false; this.actionError = "请选择 JSON 备份文件"; return; }
        this.previewFile(file);
      };
      this._filePickerCancel = cancel;
      window.addEventListener("focus", onFocus);
      document.body.appendChild(input); input.click();
      // #endif
    },
    async onApply() {
      if (this._unloaded || !this.preview || !this.preview.upload_token || this.importing || this.confirming || this.previewing) return;
      const uploadToken = this.preview.upload_token; const strategy = this.strategy;
      this.confirming = true; this.actionError = ""; this.importResult = null;
      let applying = false;
      try {
        if (!["skip", "overwrite"].includes(strategy)) throw new Error("无效冲突策略");
        const result = await new Promise((resolve, reject) => {
          this._applyConfirmCancel = () => resolve({ confirm: false });
          // Promise执行器捕获showModal同步异常，异步失败也进入同一finally。
          uni.showModal({
            title: "确认导入",
            content: strategy === "overwrite"
              ? "覆盖模式将替换同 ID 记录，确定继续？"
              : "将导入备份文件中的数据（冲突跳过），确定继续？",
            success: resolve,
            fail: reject,
          });
        });
        if (this._unloaded || !result || !result.confirm) return;
        // 先获得请求锁再释放确认锁，确认回调到API之间始终不可重入。
        this.importing = true;
        this.confirming = false;
        applying = true;
        const data = await apiBackupApply({
          upload_token: uploadToken,
          confirm: true,
          conflict_strategy: strategy,
          overwrite_confirmed: strategy === "overwrite",
        });
        if (this._unloaded) return;
        const validCounts = (counts) => counts && typeof counts === "object" && !Array.isArray(counts)
          && ["items", "todos"].every((key) => Number.isInteger(counts[key]) && counts[key] >= 0);
        if (!data || !validCounts(data.imported) || !validCounts(data.skipped)) throw new Error("无效导入结果");
        this.importResult = data;
        this.preview = null;
        uni.showToast({ title: "导入完成", icon: "success" });
      } catch (e) {
        // 恢复请求发出后不能确定是否落库，废弃当前预检凭据以阻止直接重放。
        if (applying) this.preview = null;
        if (!this._unloaded) this.actionError = applying
          ? "导入结果未能确认，请核实数据后重新预检，不要直接重复恢复"
          : "确认窗口打开失败或已取消，请重试";
      } finally {
        this._applyConfirmCancel = null;
        this.confirming = false;
        this.importing = false;
      }
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.backup-page { padding: 20rpx 0 64rpx; background: #f8f7f3; }
.hero-banner { position: relative; display: flex; align-items: center; margin: 0 32rpx 28rpx; min-height: 210rpx; padding: 30rpx; border-radius: 30rpx; background: #f7f6f1; border: 1rpx solid #edf0e8; overflow: hidden; box-sizing: border-box; }
.hb-copy { position: relative; z-index: 1; width: 62%; }.hb-art { position: absolute; width: 240rpx; height: 238rpx; right: -16rpx; top: -12rpx; }
.card { padding: 30rpx; border: 1rpx solid #e9eae2; background: #fffefa; border-radius: 30rpx; box-shadow: 0 8rpx 20rpx #7c896712; }
.panel-title { display: flex; align-items: center; gap: 14rpx; font-size: 29rpx; font-weight: 600; color: #4c5945; }.panel-desc { color: #919888; font-size: 23rpx; margin: 16rpx 0 24rpx; }
.panel-icon { width: 64rpx; height: 64rpx; border-radius: 50%; background: #7f9a7c; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.panel-icon :deep(.app-icon) { width: 34rpx !important; height: 34rpx !important; }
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
.download-action { margin-top: 16rpx; }.download-note { margin-top: 12rpx; color: #849178; font-size: 21rpx; line-height: 1.7; }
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
.hb-title { font-size: 29rpx; line-height: 1.5; }.hb-sub { max-width: 100%; font-size: 21rpx; color: #849178; }
.scope-row { gap: 12rpx; margin-bottom: 24rpx; }.scope { border-radius: 20rpx; background: #fbfaf5; border: 1rpx solid #e8ebdf; color: #909a88; padding: 17rpx 0; font-size: 24rpx; }.scope.active { color: #fff; background: $color-primary; border-color: $color-primary; font-weight: 500; }
.btn-primary { background: #819b70; border-radius: 22rpx; box-shadow: 0 6rpx 14rpx #71886222; font-size: 27rpx; padding: 25rpx 0; }.btn-ghost { border: 1rpx solid #d4dfc8; background: #f7f9f1; box-shadow: none; border-radius: 22rpx; font-size: 25rpx; padding: 24rpx 0; color: #809271; }
/* 参考第二次效果图：大虚线文件选择区 + 文件夹放大镜插画；点击仍走原 chooseImport 文件选择/预检流程。 */
.upload-zone { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8rpx; min-height: 220rpx; padding: 22rpx 20rpx; box-sizing: border-box; border: 2rpx dashed #c9d4c3; border-radius: 24rpx; background: #fcfbf7; color: #5f7f66; font-size: 27rpx; font-weight: 500; }
.upload-zone.busy { opacity: .6; pointer-events: none; }
.folder-art { width: 156rpx; height: 122rpx; display: block; }
.upload-label { line-height: 1.4; letter-spacing: 1rpx; }
.folder-art + .upload-label { margin-top: 2rpx; }
.import-note { border-top: 1rpx solid #eff0e7; margin-top: 24rpx; padding-top: 18rpx; color: #959d8b; font-size: 21rpx; line-height: 1.75; }
.note-row { display: flex; align-items: flex-start; gap: 10rpx; }
.note-row :deep(.app-icon) { width: 26rpx !important; height: 26rpx !important; margin-top: 4rpx; flex: 0 0 26rpx; }
.note-tip { padding-left: 36rpx; font-size: 20rpx; color: #a2a997; }
.safe-note { display: flex; align-items: flex-start; gap: 12rpx; margin: 24rpx 42rpx; color: #949d89; font-size: 21rpx; line-height: 1.7; }.action-error { margin: 20rpx 32rpx; color: #ba7968; font-size: 24rpx; }
/* 仅约束本页标题、选择文件和提示图标，不改变备份业务流程。 */
.panel-title :deep(.app-icon) { width: 34rpx !important; height: 34rpx !important; }
.safe-note :deep(.app-icon) { width: 28rpx !important; height: 28rpx !important; }
</style>
