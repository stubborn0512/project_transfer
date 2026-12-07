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

    <prompt-form
      :visible="pwdVisible"
      title="修改密码"
      confirm-text="确认修改"
      :fields="pwdFields"
      @update:visible="pwdVisible = $event"
      @confirm="onPwdConfirm"
    />
    <prompt-form
      :visible="nickVisible"
      title="修改昵称"
      :fields="nickFields"
      @update:visible="nickVisible = $event"
      @confirm="onNickConfirm"
    />
  </view>
</template>

<script>
import { apiChangePassword, apiUpdateProfile, apiLogout } from "../../api";
import { request } from "../../api/request";
import { getUser, saveUser, clearAuth } from "../../api/request";
import PromptForm from "../../components/prompt-form/prompt-form.vue";

export default {
  components: { PromptForm },
  data() {
    return {
      spaceName: "",
      pwdVisible: false,
      pwdFields: [
        { key: "old", label: "原密码", type: "password", placeholder: "输入原密码" },
        { key: "new", label: "新密码", type: "password", placeholder: "至少 6 位" },
      ],
      nickVisible: false,
      nickFields: [{ key: "nickname", label: "新昵称", placeholder: "输入新昵称" }],
      userInfo: getUser() || {},
    };
  },
  computed: {
    user() { return this.userInfo || {}; },
    nickname() { return this.user.nickname || this.user.username || ""; },
    username() { return this.user.username || ""; },
  },
  onShow() {
    this.userInfo = getUser() || {};
    this.loadSpace();
  },
  methods: {
    async loadSpace() {
      try {
        // 静默请求：管理员账号本身没有家庭空间（404），不应弹错误提示
        const space = await request({ url: "/users/me/space", method: "GET", silent: true });
        this.spaceName = `${space.name}（物品 ${space.item_count} / 待办 ${space.todo_count}）`;
      } catch (e) {}
    },
    showChangePassword() {
      this.pwdVisible = true;
    },
    async onPwdConfirm(vals) {
      const oldPwd = (vals.old || "").trim();
      const newPwd = (vals.new || "").trim();
      if (!oldPwd) return uni.showToast({ title: "请输入原密码", icon: "none" });
      if (newPwd.length < 6) return uni.showToast({ title: "新密码至少 6 位", icon: "none" });
      try {
        await apiChangePassword({ old_password: oldPwd, new_password: newPwd });
        uni.showToast({ title: "密码已修改，请重新登录", icon: "none" });
        clearAuth();
        setTimeout(() => uni.reLaunch({ url: "/pages/login/login" }), 1200);
      } catch (e) {}
    },
    showEditProfile() {
      this.nickFields = [{ key: "nickname", label: "新昵称", value: this.nickname, placeholder: "输入新昵称" }];
      this.nickVisible = true;
    },
    async onNickConfirm(vals) {
      const nickname = (vals.nickname || "").trim();
      if (!nickname) return uni.showToast({ title: "昵称不能为空", icon: "none" });
      const data = await apiUpdateProfile({ nickname });
      saveUser(data);
      this.userInfo = getUser() || {};
      uni.showToast({ title: "已保存", icon: "success" });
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
