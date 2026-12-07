<template>
  <view class="page users-page">
    <view class="search-bar">
      <input class="input" v-model="keyword" placeholder="搜索用户名/昵称/手机号" @confirm="reload" />
      <view class="btn" @click="reload">搜索</view>
    </view>

    <view class="user-card" v-for="u in list" :key="u.id">
      <view class="main">
        <view class="name">{{ u.nickname || u.username }} <text class="sub">@{{ u.username }}</text></view>
        <view class="meta">
          <text class="tag" :class="{ danger: u.status === 'DISABLED' }">
            {{ u.status === "DISABLED" ? "已禁用" : u.role === "ADMIN" ? "管理员" : "正常" }}
          </text>
          <text class="time">注册于 {{ formatDate(u.created_at) }}</text>
        </view>
      </view>
      <view class="actions" v-if="u.role !== 'ADMIN'">
        <view class="mini-btn danger" v-if="u.status === 'ACTIVE'" @click="toggleStatus(u, 'DISABLED')">禁用</view>
        <view class="mini-btn" v-else @click="toggleStatus(u, 'ACTIVE')">启用</view>
        <view class="mini-btn" @click="resetPassword(u)">重置密码</view>
      </view>
    </view>
    <view v-if="!list.length" class="empty">没有找到用户</view>
  </view>
</template>

<script>
import { apiAdminUsers, apiAdminUserStatus, apiAdminResetPassword } from "../../api";
import { formatDate } from "../../utils/format";
import { ensureAdmin } from "../../utils/auth";

export default {
  data() {
    return { keyword: "", list: [], total: 0, page: 1 };
  },
  onShow() {
    if (!ensureAdmin()) return;
    this.reload();
  },
  methods: {
    formatDate,
    async reload() {
      const data = await apiAdminUsers({ page: 1, page_size: 50, keyword: this.keyword });
      this.list = data.list;
      this.total = data.total;
    },
    toggleStatus(u, status) {
      uni.showModal({
        title: status === "DISABLED" ? "禁用账号" : "启用账号",
        content: status === "DISABLED"
          ? `禁用后「${u.username}」将立即无法登录，确定继续？`
          : `确定启用「${u.username}」？`,
        success: async (res) => {
          if (!res.confirm) return;
          await apiAdminUserStatus(u.id, status);
          uni.showToast({ title: "操作成功", icon: "success" });
          this.reload();
        },
      });
    },
    resetPassword(u) {
      uni.showModal({
        title: "重置密码",
        content: `将为「${u.username}」生成临时密码，确定继续？`,
        success: async (res) => {
          if (!res.confirm) return;
          const data = await apiAdminResetPassword(u.id);
          uni.showModal({
            title: "临时密码",
            content: `用户名：${data.username}\n临时密码：${data.temp_password}\n请通知用户首次登录后修改`,
            showCancel: false,
          });
        },
      });
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.users-page { padding: 24rpx 0 40rpx; }
.search-bar { display: flex; gap: 16rpx; padding: 0 $pad 20rpx; }
.search-bar .input { flex: 1; }
.btn {
  padding: 0 36rpx; line-height: 72rpx; background: $color-primary; color: #fff;
  border-radius: $radius; font-size: 26rpx;
}
.user-card {
  display: flex; align-items: center; margin: 0 $pad 20rpx; padding: 24rpx;
  background: #fff; border-radius: $radius-lg;
  box-shadow: 0 2rpx 12rpx rgba(94, 128, 104, 0.06);
}
.main { flex: 1; }
.name { font-size: 28rpx; font-weight: 500; .sub { font-size: 22rpx; color: $color-text-sub; font-weight: 400; } }
.meta { margin-top: 10rpx; display: flex; gap: 14rpx; align-items: center; }
.time { font-size: 22rpx; color: $color-text-sub; }
.actions { display: flex; flex-direction: column; gap: 10rpx; }
.mini-btn {
  font-size: 22rpx; color: $color-primary; border: 1rpx solid $color-primary;
  padding: 6rpx 20rpx; border-radius: 999rpx; text-align: center;
  &.danger { color: $color-danger; border-color: $color-danger; }
}
</style>
