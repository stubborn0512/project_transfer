<template>
  <view class="page users-page">
    <view class="search-bar">
      <view class="search-box"><app-icon name="search" :size="34" color="grey" /><input class="search-input" v-model="keyword" placeholder="搜索用户名 / 昵称 / 手机号" @confirm="reload" /></view>
      <button class="btn" :disabled="loading" @click="reload">搜索</button>
    </view>
    <view class="list-heading"><text>用户列表</text><text class="count">共 {{ total }} 位用户</text></view>
    <view class="load-state error" v-if="actionError">{{ actionError }}</view>
    <view class="load-state" v-if="loading && !list.length">正在加载用户…</view>
    <view class="load-state error" v-else-if="error" @click="reload">{{ error }} · 点击重试</view>
    <view class="user-list" v-if="list.length">
      <view class="user-row" v-for="u in list" :key="u.id">
        <image class="avatar-img" :src="avatarSource(u)" mode="aspectFill" @error="onAvatarError(u)" />
        <view class="main">
          <view class="name">{{ u.nickname || u.username }}<text class="sub">@{{ u.username }}</text></view>
          <view class="meta">
            <text class="status" :class="{ danger: u.status === 'DISABLED', admin: u.role === 'ADMIN' }">{{ u.status === 'DISABLED' ? '已禁用' : u.role === 'ADMIN' ? '管理员' : '正常' }}</text>
            <text class="time">注册于 {{ formatDate(u.created_at) }}</text>
          </view>
        </view>
        <view class="actions" :class="{ busy: acting }" v-if="u.role !== 'ADMIN'">
          <view class="action-btn danger" v-if="u.status === 'ACTIVE'" @click="toggleStatus(u, 'DISABLED')">禁用</view>
          <view class="action-btn" v-else @click="toggleStatus(u, 'ACTIVE')">启用</view>
          <view class="action-btn" @click="resetPassword(u)">重置密码</view>
        </view>
        <text class="admin-pill" v-else>管理员</text>
      </view>
    </view>
    <view class="empty-card" v-if="!loading && !error && !list.length"><empty-state image="/static/illustrations/admin-users-empty.png" icon="users" title="没有找到用户" /></view>
    <view class="list-end" v-if="list.length">已加载 {{ list.length }} 位用户</view>
  </view>
</template>

<script>
import { apiAdminUsers, apiAdminUserStatus, apiAdminResetPassword } from "../../api";
import { formatDate } from "../../utils/format";
import config from "../../config";
import { ensureAdmin } from "../../utils/auth";
import AppIcon from "../../components/app-icon/app-icon.vue";
import EmptyState from "../../components/empty-state/empty-state.vue";

export default {
  components: { AppIcon, EmptyState },
  data() {
    return { keyword: "", list: [], total: 0, page: 1, loading: false, error: "", acting: false, actionError: "", avatarFailures: {} };
  },
  onShow() {
    if (!ensureAdmin()) return;
    this.reload();
  },
  methods: {
    formatDate,
    async reload() {
      if (this.loading) return;
      this.loading = true;
      this.error = "";
      try {
        const data = await apiAdminUsers({ page: 1, page_size: 50, keyword: this.keyword });
        this.list = data.list;
        this.total = data.total;
      } catch (e) { this.error = "用户加载失败"; }
      finally { this.loading = false; }
    },
    avatarSource(u) {
      const url = typeof u.avatar_url === "string" ? u.avatar_url.trim() : "";
      if (!url || this.avatarFailures[u.id] === url) return "/static/illustrations/default-avatar.png";
      if (/^https?:\/\//i.test(url)) return url;
      if (url.startsWith("/uploads/")) return config.UPLOAD_PREFIX + url;
      return "/static/illustrations/default-avatar.png";
    },
    onAvatarError(u) {
      const url = typeof u.avatar_url === "string" ? u.avatar_url.trim() : "";
      if (url && this.avatarFailures[u.id] !== url) this.avatarFailures = { ...this.avatarFailures, [u.id]: url };
    },
    confirmAction(options) {
      return new Promise((resolve, reject) => {
        uni.showModal({ ...options, success: res => resolve(!!res.confirm), fail: reject });
      });
    },
    async toggleStatus(u, status) {
      if (this.acting || u.role === "ADMIN") return;
      this.acting = true;
      this.actionError = "";
      const snapshot = { id: u.id, username: u.username, status };
      try {
        if (!await this.confirmAction({
          title: status === "DISABLED" ? "禁用账号" : "启用账号",
          content: status === "DISABLED"
            ? `禁用后「${snapshot.username}」将立即无法登录，确定继续？`
            : `确定启用「${snapshot.username}」？`,
        })) return;
        await apiAdminUserStatus(snapshot.id, snapshot.status);
        uni.showToast({ title: "操作成功", icon: "success" });
        await this.reload();
      } catch (e) { this.actionError = (e && e.message) || "账号状态修改失败，请重试"; }
      finally { this.acting = false; }
    },
    async resetPassword(u) {
      if (this.acting || u.role === "ADMIN") return;
      this.acting = true;
      this.actionError = "";
      const snapshot = { id: u.id, username: u.username };
      try {
        if (!await this.confirmAction({
          title: "重置密码",
          content: `将为「${snapshot.username}」生成临时密码，确定继续？`,
        })) return;
        const data = await apiAdminResetPassword(snapshot.id);
        if (!data || !data.username || !data.temp_password) throw new Error("密码响应无效，请核对操作日志");
        await this.confirmAction({
          title: "临时密码",
          content: `用户名：${data.username}\n临时密码：${data.temp_password}\n请通知用户首次登录后修改`,
          showCancel: false,
        });
      } catch (e) { this.actionError = (e && e.message) || "重置密码失败，请核对操作日志"; }
      finally { this.acting = false; }
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";
/* 参考第二次效果图：搜索在顶部，用户为单行紧凑管理列表，首屏尽量显示约 8 条。 */
.users-page { padding: 26rpx 28rpx 60rpx; background: #f6f5ef; color: #354837; }
.search-bar { display: flex; align-items: center; gap: 16rpx; margin-bottom: 24rpx; }
.search-box { flex: 1; min-width: 0; display: flex; align-items: center; gap: 12rpx; padding: 0 24rpx; height: 80rpx; border-radius: 40rpx; background: #fffdfa; box-shadow: 0 5rpx 16rpx rgba(73,85,58,.05); }
.search-input { flex: 1; min-width: 0; font-size: 24rpx; height: 100%; }
.btn { margin: 0; height: 80rpx; line-height: 80rpx; padding: 0 34rpx; border-radius: 40rpx; background: #5E8068; color: #fff; font-size: 26rpx; font-weight: 500; }
.btn::after { border: none; }
.list-heading { display: flex; align-items: center; justify-content: space-between; margin: 0 4rpx 14rpx; font-size: 25rpx; font-weight: 500; color: #6d7f69; }
.count { font-size: 22rpx; font-weight: 400; color: #919b8b; }
.user-list { background: #fffdfa; border-radius: 30rpx; padding: 2rpx 24rpx; box-shadow: 0 8rpx 22rpx rgba(73,85,58,.05); }
.user-row { display: flex; align-items: center; gap: 16rpx; padding: 20rpx 0; min-height: 112rpx; box-sizing: border-box; }
.user-row + .user-row { border-top: 1rpx solid #f1f0e9; }
.avatar-img { width: 84rpx; height: 84rpx; flex-shrink: 0; border-radius: 50%; background: #e9eede; }
.main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 10rpx; }
.name { font-size: 27rpx; font-weight: 600; line-height: 1.3; overflow-wrap: anywhere; }
.sub { margin-left: 8rpx; font-size: 21rpx; font-weight: 400; color: #9aa191; }
.meta { display: flex; align-items: center; flex-wrap: wrap; gap: 10rpx; }
.status { padding: 4rpx 14rpx; border-radius: 14rpx; background: #e9efdf; color: #5f7d58; font-size: 20rpx; line-height: 1.4; flex-shrink: 0; }
.status.danger { background: #f4e6dc; color: #b57f5c; }
.status.admin { background: #e2ebde; color: #527647; }
.time { font-size: 20rpx; color: #979e8f; line-height: 1.4; }
.actions { display: flex; flex-direction: column; gap: 10rpx; width: 132rpx; flex-shrink: 0; align-items: stretch; }
.actions.busy { opacity: .55; pointer-events: none; }
.action-btn { display: flex; align-items: center; justify-content: center; height: 48rpx; padding: 0 8rpx; border-radius: 14rpx; background: #fbfdf9; border: 1rpx solid #c2d2bb; color: #516c53; font-size: 21rpx; font-weight: 500; white-space: nowrap; }
.action-btn.danger { background: #fdf0ee; border-color: #f1c6bf; color: #c45b50; }
.admin-pill { flex-shrink: 0; padding: 6rpx 16rpx; border-radius: 14rpx; background: #e7efe2; color: #54734e; font-size: 21rpx; }
.empty-card { background: #fffefa; border-radius: 28rpx; }
.list-end { color: #9ba390; font-size: 23rpx; text-align: center; margin-top: 28rpx; }
.load-state { color: #7e8c79; font-size: 25rpx; padding: 20rpx 8rpx; } .error { color: #b87761; }
@media (min-width: 600px) { .users-page { max-width: 1000px; margin: auto; } }
</style>
