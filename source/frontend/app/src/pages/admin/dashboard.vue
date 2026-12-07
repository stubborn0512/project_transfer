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
      <view class="cell" @click="go('/pages/admin/users')">
        <view class="cell-left">
          <view class="cell-icon"><app-icon name="users" :size="34" color="primary" /></view>
          <text>用户管理</text>
        </view>
        <app-icon class="arrow" name="chevron-right" :size="30" color="grey" />
      </view>
      <view class="cell" @click="go('/pages/admin/categories')">
        <view class="cell-left">
          <view class="cell-icon"><app-icon name="tag" :size="34" color="primary" /></view>
          <text>物品分类管理</text>
        </view>
        <app-icon class="arrow" name="chevron-right" :size="30" color="grey" />
      </view>
      <view class="cell" @click="go('/pages/admin/system')">
        <view class="cell-left">
          <view class="cell-icon"><app-icon name="settings" :size="34" color="primary" /></view>
          <text>系统数据管理（备份/清理）</text>
        </view>
        <app-icon class="arrow" name="chevron-right" :size="30" color="grey" />
      </view>
      <view class="cell" @click="go('/pages/admin/notices')">
        <view class="cell-left">
          <view class="cell-icon"><app-icon name="megaphone" :size="34" color="primary" /></view>
          <text>全局公告维护</text>
        </view>
        <app-icon class="arrow" name="chevron-right" :size="30" color="grey" />
      </view>
    </view>

    <view class="card">
      <button class="btn-danger-ghost" @click="onLogout">
        <view class="logout-inner">
          <app-icon name="logout" :size="32" color="danger" />
          <text>退出管理员登录</text>
        </view>
      </button>
    </view>
  </view>
</template>

<script>
import { apiAdminOverview } from "../../api";
import { clearAuth } from "../../api/request";
import { ensureAdmin } from "../../utils/auth";
import AppIcon from "../../components/app-icon/app-icon.vue";

export default {
  components: { AppIcon },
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

.dashboard { padding: 16rpx 0 48rpx; }
.grid { display: flex; flex-wrap: wrap; padding: 24rpx 0; }
.g {
  width: 25%; text-align: center; padding: 20rpx 0; box-sizing: border-box;
  & + .g { border-left: 1rpx solid $color-line; }
}
.num { font-size: 38rpx; font-weight: 600; color: $color-primary; line-height: 1.1; }
.label { margin-top: 10rpx; font-size: $fs-caption; color: $color-text-sub; }

.cell-left { display: flex; align-items: center; gap: 20rpx; }
.cell-icon {
  width: 64rpx; height: 64rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  background: $color-primary-bg; border-radius: $radius;
}
.logout-inner {
  display: flex; align-items: center; justify-content: center; gap: 10rpx;
}
</style>
