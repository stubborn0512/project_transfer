<template>
  <view class="page detail" v-if="item">
    <!-- 图片与基础信息 -->
    <view class="card head-card">
      <image v-if="item.image_url" class="big-img" :src="uploadPrefix + item.image_url" mode="aspectFill" />
      <image v-else class="big-img" src="/static/illustrations/default-item-cover.png" mode="aspectFit" />
      <view class="t-title">{{ item.name }}</view>
      <view class="tags">
        <text class="tag" v-if="item.category_name">{{ item.category_name }}</text>
        <text class="tag plain">{{ statusText[item.status] }}</text>
        <text class="tag warn" v-if="item.is_consumable">耗材 · {{ item.replacement_cycle_days }}天周期</text>
      </view>
    </view>

    <!-- 基础信息区 -->
    <view class="section-title">基础信息</view>
    <view class="card info-list">
      <view class="info-row" v-for="row in baseRows" :key="row.label">
        <text class="label">{{ row.label }}</text>
        <text class="value">{{ row.value || "—" }}</text>
      </view>
    </view>

    <!-- 购买信息区 -->
    <view class="section-title">购买信息</view>
    <view class="card info-list">
      <view class="info-row"><text class="label">购买日期</text><text class="value">{{ item.purchase_date || "—" }}</text></view>
      <view class="info-row"><text class="label">购买渠道</text><text class="value">{{ item.purchase_channel || "—" }}</text></view>
      <view class="info-row"><text class="label">支出金额</text><text class="value">{{ item.purchase_amount !== null ? formatMoney(item.purchase_amount) : "—" }}</text></view>
      <view class="info-row"><text class="label">购买备注</text><text class="value">{{ item.purchase_info || "—" }}</text></view>
    </view>

    <!-- 有效期与保修区 -->
    <view class="section-title">有效期与保修</view>
    <view class="card info-list">
      <view class="info-row"><text class="label">有效期至</text><text class="value" :class="{ danger: isNear(item.expiry_date) }">{{ item.expiry_date || "—" }}</text></view>
      <view class="info-row"><text class="label">保修到期</text><text class="value" :class="{ danger: isNear(item.warranty_end_date) }">{{ item.warranty_end_date || "—" }}</text></view>
      <view class="info-row"><text class="label">上次更换</text><text class="value">{{ item.last_replaced_date || "—" }}</text></view>
      <view class="info-row"><text class="label">下次更换</text><text class="value">{{ item.next_replace_date || "—" }}</text></view>
    </view>

    <!-- 登记维修/更换（P1-4） -->
    <view class="section-title">登记变动</view>
    <view class="card action-card">
      <button class="btn-soft half" @click="showEvent('REPAIR')">登记维修</button>
      <button class="btn-soft half" @click="showEvent('REPLACEMENT')">登记更换</button>
    </view>

    <!-- 最近历史 -->
    <view class="section-title">最近记录</view>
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
      <button class="btn-danger-ghost half" @click="onDelete">删除</button>
    </view>
    <prompt-form
      :visible="eventVisible"
      :title="eventType === 'REPAIR' ? '登记维修' : '登记更换'"
      :fields="eventFields"
      @update:visible="eventVisible = $event"
      @confirm="onEventConfirm"
    />
  </view>
  <!-- 加载失败兜底（物品不存在/已删除） -->
  <view class="page detail detail-error" v-else-if="error">
    <empty-state image="/static/illustrations/item-detail-missing.png" icon="alert" title="物品不存在或已删除" desc="可能已被移入回收站" action-text="返回" @action="goBack" />
  </view>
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
      error: false,
    };
  },
  computed: {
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
    this.id = Number(query.id);
  },
  onShow() {
    if (!ensureUser()) return;
    this.fetch();
  },
  methods: {
    formatDate, formatMoney,
    isNear(dateStr) {
      if (!dateStr) return false;
      const d = new Date(dateStr);
      const soon = new Date(Date.now() + 7 * 86400000);
      return d < soon;
    },
    recordClass: (t) => (t === "PURCHASE" ? "" : t === "REPAIR" ? "warn" : "danger"),
    async fetch() {
      try {
        const data = await apiItem(this.id);
        this.item = data;
        this.recentHistory = data.recent_history || [];
        this.error = false;
      } catch (e) {
        this.item = null;
        this.error = true;
      }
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
    onDelete() {
      uni.showModal({
        title: "删除确认",
        content: `确定删除「${this.item.name}」吗？`,
        success: async (res) => {
          if (res.confirm) {
            await apiDeleteItem(this.id);
            uni.showToast({ title: "已删除", icon: "success" });
            setTimeout(() => uni.navigateBack(), 600);
          }
        },
      });
    },
    showEvent(type) {
      // H5 不支持 showModal({editable})，改用通用输入弹窗（说明 + 金额）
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
    async onEventConfirm(vals) {
      const detail = (vals.detail || "").trim();
      if (!detail) return uni.showToast({ title: "请填写说明", icon: "none" });
      const amount = vals.amount === "" || vals.amount === undefined ? undefined : Number(vals.amount);
      if (amount !== undefined && (Number.isNaN(amount) || amount < 0)) {
        return uni.showToast({ title: "金额格式不正确", icon: "none" });
      }
      await apiItemEvent(this.id, { type: this.eventType, detail, amount });
      uni.showToast({ title: "登记成功", icon: "success" });
      this.fetch();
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
</style>
