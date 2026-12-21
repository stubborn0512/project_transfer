<template>
  <view class="page dashboard">
    <image class="dashboard-top-bg" src="/static/illustrations/admin-dashboard-top-arc.png" mode="aspectFill" aria-hidden="true" />
    <view class="welcome">
      <view class="welcome-title"><view class="welcome-bar" /><text>欢迎使用</text></view>
      <view class="welcome-sub">家庭生活助手 · 管理后台</view>
    </view>

    <view class="overview-card">
      <view class="card-heading"><app-icon name="chart" :size="32" color="primary" /><text>核心数据概览</text><view class="refresh-icon" @click="refresh"><app-icon name="refresh" :size="28" color="grey" /></view></view>
      <view class="state" v-if="loading && !hasData">正在加载数据…</view>
      <view class="state error" v-else-if="error" @click="refresh">{{ error }} · 点击重试</view>
      <view class="grid">
        <view class="g" v-for="s in stats" :key="s.label">
          <view class="stat-icon"><app-icon :name="s.icon" :size="32" color="primary" /></view>
          <view class="num" :class="{ compact: s.compact }">{{ s.value }}</view>
          <text class="label">{{ s.label }}</text>
        </view>
      </view>
    </view>

    <view class="nav-card">
      <view class="card-heading"><app-icon name="dashboard" :size="32" color="primary" /><text>功能导航</text></view>
      <view class="nav-row" v-for="n in navigation" :key="n.url" @click="go(n.url)">
        <view class="cell-icon"><app-icon :name="n.icon" :size="42" color="primary" /></view>
        <view class="nav-main"><view class="nav-title">{{ n.label }}</view><view class="nav-desc">{{ n.desc }}</view></view>
        <app-icon name="chevron-right" :size="30" color="grey" />
      </view>
    </view>

    <button class="logout" @click="onLogout"><app-icon name="logout" :size="32" color="primary" /><text>退出管理员登录</text></button>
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
    return { overview: {}, loading: false, error: "", navigation: [
      { label: "用户管理", desc: "管理系统用户信息", icon: "users", url: "/pages/admin/users" },
      { label: "物品分类管理", desc: "管理物品分类与标签", icon: "tag", url: "/pages/admin/categories" },
      { label: "系统数据管理（备份/清理）", desc: "进行数据备份与清理操作", icon: "database", url: "/pages/admin/system" },
      { label: "全局公告维护", desc: "发布和管理系统公告", icon: "megaphone", url: "/pages/admin/notices" },
    ] };
  },
  computed: {
    hasData() { return Object.keys(this.overview || {}).length > 0; },
    stats() {
      const o = this.overview;
      return [
        { label: "用户总数", icon: "user", value: o.user_total ?? "—" },
        { label: "正常/禁用", icon: "shield", value: `${o.user_active ?? "—"} / ${o.user_disabled ?? "—"}`, compact: true },
        { label: "物品总数", icon: "box", value: o.item_total ?? "—" },
        { label: "待办总数", icon: "list-check", value: o.todo_total ?? "—" },
        { label: "提醒总数", icon: "bell", value: o.reminder_total ?? "—" },
        { label: "历史记录", icon: "history", value: o.history_total ?? "—" },
        { label: "全局分类", icon: "dashboard", value: o.category_total ?? "—" },
        { label: "有效公告", icon: "megaphone", value: o.announcement_total ?? "—" },
      ];
    },
  },
  onShow() {
    if (!ensureAdmin()) return;
    this.refresh();
  },
  methods: {
    async refresh() {
      if (this.loading) return;
      this.loading = true;
      this.error = "";
      try {
        const data = await apiAdminOverview();
        this.overview = data || {};
      } catch (e) { this.error = "数据加载失败"; }
      finally { this.loading = false; }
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
.dashboard { position: relative; min-height: 100vh; padding: 26rpx 28rpx 60rpx; color: #354c3d; background: #f6f5f0; box-sizing: border-box; overflow-x: hidden; }
.dashboard-top-bg { position: absolute; top: 0; left: 0; width: 100%; height: 470rpx; z-index: 0; pointer-events: none; }
.welcome, .overview-card, .nav-card, .logout { position: relative; z-index: 1; }
.welcome { padding: 10rpx 4rpx 26rpx; }
.welcome-title { display: flex; align-items: center; gap: 12rpx; font-size: 40rpx; font-weight: 700; color: #283a30; line-height: 1.3; }
.welcome-bar { width: 8rpx; height: 38rpx; border-radius: 4rpx; background: $color-primary; }
.welcome-sub { margin-top: 10rpx; font-size: 23rpx; color: #7c887d; }
.overview-card, .nav-card { background: #fffefa; border-radius: 30rpx; padding: 26rpx 22rpx; margin-bottom: 26rpx; box-shadow: 0 8rpx 22rpx rgba(73,87,66,.05); }
.card-heading { display: flex; align-items: center; gap: 12rpx; font-size: 30rpx; font-weight: 600; color: #2f4134; margin-bottom: 22rpx; padding: 0 2rpx; }
.card-heading :deep(.app-icon) { width: 32rpx !important; height: 32rpx !important; }
.refresh-icon { margin-left: auto; width: 52rpx; height: 52rpx; display: flex; align-items: center; justify-content: center; }
.refresh-icon :deep(.app-icon) { width: 28rpx !important; height: 28rpx !important; }
.grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 18rpx 4rpx; }
.g { display: flex; flex-direction: column; align-items: center; text-align: center; min-width: 0; padding: 4rpx 0; }
.stat-icon { width: 58rpx; height: 58rpx; border-radius: 20rpx; background: #edf2e9; display: flex; align-items: center; justify-content: center; margin-bottom: 10rpx; }
.stat-icon :deep(.app-icon) { width: 32rpx !important; height: 32rpx !important; }
.num { font-size: 36rpx; line-height: 1.2; font-weight: 700; color: #354c3d; white-space: nowrap; }
.num.compact { font-size: 27rpx; line-height: 1.6; }
.label { margin-top: 6rpx; font-size: 20rpx; color: #7d8a7c; line-height: 1.3; white-space: nowrap; }
.nav-card { padding-bottom: 8rpx; }
.nav-row { display: flex; align-items: center; gap: 20rpx; padding: 22rpx 2rpx; min-height: 76rpx; box-sizing: border-box; }
.nav-row + .nav-row { border-top: 1rpx solid #efeee7; }
.cell-icon { width: 74rpx; height: 74rpx; flex-shrink: 0; display: flex; align-items: center; justify-content: center; background: #e9efe3; border-radius: 20rpx; }
.cell-icon :deep(.app-icon) { width: 42rpx !important; height: 42rpx !important; }
.nav-main { flex: 1; min-width: 0; }
.nav-title { font-size: 28rpx; font-weight: 600; line-height: 1.4; color: #2f3d33; overflow-wrap: anywhere; }
.nav-desc { font-size: 22rpx; color: #8a9082; margin-top: 6rpx; line-height: 1.4; }
.nav-row > :deep(.app-icon) { width: 30rpx !important; height: 30rpx !important; flex: 0 0 30rpx; }
.logout { display: flex; align-items: center; justify-content: center; gap: 14rpx; margin: 12rpx 4rpx 0; height: 92rpx; padding: 0; border-radius: 999rpx; background: #f7f8f1; color: #4e6c54; font-size: 29rpx; font-weight: 500; border: 2rpx solid #9fb59a; box-shadow: none; line-height: 1; }
.logout::after { border: none; }
.logout :deep(.app-icon) { width: 32rpx !important; height: 32rpx !important; }
.state { font-size: 25rpx; color: #7e8c79; padding: 16rpx 0; } .error { color: #ba7161; }
@media (max-width: 350px) { .num { font-size: 32rpx; } .num.compact { font-size: 24rpx; } .label { font-size: 19rpx; } .stat-icon { width: 52rpx; height: 52rpx; } }
@media (min-width: 600px) { .dashboard { max-width: 1000px; margin: auto; } }
</style>
