<template>
  <view class="login-page">
    <view class="hero">
      <view class="logo-circle">家</view>
      <view class="title">家庭生活助手</view>
      <view class="subtitle">记录物品 · 安排事务 · 不忘提醒</view>
    </view>

    <view class="card form">
      <input class="input" v-model="username" placeholder="用户名" />
      <input class="input" v-model="password" password placeholder="密码" />
      <button class="btn-primary" :class="{ disabled: loading }" @click="onLogin" :disabled="loading">
        {{ loading ? "登录中…" : "登 录" }}
      </button>
      <view class="row-links">
        <text class="link" @click="goRegister">没有账号？去注册</text>
        <text class="link" @click="goAdmin">管理员入口</text>
      </view>
    </view>
  </view>
</template>

<script>
import { apiLogin } from "../../api";
import { setToken, saveUser, isLoggedIn } from "../../api/request";

export default {
  data() {
    return { username: "", password: "", loading: false };
  },
  onShow() {
    if (isLoggedIn()) {
      uni.switchTab({ url: "/pages/home/home" });
    }
  },
  methods: {
    async onLogin() {
      if (!this.username.trim() || !this.password) {
        uni.showToast({ title: "请输入用户名和密码", icon: "none" });
        return;
      }
      this.loading = true;
      try {
        const data = await apiLogin({ username: this.username.trim(), password: this.password });
        setToken(data.access_token);
        saveUser(data.user);
        uni.showToast({ title: "登录成功", icon: "success" });
        setTimeout(() => uni.switchTab({ url: "/pages/home/home" }), 600);
      } catch (e) {
        // 错误提示由 request 统一处理（禁用账号/密码错误等）
      } finally {
        this.loading = false;
      }
    },
    goRegister() {
      uni.navigateTo({ url: "/pages/register/register" });
    },
    goAdmin() {
      uni.navigateTo({ url: "/pages/admin/login" });
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.login-page {
  min-height: 100vh;
  background: $color-bg;
  padding-top: 140rpx;
}
.hero {
  text-align: center;
  padding: 60rpx 0 80rpx;
}
.logo-circle {
  width: 140rpx;
  height: 140rpx;
  line-height: 140rpx;
  margin: 0 auto 30rpx;
  border-radius: 50%;
  background: $color-primary;
  color: #fff;
  font-size: 64rpx;
}
.title {
  font-size: 44rpx;
  font-weight: 600;
  color: $color-text;
  letter-spacing: 4rpx;
}
.subtitle {
  margin-top: 16rpx;
  font-size: 26rpx;
  color: $color-text-sub;
}
.form {
  margin: 0 48rpx;
  display: flex;
  flex-direction: column;
  gap: 28rpx;
}
.row-links {
  display: flex;
  justify-content: space-between;
  margin-top: 8rpx;
}
.link {
  color: $color-primary;
  font-size: 26rpx;
}
</style>
