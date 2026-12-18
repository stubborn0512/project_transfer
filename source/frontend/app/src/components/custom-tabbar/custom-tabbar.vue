<template>
  <view class="cust-tabbar">
    <view
      class="ct-item"
      v-for="(t, i) in tabs"
      :key="t.page"
      @click="go(t)"
    >
      <view class="ct-pill" :class="{ active: current === i }">
        <image class="ct-icon" :src="current === i ? t.activeIcon : t.icon" mode="aspectFit" />
        <text class="ct-text" :class="{ active: current === i }">{{ t.text }}</text>
      </view>
    </view>
  </view>
</template>

<script>
/**
 * 自定义 TabBar【首页贴近预览图重做 2026-12-18】
 * 选中项为浅绿胶囊底 + 绿色图标，贴合预览图圆润风格。
 * 当前页自动识别，页面无需传参；switchTab 跳转，兼容 H5/小程序/App。
 */
export default {
  name: "CustomTabbar",
  data() {
    return {
      current: 0,
      tabs: [
        { page: "/pages/home/home",    text: "首页",   icon: "/static/tabbar/home-grey.png",           activeIcon: "/static/tabbar/home-primary.png" },
        { page: "/pages/items/items",  text: "物品",   icon: "/static/tabbar/box-grey.png",            activeIcon: "/static/tabbar/box-primary.png" },
        { page: "/pages/todos/todos",  text: "待办",   icon: "/static/tabbar/calendar-check-grey.png", activeIcon: "/static/tabbar/calendar-check-primary.png" },
        { page: "/pages/ai/ai",        text: "AI问答", icon: "/static/tabbar/chat-grey.png",            activeIcon: "/static/tabbar/chat-primary.png" },
        { page: "/pages/profile/profile", text: "我的", icon: "/static/tabbar/user-grey.png",          activeIcon: "/static/tabbar/user-primary.png" },
      ],
    };
  },
  created() {
    this.syncCurrent();
  },
  methods: {
    syncCurrent() {
      const pages = getCurrentPages();
      const route = pages.length ? "/" + pages[pages.length - 1].route : "";
      const idx = this.tabs.findIndex((t) => t.page === route);
      if (idx >= 0) this.current = idx;
    },
    go(t) {
      if (this.current === this.tabs.indexOf(t)) return;
      uni.switchTab({ url: t.page });
    },
  },
};
</script>

<style scoped>
.cust-tabbar {
  position: fixed;
  left: 0; right: 0; bottom: 0;
  height: 118rpx;
  padding: 10rpx 16rpx calc(10rpx + env(safe-area-inset-bottom));
  display: flex; align-items: center; justify-content: space-around;
  background: #FFFFFF;
  box-shadow: 0 -4rpx 24rpx rgba(46, 58, 51, 0.06);
  z-index: 999;
  box-sizing: border-box;
}
.ct-item {
  flex: 1; display: flex; align-items: center; justify-content: center;
}
.ct-pill {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 4rpx; padding: 10rpx 22rpx; border-radius: 999rpx;
  transition: background 0.2s ease;
}
.ct-pill.active { background: #EEF2EC; }
.ct-icon { width: 44rpx; height: 44rpx; }
.ct-text { font-size: 20rpx; color: #9AA69C; }
.ct-text.active { color: #5E8068; font-weight: 600; }
</style>
