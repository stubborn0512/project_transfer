<template>
  <view class="cust-tabbar">
    <!-- 滑动胶囊指示器：位置用 CSS 类（rpx 在 CSS 中才会被编译），切换时从上一 tab 滑到当前 tab -->
    <view class="ct-indicator" :class="['ct-ind-' + indicatorIdx, { 'no-anim': snap }]"></view>

    <view
      class="ct-item"
      v-for="(t, i) in tabs"
      :key="t.page"
      @click="go(t, i)"
    >
      <view class="ct-pill" :class="{ active: current === i }">
        <view class="ct-icon-wrap">
          <!-- 双层图标：未选中灰图标 / 选中绿图标 交叉淡入 + 微缩放 -->
          <image class="ct-icon ct-icon-off" :class="{ hide: current === i }" :src="t.icon" mode="aspectFit" />
          <image class="ct-icon ct-icon-on" :class="{ show: current === i, pop: pop && current === i }" :src="t.activeIcon" mode="aspectFit" />
        </view>
        <text class="ct-text" :class="{ active: current === i }">{{ t.text }}</text>
      </view>
    </view>
  </view>
</template>

<script>
/**
 * 自定义 TabBar【2026-12-18 玻璃质感 / 2026-12-19 滑动胶囊 + 图标动效】
 * bar 本体为毛玻璃：半透明白底 + backdrop-filter 模糊 + 顶部细线 + 柔和投影。
 * 选中态：
 *   - 浅绿玻璃胶囊 .ct-indicator 用 5 个位置类（ct-ind-0..4）定位，left 缓动滑动；
 *   - 所在页面通过 tabIndex 传入当前序号（H5 切 tab 时组件实例可能被复用，靠 prop 驱动最稳）；
 *     prop 变化（实例复用）→ watch 里滑胶囊 + 图标弹入；
 *     组件新建（首次进入该页）→ created 先落到“上一 tab”位置，mounted 再滑到当前 tab。
 * 图标：实心圆润风格（灰 #9AA69C / 绿 #5E8068，192×192 透明底），双层交叉淡入 + 选中弹入。
 * 兼容 H5/小程序/App。
 */
const FROM_KEY = "tabbar_from_idx";

export default {
  name: "CustomTabbar",
  props: {
    // 所在页面显式传入的 tab 序号（0~4）；缺省时回退为按当前路由自动识别
    tabIndex: { type: Number, default: -1 },
  },
  data() {
    return {
      autoIndex: 0,
      indicatorIdx: 0, // 胶囊当前所在位置（动画起点/终点）
      snap: false,     // true 时关闭过渡，用于瞬时归位
      pop: false,      // 选中图标弹入动画开关（先关后开以重放动画）
      tabs: [
        { page: "/pages/home/home",    text: "首页",   icon: "/static/tabbar/home-grey.png",           activeIcon: "/static/tabbar/home-primary.png" },
        { page: "/pages/items/items",  text: "物品",   icon: "/static/tabbar/box-grey.png",            activeIcon: "/static/tabbar/box-primary.png" },
        { page: "/pages/todos/todos",  text: "待办",   icon: "/static/tabbar/calendar-check-grey.png", activeIcon: "/static/tabbar/calendar-check-primary.png" },
        { page: "/pages/ai/ai",        text: "AI问答", icon: "/static/tabbar/chat-grey.png",           activeIcon: "/static/tabbar/chat-primary.png" },
        { page: "/pages/profile/profile", text: "我的", icon: "/static/tabbar/user-grey.png",          activeIcon: "/static/tabbar/user-primary.png" },
      ],
    };
  },
  computed: {
    current() {
      if (this.tabIndex >= 0) return this.tabIndex;
      return this.autoIndex;
    },
  },
  watch: {
    current(val) {
      // 实例被复用（H5 切回已访问 tab）：胶囊从旧位置滑到新位置 + 图标弹入
      this.clearFrom();
      this.snap = false;
      this.indicatorIdx = val;
      this.playPop();
    },
  },
  created() {
    this.autoIndex = this.detectIndex();
    this.indicatorIdx = this.current;
    // 兜底隐藏原生 tabBar：H5 由 App.vue 的 CSS 隐藏；小程序 custom:true 自动隐藏；
    // App 端 custom:true 可能不生效导致原生栏与自定义栏叠成两条，这里统一调用 hideTabBar。
    // #ifndef H5
    try {
      uni.hideTabBar({ animation: false, fail: () => {} });
    } catch (e) {}
    // #endif
  },
  mounted() {
    this.playEnter();
    // 页面 onShow 广播（含切回已被 keep-alive 缓存的页）：只让序号匹配的那个 TabBar 重放动效
    uni.$on("tabbar-show", this.onTabShow);
    // 部分端 tabBar 在 created 之后才挂载，页面就绪后再隐藏一次
    // #ifndef H5
    setTimeout(() => {
      try {
        uni.hideTabBar({ animation: false, fail: () => {} });
      } catch (e) {}
    }, 80);
    // #endif
  },
  unmounted() {
    uni.$off("tabbar-show", this.onTabShow);
  },
  methods: {
    onTabShow(idx) {
      if (idx !== undefined && idx !== null && idx !== this.current) return;
      this.playEnter();
    },
    detectIndex() {
      const pages = getCurrentPages();
      const route = pages.length ? "/" + pages[pages.length - 1].route : "";
      const idx = this.tabs.findIndex((t) => t.page === route);
      return idx >= 0 ? idx : 0;
    },
    readFrom() {
      try {
        const v = uni.getStorageSync(FROM_KEY);
        if (v === "" || v === null || v === undefined) return null;
        const n = parseInt(v, 10);
        return isNaN(n) ? null : n;
      } catch (e) { return null; }
    },
    clearFrom() {
      try { uni.removeStorageSync(FROM_KEY); } catch (e) {}
    },
    /** 组件新建进入该页：胶囊先落到上一 tab 位置，下一拍滑到当前 tab；选中图标弹入 */
    playEnter() {
      const cur = this.current;
      const from = this.readFrom();
      this.clearFrom();
      this.playPop();
      if (from === null || from === cur || from < 0 || from >= this.tabs.length) {
        this.indicatorIdx = cur;
        return;
      }
      this.snap = true;
      this.indicatorIdx = from;
      this.$nextTick(() => {
        setTimeout(() => {
          this.snap = false;
          this.$nextTick(() => { this.indicatorIdx = cur; });
        }, 30);
      });
    },
    playPop() {
      this.pop = false;
      this.$nextTick(() => {
        setTimeout(() => { this.pop = true; }, 30);
      });
    },
    go(t, i) {
      if (this.current === i) return;
      try { uni.setStorageSync(FROM_KEY, this.current); } catch (e) {}
      uni.switchTab({
        url: t.page,
        fail: () => { this.clearFrom(); },
      });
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
  display: flex; align-items: center;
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

/* 滑动胶囊：绝对定位，left 用缓动过渡。
   内容区宽 = 100% - 20rpx（左右 padding 各 10rpx），每项 = 20% - 4rpx，
   left = 10rpx + i × (20% - 4rpx) —— 位置写死在类里，rpx 才会被正确编译 */
.ct-indicator {
  position: absolute;
  top: 8rpx; bottom: 8rpx;
  width: calc(20% - 4rpx);
  border-radius: 999rpx;
  background: rgba(224, 236, 224, 0.72);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border: 1rpx solid rgba(255, 255, 255, 0.6);
  box-shadow: 0 2rpx 10rpx rgba(94, 128, 104, 0.12);
  box-sizing: border-box;
  z-index: 0;
  transition: left 0.34s cubic-bezier(0.34, 1.3, 0.64, 1);
  will-change: left;
}
.ct-indicator.no-anim { transition: none; }
.ct-ind-0 { left: calc(10rpx + 0%); }
.ct-ind-1 { left: calc(10rpx + 20% - 4rpx); }
.ct-ind-2 { left: calc(10rpx + 40% - 8rpx); }
.ct-ind-3 { left: calc(10rpx + 60% - 12rpx); }
.ct-ind-4 { left: calc(10rpx + 80% - 16rpx); }

.ct-item {
  position: relative; z-index: 1;
  flex: 1; height: 100%;
  display: flex; align-items: center; justify-content: center;
}
.ct-pill {
  width: 100%; height: 100%;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 4rpx;
  transition: transform 0.14s ease;
}
.ct-pill:active { transform: scale(0.92); }

/* 图标双层容器 */
.ct-icon-wrap {
  position: relative;
  width: 44rpx; height: 44rpx;
}
.ct-icon {
  position: absolute; top: 0; left: 0;
  width: 100%; height: 100%;
  transition: opacity 0.18s ease, transform 0.24s cubic-bezier(0.34, 1.3, 0.64, 1);
}
.ct-icon-off { opacity: 1; transform: scale(1); }
.ct-icon-off.hide { opacity: 0; transform: scale(0.86); }
.ct-icon-on { opacity: 0; transform: scale(0.86); }
.ct-icon-on.show { opacity: 1; transform: scale(1); }

/* 选中图标弹入（每次进入/切到该 tab 重放） */
@keyframes ctPop {
  0%   { opacity: 0; transform: scale(0.7); }
  60%  { opacity: 1; transform: scale(1.08); }
  100% { opacity: 1; transform: scale(1); }
}
.ct-icon-on.pop { animation: ctPop 0.34s cubic-bezier(0.34, 1.3, 0.64, 1) both; }

.ct-text {
  font-size: 20rpx; color: #9AA69C; line-height: 1.1;
  transition: color 0.18s ease;
}
.ct-text.active { color: #5E8068; font-weight: 600; }

/* 尊重系统“减弱动效”设置 */
@media (prefers-reduced-motion: reduce) {
  .ct-indicator, .ct-icon, .ct-text, .ct-pill { transition: none; }
  .ct-icon-on.pop { animation: none; }
}
</style>
