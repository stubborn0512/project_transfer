<template>
  <view class="page users-page">
    <view class="search-bar">
      <view class="search-box">
        <app-icon name="search" :size="32" color="grey" />
        <input class="search-input" v-model="keyword" placeholder="搜索用户名/昵称/手机号" @confirm="reload" />
      </view>
      <view class="btn" @click="reload">搜索</view>
    </view>

    <view class="user-card" v-for="u in list" :key="u.id">
      <image class="avatar-img" src="/static/illustrations/default-avatar.png" mode="aspectFill" />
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
    <view class="card" v-if="!list.length">
      <empty-state image="/static/illustrations/admin-users-empty.png" icon="users" title="没有找到用户" />
    </view>
  </view>
</template>

<script>
import { apiAdminUsers, apiAdminUserStatus, apiAdminResetPassword } from "../../api";
import { formatDate } from "../../utils/format";
import { ensureAdmin } from "../../utils/auth";
import AppIcon from "../../components/app-icon/app-icon.vue";
import EmptyState from "../../components/empty-state/empty-state.vue";

export default {
  components: { AppIcon, EmptyState },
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

.users-page { padding: 16rpx 0 48rpx; }
.search-bar {
  display: flex; align-items: center; gap: 16rpx; padding: 8rpx $pad 24rpx;
}
.search-box {
  flex: 1; display: flex; align-items: center; gap: 12rpx;
  background: $color-card; border-radius: $radius-full;
  padding: 0 28rpx; height: 76rpx;
  box-shadow: $shadow-card;
  .search-input { flex: 1; font-size: $fs-sub; }
}
.btn {
  padding: 0 34rpx; height: 76rpx; line-height: 76rpx;
  background: $color-primary; color: #fff;
  border-radius: $radius-full; font-size: $fs-sub; font-weight: 500;
}
.user-card {
  display: flex; align-items: center; gap: 20rpx; margin: 0 $pad 20rpx; padding: 26rpx;
  background: $color-card; border-radius: $radius-lg;
  box-shadow: $shadow-card; box-sizing: border-box;
}
.avatar-img { width: 84rpx; height: 84rpx; flex-shrink: 0; border-radius: 50%; border: 3rpx solid #FFFFFF; box-shadow: $shadow-clay-tile; }
.avatar {
  width: 84rpx; height: 84rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  background: $color-primary-bg; color: $color-primary;
  border-radius: 50%; font-size: 34rpx; font-weight: 600;
}
.main { flex: 1; min-width: 0; }
.name {
  font-size: $fs-body; font-weight: 500;
  .sub { font-size: $fs-caption; color: $color-text-sub; font-weight: 400; }
}
.meta { margin-top: 10rpx; display: flex; gap: 14rpx; align-items: center; }
.time { font-size: $fs-caption; color: $color-text-sub; }
.actions { display: flex; flex-direction: column; gap: 12rpx; }
</style>
