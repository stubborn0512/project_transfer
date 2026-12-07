<template>
  <view class="empty-state">
    <view class="icon-ring">
      <app-icon :name="icon" :size="56" color="grey" />
    </view>
    <view class="title">{{ title }}</view>
    <view v-if="desc" class="desc">{{ desc }}</view>
    <view v-if="actionText" class="action" @click="$emit('action')">{{ actionText }}</view>
  </view>
</template>

<script>
/**
 * 统一空状态组件【UI升级 2026-12-07】
 * 用法：<empty-state icon="inbox" title="暂无物品" desc="..." action-text="新增" @action="..." />
 */
import AppIcon from "../app-icon/app-icon.vue";

export default {
  name: "EmptyState",
  components: { AppIcon },
  props: {
    icon: { type: String, default: "inbox" },
    title: { type: String, default: "暂无数据" },
    desc: { type: String, default: "" },
    actionText: { type: String, default: "" },
  },
  emits: ["action"],
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 72rpx $pad;
}
.icon-ring {
  width: 132rpx;
  height: 132rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background: $color-primary-bg;
  border-radius: 50%;
  margin-bottom: 28rpx;
  opacity: 0.9;
}
.title {
  font-size: $fs-subtitle;
  font-weight: 500;
  color: $color-text-sub;
}
.desc {
  margin-top: 12rpx;
  font-size: $fs-sub;
  color: $color-text-hint;
  text-align: center;
  line-height: 1.5;
}
.action {
  margin-top: 32rpx;
  padding: 16rpx 48rpx;
  background: $color-primary-bg;
  color: $color-primary;
  font-size: $fs-sub;
  font-weight: 500;
  border-radius: $radius-full;
}
</style>
