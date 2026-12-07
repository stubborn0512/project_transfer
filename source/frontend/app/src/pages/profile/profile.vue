<template>
  <view class="page profile-page">
    <!-- 个人信息区 -->
    <view class="card user-card">
      <view class="avatar">{{ (nickname || "?").slice(0, 1) }}</view>
      <view class="user-main">
        <view class="user-name">{{ nickname }}</view>
        <view class="user-sub">{{ username }} · {{ spaceName }}</view>
      </view>
    </view>

    <!-- 账户安全 -->
    <view class="section-title">账户安全</view>
    <view class="card">
      <view class="cell" @click="showChangePassword">
        <text>修改密码</text><text class="arrow">›</text>
      </view>
      <view class="cell" @click="showEditProfile">
        <text>修改昵称</text><text class="arrow">›</text>
      </view>
    </view>

    <!-- 数据与服务 -->
    <view class="section-title">数据与服务</view>
    <view class="card">
      <view class="cell" @click="goBackup">
        <text>数据备份恢复</text><text class="arrow">›</text>
      </view>
      <view class="cell" @click="goReminders">
        <text>提醒中心</text><text class="arrow">›</text>
      </view>
      <view class="cell" @click="goStats">
        <text>数据统计</text><text class="arrow">›</text>
      </view>
    </view>

    <!-- 退出 -->
    <view class="card">
      <button class="btn-ghost danger full" @click="onLogout">退出登录</button>
    </view>
  </view>
</template>

<script>
import { apiChangePassword, apiUpdateProfile, apiLogout, apiMySpace } from "../../api";
import { getUser, saveUser, clearAuth } from "../../api/request";

export default {
  data() {
    return { spaceName: "" };
  },
  computed: {
    user() { return getUser() || {}; },
    nickname() { return this.user.nickname || this.user.username || ""; },
    username() { return this.user.username || ""; },
  },
  onShow() {
    this.loadSpace();
  },
  methods: {
    async loadSpace() {
      try {
        const space = await apiMySpace();
        this.spaceName = `${space.name}（物品 ${space.item_count} / 待办 ${space.todo_count}）`;
      } catch (e) {}
    },
    showChangePassword() {
      // 两步：输入原密码 → 输入新密码
      uni.showModal({
        title: "修改密码",
        editable: true,
        placeholderText: "第一步：输入原密码",
        success: (r1) => {
          if (!r1.confirm || !r1.content) return;
          uni.showModal({
            title: "修改密码",
            editable: true,
            placeholderText: "第二步：输入新密码（至少6位）",
            success: async (r2) => {
              if (!r2.confirm) return;
              const pwd = (r2.content || "").trim();
              if (pwd.length < 6) return uni.showToast({ title: "密码至少6位", icon: "none" });
              try {
                await apiChangePassword({ old_password: r1.content, new_password: pwd });
                uni.showToast({ title: "密码已修改，请重新登录", icon: "none" });
                clearAuth();
                setTimeout(() => uni.reLaunch({ url: "/pages/login/login" }), 1000);
              } catch (e) {}
            },
          });
        },
      });
    },
    showEditProfile() {
      uni.showModal({
        title: "修改昵称",
        editable: true,
        placeholderText: "输入新昵称",
        success: async (res) => {
          if (!res.confirm) return;
          const data = await apiUpdateProfile({ nickname: (res.content || "").trim() });
          saveUser(data);
          uni.showToast({ title: "已保存", icon: "success" });
        },
      });
    },
    goBackup() { uni.navigateTo({ url: "/pages/backup/backup" }); },
    goReminders() { uni.navigateTo({ url: "/pages/reminders/reminders" }); },
    goStats() { uni.navigateTo({ url: "/pages/stats/stats" }); },
    onLogout() {
      uni.showModal({
        title: "退出登录",
        content: "确定退出当前账号吗？",
        success: async (res) => {
          if (!res.confirm) return;
          try { await apiLogout(); } catch (e) {}
          clearAuth();
          uni.reLaunch({ url: "/pages/login/login" });
        },
      });
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.profile-page { padding: 24rpx 0 40rpx; }
.user-card { display: flex; align-items: center; gap: 24rpx; }
.avatar {
  width: 110rpx; height: 110rpx; line-height: 110rpx; text-align: center;
  background: $color-primary; color: #fff; border-radius: 50%; font-size: 44rpx;
}
.user-name { font-size: 34rpx; font-weight: 600; }
.user-sub { margin-top: 8rpx; font-size: 24rpx; color: $color-text-sub; }
.cell {
  display: flex; justify-content: space-between; align-items: center;
  padding: 24rpx 0; border-bottom: 1rpx solid $color-line;
  &:last-child { border-bottom: none; }
  .arrow { color: $color-text-sub; font-size: 32rpx; }
}
.full { width: 100%; }
.danger { color: $color-danger; border-color: $color-danger; }
</style>
