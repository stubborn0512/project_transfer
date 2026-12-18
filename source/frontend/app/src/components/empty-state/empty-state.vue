<template>
  <view class="empty-state">
    <image v-if="image" class="illustration" :src="image" mode="aspectFit" />
    <view v-else class="icon-ring">
      <app-icon :name="icon" :size="56" color="primary" />
    </view>
    <view class="title">{{ title }}</view>
    <view v-if="desc" class="desc">{{ desc }}</view>
    <view v-if="actionText" class="action" @click="$emit('action')">{{ actionText }}</view>
  </view>
</template>

<script>
/**
 * 统一空状态组件【风格 C 升级】
 * 用法：
 * <empty-state image="/static/illustrations/items-empty.png" title="还没有物品" desc="..." action-text="新增" @action="..." />
 */
import AppIcon from "../app-icon/app-icon.vue";

export default {
  name: "EmptyState",
  components: { AppIcon },
  props: {
    image: { type: String, default: "" },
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
  padding: 56rpx $pad;
}
.illustration {
  width: 280rpx;
  height: 280rpx;
  margin-bottom: 16rpx;
  animation: clayFloat 3.6s ease-in-out infinite;
}
.icon-ring {
  width: 136rpx;
  height: 136rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(145deg, #FFFFFF 0%, $color-primary-bg 100%);
  border-radius: 50%;
  border: 2rpx solid rgba(255, 255, 255, 0.9);
  box-shadow: $shadow-clay-tile;
  margin-bottom: 24rpx;
}
.title {
  font-size: $fs-subtitle;
  font-weight: 600;
  color: $color-text;
}
.desc {
  margin-top: 12rpx;
  font-size: $fs-sub;
  color: $color-text-sub;
  text-align: center;
  line-height: 1.55;
  max-width: 520rpx;
}
.action {
  margin-top: 32rpx;
  padding: 18rpx 52rpx;
  background: linear-gradient(180deg, #F4F7F2 0%, $color-primary-bg 100%);
  color: $color-primary-dark;
  font-size: $fs-sub;
  font-weight: 600;
  border-radius: $radius-full;
  border: 2rpx solid rgba(255, 255, 255, 0.9);
  box-shadow: $shadow-clay-tile;
}
</style>
