<template>
  <image
    class="app-icon"
    :src="src"
    :style="{ width: pxSize + 'px', height: pxSize + 'px' }"
    mode="aspectFit"
  />
</template>

<script>
/**
 * 统一图标组件【UI升级 2026-12-07】
 * 图标源：src/static/icons/{name}-{color}.png（Lucide 风格线性图标，
 * 由 scripts/gen_icons.py 生成，统一 2px 线宽 / 圆角端点）。
 * 通过 <image> 渲染 PNG，兼容 H5 / App / 小程序。
 * 用法：<app-icon name="bell" :size="40" color="primary" />
 */
export default {
  name: "AppIcon",
  props: {
    name: { type: String, required: true },
    /** rpx 尺寸，默认 44rpx（约 22px 视觉宽） */
    size: { type: [Number, String], default: 44 },
    /** primary | grey | white | warn | danger | ink */
    color: { type: String, default: "primary" },
  },
  computed: {
    src() {
      return `/static/icons/${this.name}-${this.color}.png`;
    },
    pxSize() {
      const s = parseFloat(this.size) || 44;
      // #ifdef H5
      return (s / 750) * (window.innerWidth || 375);
      // #endif
      // #ifndef H5
      return uni.upx2px(s);
      // #endif
    },
  },
};
</script>

<style scoped>
.app-icon {
  display: inline-block;
  vertical-align: middle;
  flex-shrink: 0;
}
</style>
