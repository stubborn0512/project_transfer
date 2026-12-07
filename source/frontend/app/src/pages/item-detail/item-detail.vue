<template>
  <view class="page detail" v-if="item">
    <!-- 图片与基础信息 -->
    <view class="card head-card">
      <image v-if="item.image_url" class="big-img" :src="uploadPrefix + item.image_url" mode="aspectFill" />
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
      <button class="btn-ghost half" @click="showEvent('REPAIR')">登记维修</button>
      <button class="btn-ghost half" @click="showEvent('REPLACEMENT')">登记更换</button>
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
      </view>
    </view>
    <view class="card" v-else><view class="empty-inline">暂无变动记录</view></view>

    <!-- 操作区 -->
    <view class="card op-card">
      <button class="btn-primary half" @click="goEdit">编辑</button>
      <button class="btn-ghost half danger" @click="onDelete">删除</button>
    </view>
    <prompt-form
      :visible="eventVisible"
      :title="eventType === 'REPAIR' ? '登记维修' : '登记更换'"
      :fields="eventFields"
      @update:visible="eventVisible = $event"
      @confirm="onEventConfirm"
    />
  </view>
</template>

<script>
import { apiItem, apiItemEvent, apiDeleteItem } from "../../api";
import { formatDate, formatMoney, ITEM_STATUS_TEXT, RECORD_TYPE_TEXT } from "../../utils/format";
import PromptForm from "../../components/prompt-form/prompt-form.vue";
import config from "../../config";

export default {
  components: { PromptForm },
  data() {
    return {
      id: null, item: null, recentHistory: [],
      eventVisible: false, eventType: "REPAIR", eventFields: [],
      statusText: ITEM_STATUS_TEXT, recordText: RECORD_TYPE_TEXT,
      uploadPrefix: config.UPLOAD_PREFIX,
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
      const data = await apiItem(this.id);
      this.item = data;
      this.recentHistory = data.recent_history || [];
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

.detail { padding: 24rpx 0 40rpx; }
.big-img { width: 100%; height: 340rpx; border-radius: $radius-lg; margin-bottom: 24rpx; }
.t-title { font-size: 40rpx; font-weight: 600; }
.tags { margin-top: 16rpx; display: flex; gap: 12rpx; flex-wrap: wrap; }
.info-row {
  display: flex; justify-content: space-between; padding: 14rpx 0;
  .label { color: $color-text-sub; font-size: 26rpx; }
  .value { font-size: 26rpx; &.danger { color: $color-danger; } }
}
.action-card { display: flex; gap: 20rpx; }
.half { flex: 1; font-size: 26rpx; }
.half.danger { color: $color-danger; border-color: $color-danger; }
.h-row { display: flex; gap: 16rpx; align-items: center; padding: 14rpx 0; }
.h-main { flex: 1; }
.h-title { font-size: 26rpx; }
.h-time { margin-top: 4rpx; font-size: 22rpx; color: $color-text-sub; }
.op-card { display: flex; gap: 20rpx; }
.empty-inline { color: $color-text-sub; font-size: 26rpx; padding: 10rpx 0; }
</style>
