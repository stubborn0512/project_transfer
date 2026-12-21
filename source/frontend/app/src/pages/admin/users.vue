<template>
  <view class="page users-page">
    <view class="search-bar">
      <view class="search-box"><app-icon name="search" :size="34" color="grey" /><input class="search-input" v-model="keyword" placeholder="搜索用户名 / 昵称 / 手机号" @confirm="reload" /></view>
      <button class="btn" :disabled="loading" @click="reload">搜索</button>
    </view>
    <view class="list-heading"><text>用户列表</text><text class="count">共 {{ total }} 位用户</text></view>
    <view class="load-state error" v-if="actionError">{{ actionError }}</view>
    <view class="load-state" v-if="loading">正在加载用户…</view>
    <view class="load-state error" v-else-if="error" @click="reload">{{ error }} · 点击重试</view>
    <view class="user-card" v-for="u in list" :key="u.id">
      <view class="user-info">
        <image class="avatar-img" :src="avatarSource(u)" mode="aspectFill" @error="onAvatarError(u)" />
        <view class="main"><view class="name">{{ u.nickname || u.username }} <text class="sub">@{{ u.username }}</text></view><view class="time">注册于 {{ formatDate(u.created_at) }}</view></view>
        <text class="status" :class="{ danger: u.status === 'DISABLED', admin: u.role === 'ADMIN' }">{{ u.status === 'DISABLED' ? '已禁用' : u.role === 'ADMIN' ? '管理员' : '正常' }}</text>
      </view>
      <view class="actions" :class="{ busy: acting }" v-if="u.role !== 'ADMIN'">
        <view class="action-btn danger" v-if="u.status === 'ACTIVE'" @click="toggleStatus(u, 'DISABLED')"><app-icon name="x" :size="28" color="danger" />禁用账号</view>
        <view class="action-btn" v-else @click="toggleStatus(u, 'ACTIVE')"><app-icon name="check" :size="28" />启用账号</view>
        <view class="action-btn" @click="resetPassword(u)"><app-icon name="shield" :size="28" />重置密码</view>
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
.users-page { padding: 30rpx 30rpx 60rpx; background: #f6f5ef; color: #354837; }
.search-bar { display: flex; align-items: center; gap: 20rpx; margin-bottom: 36rpx; }
.search-box { flex: 1; min-width: 0; display: flex; align-items: center; gap: 16rpx; padding: 0 24rpx; height: 82rpx; border-radius: 26rpx; background: #fffdfa; box-shadow: 0 5rpx 16rpx rgba(73,85,58,.04); }
.search-input { flex: 1; min-width: 0; font-size: 24rpx; height: 100%; }
.btn { height: 82rpx; line-height: 82rpx; padding: 0 28rpx; border-radius: 24rpx; background: #62816a; color: #fff; font-size: 28rpx; }.btn::after { border: none; }
.list-heading { display: flex; align-items: center; justify-content: space-between; margin: 0 4rpx 24rpx; font-size: 30rpx; font-weight: 600; }.count { font-size: 24rpx; font-weight: 400; color: #87917f; }
.user-card { margin-bottom: 24rpx; padding: 28rpx 28rpx 24rpx; border-radius: 28rpx; background: #fffefa; box-shadow: 0 7rpx 18rpx rgba(77,84,60,.06); }
.user-info { display: flex; align-items: center; gap: 20rpx; }
.avatar-img { width: 86rpx; height: 86rpx; flex-shrink: 0; border-radius: 50%; background: #ecefdf; }
.main { flex: 1; min-width: 0; }.name { font-size: 30rpx; font-weight: 600; overflow-wrap: anywhere; }.sub { margin-left: 10rpx; font-size: 23rpx; font-weight: 400; color: #929887; }.time { margin-top: 10rpx; font-size: 22rpx; color: #909787; }
.status { padding: 8rpx 18rpx; border-radius: 18rpx; background: #e9efdf; color: #6c8760; font-size: 22rpx; flex-shrink: 0; }.status.danger { background: #f4ebe2; color: #b68c6c; }.status.admin { background: #e2ebde; color: #527647; }
.actions { display: flex; justify-content: flex-end; gap: 20rpx; margin-top: 24rpx; padding-top: 22rpx; border-top: 1rpx solid #eeede5; }.actions.busy { opacity: .55; pointer-events: none; }
.action-btn { display: flex; align-items: center; justify-content: center; gap: 10rpx; padding: 11rpx 18rpx; border-radius: 18rpx; background: #edf1e6; color: #6b8464; font-size: 23rpx; }.action-btn.danger { background: #f4ede4; color: #b8876b; }
.empty-card { background: #fffefa; border-radius: 28rpx; }.list-end { color: #9ba390; font-size: 24rpx; text-align: center; margin-top: 36rpx; }.load-state { color: #7e8c79; font-size: 25rpx; padding: 24rpx; }.error { color: #b87761; }
@media (min-width: 600px) { .users-page { max-width: 1000px; margin: auto; } }
</style>
