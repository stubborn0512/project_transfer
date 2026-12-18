<template>
  <view class="admin-login">
    <view class="hero">
      <image class="admin-logo" src="/static/illustrations/admin-shield-logo.png" mode="aspectFit" />
      <view class="title">管理控制台</view>
      <view class="subtitle">管理员账号登录 · 与用户端权限隔离</view>
    </view>
    <view class="card form">
      <input class="input" v-model="username" placeholder="管理员账号" />
      <input class="input" v-model="password" password placeholder="密码" />
      <button class="btn-primary" :disabled="loading" @click="onLogin">
        {{ loading ? "登录中…" : "登 录" }}
      </button>
      <view class="back" @click="goUserLogin">返回用户端登录</view>
    </view>
  </view>
</template>

<script>
import { apiLogin } from "../../api";
import { setToken, saveUser, isLoggedIn, getUser } from "../../api/request";
import AppIcon from "../../components/app-icon/app-icon.vue";

export default {
  components: { AppIcon },
  data() {
    return { username: "", password: "", loading: false };
  },
  onShow() {
    const u = getUser();
    if (isLoggedIn() && u && u.role === "ADMIN") {
      uni.navigateTo({ url: "/pages/admin/dashboard" });
    }
  },
  methods: {
    async onLogin() {
      this.loading = true;
      try {
        const data = await apiLogin({ username: this.username.trim(), password: this.password });
        if (data.user.role !== "ADMIN") {
          uni.showToast({ title: "该账号不是管理员", icon: "none" });
          return;
        }
        setToken(data.access_token);
        saveUser(data.user);
        uni.redirectTo({ url: "/pages/admin/dashboard" });
      } catch (e) {
      } finally {
        this.loading = false;
      }
    },
    goUserLogin() {
      uni.navigateBack();
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.admin-login {
  min-height: 100vh;
  background: $color-bg;
  padding-top: 140rpx;
}
.hero { text-align: center; padding: 40rpx 0 70rpx; }
.admin-logo { width: 176rpx; height: 176rpx; margin: 0 auto 24rpx; display: block; }
.logo-ring {
  width: 152rpx; height: 152rpx; margin: 0 auto 30rpx;
  border-radius: 50%;
  background: linear-gradient(160deg, $color-primary-dark 0%, #35493C 100%);
  display: flex; align-items: center; justify-content: center;
  box-shadow: $shadow-primary;
}
.title { font-size: $fs-display; font-weight: 600; }
.subtitle { margin-top: 14rpx; font-size: $fs-sub; color: $color-text-sub; }
.form { margin: 0 48rpx; display: flex; flex-direction: column; gap: 26rpx; }
.back { text-align: center; color: $color-primary; font-size: $fs-sub; }
</style>
