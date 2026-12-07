<template>
  <view v-if="visible" class="pf-mask" @click="close">
    <view class="pf-box" @click.stop>
      <view class="pf-title">{{ title }}</view>
      <view class="pf-body">
        <view class="pf-item" v-for="f in fields" :key="f.key">
          <view class="pf-label" v-if="f.label">{{ f.label }}</view>
          <textarea
            v-if="f.type === 'textarea'"
            class="pf-textarea"
            :value="values[f.key]"
            :placeholder="f.placeholder || ''"
            :maxlength="f.maxlength || 500"
            @input="values[f.key] = $event.detail.value"
          />
          <input
            v-else
            class="pf-input"
            :value="values[f.key]"
            :password="f.type === 'password'"
            :placeholder="f.placeholder || ''"
            :maxlength="f.maxlength || 60"
            @input="values[f.key] = $event.detail.value"
          />
        </view>
      </view>
      <view class="pf-actions">
        <view class="pf-btn" @click="close">取消</view>
        <view class="pf-btn primary" @click="confirm">{{ confirmText }}</view>
      </view>
    </view>
  </view>
</template>

<script>
/**
 * 通用输入弹窗：替代 H5 不支持的 uni.showModal({ editable: true })。
 * 用法：<prompt-form :visible="xx" title="..." :fields="[{key,label,type,placeholder,value}]"
 *                    @update:visible="xx = $event" @confirm="onConfirm" />
 */
export default {
  name: "prompt-form",
  props: {
    visible: { type: Boolean, default: false },
    title: { type: String, default: "" },
    confirmText: { type: String, default: "确定" },
    fields: { type: Array, default: () => [] },
  },
  data() {
    return { values: {} };
  },
  watch: {
    visible(v) {
      if (v) {
        const init = {};
        this.fields.forEach((f) => {
          init[f.key] = f.value || "";
        });
        this.values = init;
      }
    },
  },
  methods: {
    close() {
      this.$emit("update:visible", false);
    },
    confirm() {
      this.$emit("confirm", { ...this.values });
      this.close();
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.pf-mask {
  position: fixed; inset: 0; background: rgba(0, 0, 0, 0.4); z-index: 200;
  display: flex; align-items: center; justify-content: center; padding: 0 60rpx;
}
.pf-box {
  width: 100%; background: $color-card; border-radius: $radius-lg; padding: 36rpx 32rpx 24rpx;
  box-sizing: border-box;
}
.pf-title { font-size: 32rpx; font-weight: 600; text-align: center; }
.pf-body { margin-top: 24rpx; }
.pf-item { margin-bottom: 20rpx; }
.pf-label { font-size: 24rpx; color: $color-text-sub; margin-bottom: 10rpx; }
.pf-input {
  height: 80rpx; background: $color-bg; border-radius: $radius; padding: 0 20rpx; font-size: 28rpx;
}
.pf-textarea {
  width: 100%; height: 180rpx; background: $color-bg; border-radius: $radius; padding: 16rpx 20rpx;
  font-size: 28rpx; box-sizing: border-box;
}
.pf-actions { display: flex; gap: 20rpx; margin-top: 10rpx; }
.pf-btn {
  flex: 1; text-align: center; line-height: 80rpx; font-size: 28rpx;
  border-radius: $radius; background: $color-bg; color: $color-text;
  &.primary { background: $color-primary; color: #fff; }
}
</style>
