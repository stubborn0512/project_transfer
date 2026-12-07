<template>
  <view class="page dashboard">
    <view class="section-title">数据概览</view>
    <view class="card grid">
      <view class="g" v-for="s in stats" :key="s.label">
        <view class="num">{{ s.value }}</view>
        <view class="label">{{ s.label }}</view>
      </view>
    </view>

    <view class="section-title">功能导航</view>
    <view class="card">
      <view class="cell" @click="go('/pages/admin/users')"><text>用户管理</text><text class="arrow">›</text></view>
      <view class="cell" @click="go('/pages/admin/categories')"><text>物品分类管理</text><text class="arrow">›</text></view>
      <view class="cell" @click="go('/pages/admin/system')"><text>系统数据管理（备份/清理）</text><text class="arrow">›</text></view>
      <view class="cell" @click="go('/pages/admin/notices')"><text>全局公告维护</text><text class="arrow">›</text></view>
    </view>

    <view class="card">
      <button class="btn-ghost full" @click="onLogout">退出管理员登录</button>
    </view>
  </view>
</template>

<script>
import { apiAdminOverview } from "../../api";
import { clearAuth } from "../../api/request";
import { ensureAdmin } from "../../utils/auth";

export default {
  data() {
    return { overview: {} };
  },
  computed: {
    stats() {
      const o = this.overview;
      return [
        { label: "用户总数", value: o.user_total ?? "-" },
        { label: "正常/禁用", value: `${o.user_active ?? "-"} / ${o.user_disabled ?? "-"}` },
        { label: "物品总数", value: o.item_total ?? "-" },
        { label: "待办总数", value: o.todo_total ?? "-" },
        { label: "提醒总数", value: o.reminder_total ?? "-" },
        { label: "历史记录", value: o.history_total ?? "-" },
        { label: "全局分类", value: o.category_total ?? "-" },
        { label: "有效公告", value: o.announcement_total ?? "-" },
      ];
    },
  },
  onShow() {
    if (!ensureAdmin()) return;
    this.refresh();
  },
  methods: {
    async refresh() {
      try {
        this.overview = await apiAdminOverview();
      } catch (e) {}
    },
    go(url) {
      uni.navigateTo({ url });
    },
    onLogout() {
      clearAuth();
      uni.reLaunch({ url: "/pages/login/login" });
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.dashboard { padding: 24rpx 0 40rpx; }
.grid { display: flex; flex-wrap: wrap; }
.g {
  width: 25%; text-align: center; padding: 16rpx 0; box-sizing: border-box;
}
.num { font-size: 36rpx; font-weight: 600; color: $color-primary; }
.label { margin-top: 6rpx; font-size: 22rpx; color: $color-text-sub; }
.cell {
  display: flex; justify-content: space-between; padding: 26rpx 0;
  border-bottom: 1rpx solid $color-line;
  &:last-child { border-bottom: none; }
}
.arrow { color: $color-text-sub; }
.full { width: 100%; }
</style>
