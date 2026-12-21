<template>
  <view class="page dashboard">
    <view class="section-heading"><text>数据概览</text><app-icon name="refresh" :size="32" @click="refresh" /></view>
    <view class="state" v-if="loading">正在加载数据…</view>
    <view class="state error" v-else-if="error" @click="refresh">{{ error }} · 点击重试</view>
    <view class="grid">
      <view class="g" v-for="s in stats" :key="s.label">
        <view class="stat-head"><view class="stat-icon"><app-icon :name="s.icon" :size="34" /></view><text class="label">{{ s.label }}</text></view>
        <view class="num">{{ s.value }}</view>
      </view>
    </view>
    <view class="section-heading">功能导航</view>
    <view class="navigation-card">
      <view class="nav-row" v-for="n in navigation" :key="n.url" @click="go(n.url)">
        <view class="cell-icon"><app-icon :name="n.icon" :size="44" /></view>
        <view class="nav-main"><view class="nav-title">{{ n.label }}</view><view class="nav-desc">{{ n.desc }}</view></view>
        <app-icon name="chevron-right" :size="30" color="grey" />
      </view>
    </view>
    <button class="logout" @click="onLogout"><app-icon name="logout" :size="32" color="danger" /><text>退出管理员登录</text></button>
    <view class="footer">家庭生活助手 · 管理控制台</view>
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
      { label: "用户管理", desc: "查看用户、管理账号状态与密码", icon: "users", url: "/pages/admin/users" },
      { label: "物品分类管理", desc: "维护全局物品分类", icon: "tag", url: "/pages/admin/categories" },
      { label: "系统数据管理", desc: "数据备份、安全清理与操作日志", icon: "settings", url: "/pages/admin/system" },
      { label: "全局公告维护", desc: "发布与管理系统公告", icon: "megaphone", url: "/pages/admin/notices" },
    ] };
  },
  computed: {
    stats() {
      const o = this.overview;
      return [
        { label: "用户总数", icon: "users", value: o.user_total ?? "—" },
        { label: "正常 / 禁用", icon: "user", value: `${o.user_active ?? "—"} / ${o.user_disabled ?? "—"}` },
        { label: "物品总数", icon: "box", value: o.item_total ?? "—" },
        { label: "待办总数", icon: "calendar-check", value: o.todo_total ?? "—" },
        { label: "提醒总数", icon: "bell", value: o.reminder_total ?? "—" },
        { label: "历史记录", icon: "history", value: o.history_total ?? "—" },
        { label: "全局分类", icon: "tag", value: o.category_total ?? "—" },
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
        this.overview = await apiAdminOverview();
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
.dashboard { padding: 32rpx 32rpx 44rpx; color: #354c3d; background: #f6f5f0; }
.section-heading { display: flex; align-items: center; justify-content: space-between; font-size: 32rpx; font-weight: 600; margin-bottom: 24rpx; }
.grid { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 20rpx; margin-bottom: 38rpx; }
.g { padding: 24rpx 26rpx; min-height: 150rpx; box-sizing: border-box; background: #fefdf9; border-radius: 28rpx; border: 2rpx solid #fff; box-shadow: 0 6rpx 18rpx rgba(73,87,66,.06); }
.stat-head { display: flex; align-items: center; gap: 12rpx; }
.stat-icon { width: 44rpx; height: 44rpx; border-radius: 14rpx; background: #edf1e7; display: flex; align-items: center; justify-content: center; }
.label { font-size: 25rpx; color: #687564; }
.num { margin: 12rpx 0 0 4rpx; font-size: 46rpx; line-height: 1.2; font-weight: 600; color: #4b7255; }
.navigation-card { border-radius: 28rpx; background: #fffefa; padding: 0 26rpx; box-shadow: 0 6rpx 20rpx rgba(62,75,53,.05); }
.nav-row { display: flex; align-items: center; gap: 22rpx; padding: 24rpx 0; min-height: 76rpx; }
.nav-row + .nav-row { border-top: 1rpx solid #edece4; }
.cell-icon { width: 76rpx; height: 76rpx; flex-shrink: 0; display: flex; align-items: center; justify-content: center; background: #e8eee1; border-radius: 22rpx; }
.nav-main { flex: 1; min-width: 0; }
.nav-title { font-size: 30rpx; font-weight: 500; }
.nav-desc { font-size: 23rpx; color: #8a9082; margin-top: 8rpx; }
.logout { display: flex; align-items: center; justify-content: center; gap: 14rpx; margin-top: 28rpx; height: 88rpx; padding: 0; border-radius: 26rpx; background: #fffdf9; color: #b57b63; font-size: 28rpx; box-shadow: 0 5rpx 16rpx rgba(75,73,59,.04); }
.logout::after { border: none; }
.footer { text-align: center; margin-top: 38rpx; font-size: 22rpx; color: #a2a798; }
.state { font-size: 25rpx; color: #7e8c79; padding: 20rpx 0; }.error { color: #ba7161; }
@media (min-width: 600px) { .dashboard { max-width: 1000px; margin: auto; } .grid { grid-template-columns: repeat(4,minmax(0,1fr)); } }
</style>
