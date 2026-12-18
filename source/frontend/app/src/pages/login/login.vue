<template>
  <view class="login-page">
    <view class="hero">
      <image class="hero-img" src="/static/illustrations/login-hero.png" mode="aspectFit" />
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
import AppIcon from "../../components/app-icon/app-icon.vue";

export default {
  components: { AppIcon },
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
        // 设计裁决：管理员登录成功后直接进入管理控制台（管理员不使用家庭业务页面）
        const target = data.user.role === "ADMIN" ? "/pages/admin/dashboard" : "/pages/home/home";
        const jump = data.user.role === "ADMIN" ? () => uni.reLaunch({ url: target })
                                               : () => uni.switchTab({ url: target });
        setTimeout(jump, 600);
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
  padding-top: 72rpx;
}
.hero-img {
  width: 300rpx;
  height: 300rpx;
  margin: 0 auto 12rpx;
  display: block;
}
.hero {
  text-align: center;
  padding: 40rpx 0 80rpx;
}
.logo-ring {
  width: 152rpx;
  height: 152rpx;
  margin: 0 auto 32rpx;
  border-radius: 50%;
  background: linear-gradient(160deg, $color-primary 0%, $color-primary-dark 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: $shadow-primary;
}
.title {
  font-size: $fs-display;
  font-weight: 600;
  color: $color-text;
  letter-spacing: 4rpx;
}
.subtitle {
  margin-top: 16rpx;
  font-size: $fs-sub;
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
  font-size: $fs-sub;
}
</style>
