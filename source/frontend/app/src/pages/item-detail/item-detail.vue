<template>
  <view class="page detail" v-if="item">
    <!-- 图片与基础信息 -->
    <view class="card head-card">
      <image v-if="itemImage" class="big-img" :src="itemImage" mode="aspectFill" @error="imageFailed = true" />
      <image v-else class="big-img" src="/static/illustrations/default-item-cover.png" mode="aspectFit" />
      <view class="head-info"><view class="t-title">{{ item.name }}</view>
      <view class="tags">
        <text class="tag" v-if="item.category_name">{{ item.category_name }}</text>
        <view class="tag status-tag"><view class="status-dot" /><text>{{ statusText[item.status] || item.status }}</text></view>
        <text class="tag warn" v-if="item.is_consumable">耗材<text v-if="item.replacement_cycle_days"> · {{ item.replacement_cycle_days }}天周期</text></text>
      </view></view>
    </view>

    <!-- 基础信息区 -->
    <view class="card info-list">
      <view class="section-title"><app-icon name="list-check" :size="30" color="primary" />基础信息</view>
      <view class="info-row" v-for="row in baseRows" :key="row.label">
        <text class="label">{{ row.label }}</text>
        <text class="value">{{ row.value || "—" }}</text>
      </view>
    </view>

    <!-- 购买信息区 -->
    <view class="card info-list">
      <view class="section-title"><app-icon name="wallet" :size="30" color="primary" />购买信息</view>
      <view class="info-row"><text class="label">购买日期</text><text class="value">{{ item.purchase_date || "—" }}</text></view>
      <view class="info-row"><text class="label">购买渠道</text><text class="value">{{ item.purchase_channel || "—" }}</text></view>
      <view class="info-row"><text class="label">支出金额</text><text class="value">{{ item.purchase_amount !== null ? formatMoney(item.purchase_amount) : "—" }}</text></view>
      <view class="info-row"><text class="label">购买备注</text><text class="value">{{ item.purchase_info || "—" }}</text></view>
    </view>

    <!-- 有效期与保修区 -->
    <view class="card info-list">
      <view class="section-title"><app-icon name="shield" :size="30" color="primary" />有效期与保修</view>
      <view class="info-row"><text class="label">有效期至</text><text class="value" :class="{ danger: isNear(item.expiry_date) }">{{ item.expiry_date || "—" }}</text></view>
      <view class="info-row"><text class="label">保修到期</text><text class="value" :class="{ danger: isNear(item.warranty_end_date) }">{{ item.warranty_end_date || "—" }}</text></view>
      <view class="info-row"><text class="label">上次更换</text><text class="value">{{ item.last_replaced_date || "—" }}</text></view>
      <view class="info-row"><text class="label">下次更换</text><text class="value">{{ item.next_replace_date || "—" }}</text></view>
    </view>

    <!-- 登记维修/更换（P1-4） -->
    <view class="section-title">登记变动</view>
    <view class="card action-card">
      <button class="btn-soft half" :disabled="deleting || eventSaving" @click="showEvent('REPAIR')">登记维修</button>
      <button class="btn-soft half" :disabled="deleting || eventSaving" @click="showEvent('REPLACEMENT')">登记更换</button>
    </view>

    <!-- 最近历史 -->
    <view class="history-heading"><view class="section-title">最近记录</view><text class="history-link" @click="goHistory">全部记录 ›</text></view>
    <view class="card" v-if="recentHistory.length">
      <view class="h-row" v-for="h in recentHistory" :key="h.id" @click="goHistory">
        <text class="tag" :class="recordClass(h.record_type)">{{ recordText[h.record_type] }}</text>
        <view class="h-main">
          <view class="h-title">{{ h.title }}</view>
          <view class="h-time">{{ formatDate(h.occurred_at, true) }}
            <text v-if="h.amount !== null && h.amount !== undefined"> · {{ formatMoney(h.amount) }}</text>
          </view>
        </view>
        <app-icon name="chevron-right" :size="28" color="grey" />
      </view>
    </view>
    <view class="card" v-else>
      <empty-state image="/static/illustrations/history-empty.png" icon="history" title="暂无变动记录" />
    </view>

    <!-- 操作区 -->
    <view class="card op-card">
      <button class="btn-primary half" @click="goEdit">编辑</button>
      <button class="btn-danger-ghost half" :disabled="deleting || eventSaving || eventVisible" @click="onDelete">{{ deleting ? '处理中…' : '删除' }}</button>
    </view>
    <view v-if="actionError" class="action-error">{{ actionError }}</view>
    <prompt-form
      :visible="eventVisible"
      :title="eventType === 'REPAIR' ? '登记维修' : '登记更换'"
      :fields="eventFields"
      @update:visible="onEventVisible"
      @confirm="onEventConfirm"
    />
  </view>
  <!-- 加载失败兜底（物品不存在/已删除） -->
  <view class="page detail detail-error" v-else-if="error">
    <empty-state image="/static/illustrations/item-detail-missing.png" icon="alert" title="暂时无法加载物品" :desc="errorMessage" action-text="重新加载" @action="fetch" />
    <button class="btn-soft" @click="goBack">返回物品列表</button>
  </view>
  <view v-else class="page detail detail-loading">正在加载物品信息…</view>
</template>

<script>
import { apiItem, apiItemEvent, apiDeleteItem } from "../../api";
import { formatDate, formatMoney, ITEM_STATUS_TEXT, RECORD_TYPE_TEXT } from "../../utils/format";
import PromptForm from "../../components/prompt-form/prompt-form.vue";
import AppIcon from "../../components/app-icon/app-icon.vue";
import EmptyState from "../../components/empty-state/empty-state.vue";
import config from "../../config";
import { ensureUser } from "../../utils/auth";

export default {
  components: { PromptForm, AppIcon, EmptyState },
  data() {
    return {
      id: null, item: null, recentHistory: [],
      eventVisible: false, eventType: "REPAIR", eventFields: [],
      statusText: ITEM_STATUS_TEXT, recordText: RECORD_TYPE_TEXT,
      uploadPrefix: config.UPLOAD_PREFIX,
      error: false, errorMessage: '', loading: false, deleting: false, eventSaving: false,
      eventId: null, actionError: '', imageFailed: false, deleted: false,
    };
  },
  computed: {
    itemImage() {
      return this.imageFailed ? '' : this.resolveImage(this.item && this.item.image_url);
    },
    baseRows() {
      const it = this.item || {};
      return [
        { label: "规格型号", value: it.spec_model },
        { label: "存放位置", value: it.location },
        { label: "数量", value: it.quantity !== undefined ? `${it.quantity}${it.unit || ""}` : "" },
        { label: "备注", value: it.remark },
      ];
    },
  },
  onLoad(query) {
    this.id = Number(query && query.id);
  },
  onShow() {
    if (!ensureUser()) return;
    this.fetch();
  },
  onUnload() {
    this._unloaded = true;
    this._fetchSeq = (this._fetchSeq || 0) + 1;
    if (this._deleteConfirmCancel) this._deleteConfirmCancel();
    if (this._backTimer) clearTimeout(this._backTimer);
    this.loading = false;
    this.eventVisible = false;
  },
  methods: {
    formatDate, formatMoney,
    resolveImage(value) {
      if (typeof value !== 'string') return '';
      const url = value.trim();
      if (/^https?:\/\/[^/?#\s\\]+(?:[/?#][^\s\\]*)?$/i.test(url)) return url;
      if (/^\/uploads\/[^\s\\?#]+$/.test(url) && !url.includes('..') && !/%(?:2e|2f|5c)/i.test(url)) {
        return String(this.uploadPrefix || '').replace(/\/$/, '') + url;
      }
      return '';
    },
    isNear(dateStr) {
      if (!dateStr) return false;
      const d = new Date(dateStr);
      const soon = new Date(Date.now() + 7 * 86400000);
      return d < soon;
    },
    recordClass: (t) => (t === "PURCHASE" ? "" : t === "REPAIR" ? "warn" : "danger"),
    async fetch() {
      if (this._unloaded || this.deleted) return;
      const id = this.id;
      const seq = this._fetchSeq = (this._fetchSeq || 0) + 1;
      const current = () => !this._unloaded && !this.deleted && seq === this._fetchSeq && Object.is(id, this.id);
      this.loading = true; this.error = false;
      try {
        if (!Number.isSafeInteger(id) || id <= 0) throw new Error('物品ID无效');
        const data = await apiItem(id);
        if (!current()) return;
        if (!data || typeof data !== 'object' || Array.isArray(data)
          || !Number.isSafeInteger(data.id) || data.id !== id || !Array.isArray(data.recent_history)) {
          throw new Error('物品响应无效');
        }
        this.item = data;
        this.recentHistory = data.recent_history;
        this.imageFailed = false;
        this.error = false;
      } catch (e) {
        if (!current()) return;
        this.item = null;
        this.recentHistory = [];
        this.error = true;
        this.errorMessage = '物品可能已删除，或网络暂时不可用，请重试';
      } finally { if (current()) this.loading = false; }
    },
    goBack() {
      uni.navigateBack();
    },
    goEdit() {
      uni.navigateTo({ url: `/pages/item-form/item-form?id=${this.id}` });
    },
    goHistory() {
      uni.navigateTo({ url: `/pages/history/history?item_id=${this.id}` });
    },
    async onDelete() {
      if (this._unloaded || this.deleted || !this.item || this.deleting || this.eventSaving || this.eventVisible) return;
      const snapshot = { id: this.id, name: this.item.name };
      this.deleting = true;
      this.actionError = '';
      let applying = false;
      try {
        if (!Number.isSafeInteger(snapshot.id) || snapshot.id <= 0) throw new Error('物品ID无效');
        const confirmed = await new Promise((resolve, reject) => {
          this._deleteConfirmCancel = () => resolve(false);
          uni.showModal({
            title: '删除确认', content: `确定删除「${snapshot.name}」吗？`,
            success: res => resolve(!!(res && res.confirm)), fail: reject,
          });
        });
        if (!confirmed || this._unloaded) return;
        applying = true;
        await apiDeleteItem(snapshot.id);
        if (this._unloaded) return;
        this.deleted = true;
        this._fetchSeq = (this._fetchSeq || 0) + 1;
        this.loading = false;
        uni.showToast({ title: '已删除', icon: 'success' });
        this._backTimer = setTimeout(() => {
          this._backTimer = null;
          if (!this._unloaded) uni.navigateBack();
        }, 600);
      } catch (e) {
        if (!this._unloaded) this.actionError = applying ? '删除失败，请重试' : '删除确认失败，请重试';
      } finally {
        this._deleteConfirmCancel = null;
        this.deleting = false;
      }
    },
    showEvent(type) {
      if (this._unloaded || this.deleted || !this.item || this.deleting || this.eventSaving || this.eventVisible) return;
      if (!['REPAIR', 'REPLACEMENT'].includes(type) || !Number.isSafeInteger(this.id) || this.id <= 0) return;
      // H5 不支持 showModal({editable})，改用通用输入弹窗（说明 + 金额）
      this.eventId = this.id;
      this.actionError = '';
      this.eventType = type;
      const isRepair = type === "REPAIR";
      this.eventFields = [
        {
          key: "detail",
          label: isRepair ? "维修说明" : "更换说明",
          type: "textarea",
          placeholder: isRepair ? "如：更换门封条" : "如：整机换新",
        },
        { key: "amount", label: "金额（元，可空）", placeholder: "如：35" },
      ];
      this.eventVisible = true;
    },
    onEventVisible(visible) {
      this.eventVisible = visible;
      if (!visible && !this.eventSaving) this.eventId = null;
    },
    async onEventConfirm(vals) {
      if (this._unloaded || this.deleted || !this.eventVisible || this.eventSaving || this.deleting) return;
      const values = vals && typeof vals === 'object' ? vals : {};
      const rawAmount = values.amount;
      const snapshot = {
        id: this.eventId, type: this.eventType,
        detail: typeof values.detail === 'string' ? values.detail.trim() : '',
        amount: rawAmount == null || (typeof rawAmount === 'string' && !rawAmount.trim()) ? undefined
          : ['string', 'number'].includes(typeof rawAmount) ? Number(rawAmount) : NaN,
      };
      if (!Number.isSafeInteger(snapshot.id) || snapshot.id <= 0 || !['REPAIR', 'REPLACEMENT'].includes(snapshot.type) || !snapshot.detail) {
        this.actionError = '请重新打开登记窗口并填写说明';
        this.onEventVisible(false);
        return;
      }
      if (snapshot.amount !== undefined && (!Number.isFinite(snapshot.amount) || snapshot.amount < 0)) {
        this.actionError = '金额格式不正确，请重新登记';
        this.onEventVisible(false);
        return;
      }
      this.eventSaving = true;
      this.actionError = '';
      try {
        await apiItemEvent(snapshot.id, { type: snapshot.type, detail: snapshot.detail, amount: snapshot.amount });
        if (this._unloaded) return;
        this.eventVisible = false;
        uni.showToast({ title: '登记成功', icon: 'success' });
        await this.fetch();
      } catch (e) { if (!this._unloaded) this.actionError = '登记失败，请重试'; }
      finally { this.eventSaving = false; this.eventVisible = false; this.eventId = null; }
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.detail { padding: 16rpx 0 48rpx; }
.detail-error { padding-top: 200rpx; }
.head-card { padding-bottom: 30rpx; }
.big-img {
  width: 100%; height: 360rpx; border-radius: $radius; margin-bottom: 26rpx;
  background: $color-primary-bg;
}
.img-fallback {
  display: flex; align-items: center; justify-content: center;
}
.t-title { font-size: 40rpx; font-weight: 600; line-height: 1.3; }
.tags { margin-top: 18rpx; display: flex; gap: 12rpx; flex-wrap: wrap; }

.info-row {
  display: flex; justify-content: space-between; padding: 18rpx 0;
  & + .info-row { border-top: 1rpx solid $color-line; }
  .label { color: $color-text-sub; font-size: $fs-sub; flex-shrink: 0; }
  .value { font-size: $fs-sub; color: $color-text; text-align: right;
    &.danger { color: $color-danger; font-weight: 600; } }
}
.action-card { display: flex; gap: 20rpx; }
.half { flex: 1; font-size: $fs-sub; width: auto; }
.h-row {
  display: flex; gap: 16rpx; align-items: center; padding: 18rpx 0;
  & + .h-row { border-top: 1rpx solid $color-line; }
}
.h-main { flex: 1; min-width: 0; }
.h-title { font-size: $fs-sub; font-weight: 500; }
.h-time { margin-top: 6rpx; font-size: $fs-caption; color: $color-text-sub; }
.op-card { display: flex; gap: 20rpx; }
/* 第二次效果图：实拍封面与独立信息分组。 */
.detail { background:#f7f5ef; padding:24rpx 0 48rpx; color:#343c36; }.detail .card { margin:0 28rpx 32rpx; padding:24rpx; background:#fff; border-radius:28rpx; box-shadow:none; }.detail .head-card { padding:12rpx 12rpx 24rpx; }.big-img { height:380rpx; border-radius:26rpx; background:#e7ede5; margin-bottom:26rpx; }.t-title { margin:0 8rpx; font-size:40rpx; font-weight:650; }.tags { margin:16rpx 8rpx 0; gap:10rpx; }.tag { border-radius:28rpx; padding:7rpx 17rpx; font-size:23rpx; background:#edf4e9; color:#4e8552; }.detail .section-title { margin:0; padding:0 0 20rpx; font-size:29rpx; color:#426454; display:flex; align-items:center; gap:14rpx; border-bottom:1rpx solid #f0f0ed; }.detail > .section-title { margin:0 36rpx 20rpx; border:0; }.info-row { padding:19rpx 0; .label,.value { font-size:26rpx; line-height:1.4; }.label { color:#424a44; }.value { max-width:64%; overflow-wrap:anywhere; } &:last-child { padding-bottom:0; } &+.info-row { border-color:#f1f1ee; } }.half { font-size:25rpx; border-radius:34rpx; }.h-title { font-size:25rpx; }.h-time { font-size:20rpx; }.op-card .btn-primary { background:#7c9478; }
/* 封面、物品名称与状态归为同一实体，其余按业务分组呈现。 */
.detail { min-height:100vh; padding:20rpx 0 40rpx; background:#f8f6f0; }
.detail .card { margin:0 28rpx 32rpx; padding:22rpx 24rpx; background:#fff; border-radius:26rpx; }
.detail .head-card { padding:12rpx; }
.big-img { height:380rpx; margin-bottom:0; background:#e7ede5; border-radius:24rpx; }
.head-info { padding:25rpx 8rpx 10rpx; }
.t-title { margin:0; font-size:40rpx; line-height:1.4; font-weight:600; }
.tags { margin:14rpx 0 0; }
.status-tag { display:flex; align-items:center; gap:10rpx; background:#edf5e9; color:#49854f; }
.status-dot { width:12rpx; height:12rpx; border-radius:50%; background:#5a9c60; }
.detail .section-title { font-size:28rpx; line-height:1.4; padding-bottom:18rpx; color:#3f6653; }
.info-row { padding:18rpx 0; min-height:35rpx; .label,.value { font-size:26rpx; line-height:1.4; } .label { color:#49514b; } .value { color:#626960; } }
.history-heading { display:flex; justify-content:space-between; align-items:center; margin:0 36rpx 20rpx; }
.history-heading .section-title { border:0; padding:0; margin:0; }
.history-link { font-size:23rpx; color:#6c8b6c; }
.detail-loading { text-align:center; padding-top:180rpx; color:#8b9388; font-size:28rpx; }
.detail-error { padding:100rpx 28rpx 40rpx; box-sizing:border-box; }
.detail-error .btn-soft { margin-top:24rpx; }
.action-error { margin:0 36rpx 24rpx; color:#b87761; font-size:24rpx; }
.action-card,.op-card { display:flex; gap:18rpx; }
/* 信息分组和历史入口使用页面 rpx，不改变公共图标组件。 */
.section-title :deep(.app-icon) { width:30rpx !important; height:30rpx !important; }
.h-row :deep(.app-icon) { width:28rpx !important; height:28rpx !important; }
</style>
