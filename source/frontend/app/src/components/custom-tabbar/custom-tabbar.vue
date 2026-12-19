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
 * 自定义 TabBar【首页贴近预览图重做 2026-12-18 / 玻璃质感 2026-12-18】
 * bar 本体为毛玻璃：半透明白底 + backdrop-filter 模糊 + 顶部细线 + 柔和投影。
 *   参考 adol 管理后台 .floating-savebar 的玻璃实现（#fffffff2 + blur(8px)）。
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
    // 兜底隐藏原生 tabBar：H5 由 App.vue 的 CSS 隐藏；小程序 custom:true 自动隐藏；
    // App 端 custom:true 可能不生效导致原生栏与自定义栏叠成两条，这里统一调用 hideTabBar。
    // #ifndef H5
    try {
      uni.hideTabBar({ animation: false, fail: () => {} });
    } catch (e) {}
    // #endif
  },
  mounted() {
    // 部分端 tabBar 在 created 之后才挂载，页面就绪后再隐藏一次
    // #ifndef H5
    setTimeout(() => {
      try {
        uni.hideTabBar({ animation: false, fail: () => {} });
      } catch (e) {}
    }, 80);
    // #endif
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
  left: 24rpx; right: 24rpx;
  bottom: calc(18rpx + env(safe-area-inset-bottom));
  height: 112rpx;
  padding: 8rpx 10rpx;
  display: flex; align-items: center; justify-content: space-around;
  border-radius: 999rpx;
  /* 毛玻璃：半透明白底 + 背景模糊 + 柔和投影（参考 adol 管理后台玻璃栏） */
  background: rgba(255, 255, 255, 0.86);
  backdrop-filter: blur(20px) saturate(160%);
  -webkit-backdrop-filter: blur(20px) saturate(160%);
  border: 1rpx solid rgba(255, 255, 255, 0.65);
  box-shadow: 0 8rpx 30rpx rgba(46, 58, 51, 0.14);
  z-index: 999;
  box-sizing: border-box;
}
.ct-item {
  flex: 1; display: flex; align-items: center; justify-content: center;
}
.ct-pill {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 4rpx; padding: 10rpx 22rpx; border-radius: 999rpx;
  border: 1rpx solid transparent;
  transition: background 0.2s ease, border-color 0.2s ease;
}
.ct-pill.active {
  background: rgba(224, 236, 224, 0.72);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border-color: rgba(255, 255, 255, 0.55);
}
.ct-icon { width: 44rpx; height: 44rpx; }
.ct-text { font-size: 20rpx; color: #9AA69C; }
.ct-text.active { color: #5E8068; font-weight: 600; }
</style>
