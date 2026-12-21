<template>
  <view class="login-page">
    <image class="leaf-decor" src="/static/illustrations/leaf-sprig-bottom.png" mode="aspectFit" aria-hidden="true" />
    <view class="hero">
      <image class="hero-img" src="/static/illustrations/login-hero.png" mode="aspectFit" />
      <view class="title">家庭生活助手</view>
      <view class="subtitle">记录物品 · 安排事务 · 不忘提醒</view>
    </view>

    <view class="card form">
      <view class="field"><view class="field-icon"><app-icon name="user" :size="40" /></view><input v-model="username" placeholder="用户名" /></view>
      <view class="field"><view class="field-icon"><app-icon name="shield" :size="40" /></view><input v-model="password" password placeholder="密码" @confirm="onLogin" /></view>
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
.login-page { min-height: 100vh; box-sizing: border-box; color: #284238; background: #f7f5ee; padding: 142rpx 0 120rpx; position: relative; overflow: hidden; }
/* 第二次效果图左下角叶片装饰：位于内容之下、波浪之上，不拦截交互。 */
.leaf-decor { position: absolute; left: -14rpx; bottom: 26rpx; width: 220rpx; height: 252rpx; z-index: 0; pointer-events: none; opacity: .96; }
.login-page::after { content: ''; position: absolute; left: -20%; bottom: -100rpx; width: 140%; height: 270rpx; border-radius: 50% 50% 0 0; background: #dde5d6; opacity: .65; pointer-events: none; }
.hero { text-align: center; padding: 0 0 66rpx; position: relative; z-index: 1; }
.hero-img { width: 640rpx; height: 267rpx; margin: 0 auto 22rpx; display: block; }
.title { font-size: 58rpx; line-height: 1.35; font-weight: 700; letter-spacing: 1rpx; }
.subtitle { margin-top: 14rpx; font-size: 30rpx; font-weight: 500; color: #5c6763; }
.form { margin: 0 42rpx; padding: 34rpx 30rpx; border: none; border-radius: 34rpx; background: #fff; box-shadow: 0 12rpx 30rpx rgba(58,74,56,.07); position: relative; z-index: 1; display: flex; flex-direction: column; gap: 28rpx; }
.field { display: flex; align-items: center; gap: 30rpx; padding: 0 32rpx; height: 90rpx; box-sizing: border-box; border-radius: 30rpx; background: #f4f6f3; }
.field input { flex: 1; min-width: 0; height: 100%; font-size: 30rpx; color: #35483c; }
/* 图标随登录字段缩放，局部覆盖尺寸，不改变首页或公共 Tabbar。 */
.field-icon { width: 40rpx; height: 40rpx; flex: 0 0 40rpx; display: flex; align-items: center; }
.field-icon :deep(.app-icon) { width: 40rpx !important; height: 40rpx !important; }
@media (min-width: 600px) { .field-icon { width: 22px; height: 22px; flex-basis: 22px; } .field-icon :deep(.app-icon) { width: 22px !important; height: 22px !important; } }
.btn-primary { margin-top: 6rpx; padding: 0; height: 88rpx; line-height: 88rpx; font-size: 36rpx; letter-spacing: 5rpx; border-radius: 30rpx; background: #5e866c; box-shadow: none; }
.row-links { display: flex; align-items: center; justify-content: space-between; margin-top: 6rpx; }
.link { flex: 1; color: #5e8068; font-size: 27rpx; font-weight: 500; text-align: center; }
.link + .link { border-left: 2rpx solid #eee; }
@media (min-width: 600px) { .hero, .form { max-width: 660rpx; margin-left: auto; margin-right: auto; } }
@media (max-height: 720px) { .login-page { padding-top: 50rpx; padding-bottom: 50rpx; } .hero { padding-bottom: 34rpx; } .hero-img { width: 500rpx; height: 209rpx; } .title { font-size: 48rpx; } }
@media (min-width: 600px) and (max-height: 760px) { .login-page { padding-top: 20px; } .hero-img { width: 330px; height: 137px; } .title { font-size: 30px; } .subtitle { font-size: 16px; } .hero { padding-bottom: 24px; } .form { width: 430px; padding: 22px; gap: 16px; } .field { height: 54px; border-radius: 18px; gap: 16px; padding: 0 20px; } .field input { font-size: 17px; } .btn-primary { height: 54px; line-height: 54px; font-size: 22px; border-radius: 18px; } .link { font-size: 16px; } }
</style>
