<template>
  <view class="admin-login">
    <image class="admin-bg" src="/static/illustrations/admin-login-bg.png" mode="aspectFill" aria-hidden="true" />
    <view class="hero">
      <image class="admin-logo" src="/static/illustrations/admin-shield-logo.png" mode="aspectFit" />
      <view class="title">管理控制台</view>
      <view class="hero-divider"><view class="divider-line" /><app-icon name="shield" :size="28" /><view class="divider-line" /></view>
      <view class="subtitle">管理员账号登录，与用户端权限隔离</view>
    </view>
    <view class="card form">
      <view class="field"><app-icon name="user" :size="40" /><input v-model="username" placeholder="管理员账号" /></view>
      <view class="field"><app-icon name="shield" :size="40" /><input v-model="password" password placeholder="密码" @confirm="onLogin" /></view>
      <button class="btn-primary" :disabled="loading" @click="onLogin">
        {{ loading ? "登录中…" : "登 录" }}
      </button>
    </view>
    <view class="back" @click="goUserLogin"><text>返回用户端登录</text><app-icon name="chevron-right" :size="28" /></view>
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
      if (this.loading) return;
      if (!this.username.trim() || !this.password) return uni.showToast({ title: "请输入管理员账号和密码", icon: "none" });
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
      uni.reLaunch({ url: "/pages/login/login" });
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";
/* 第二次效果图：奶油底斜向光带 + 底部浅绿波浪 + 右下极淡房屋剪影作整页背景，内容置于上层。 */
.admin-login { position: relative; overflow: hidden; min-height: 100vh; box-sizing: border-box; background: #f6f4ee; color: #294a39; padding: 222rpx 0 100rpx; }
.admin-bg { position: absolute; top: 0; left: 0; width: 100%; height: 100%; z-index: 0; pointer-events: none; opacity: .98; }
.hero, .form, .back { position: relative; z-index: 1; }
.hero { text-align: center; padding: 0 0 54rpx; }
.admin-logo { width: 200rpx; height: 200rpx; margin: 0 auto 38rpx; display: block; border-radius: 50%; box-shadow: 0 12rpx 30rpx rgba(78, 108, 84, 0.14); }
.title { font-size: 52rpx; font-weight: 700; }
.hero-divider { display: flex; align-items: center; justify-content: center; gap: 20rpx; margin: 22rpx auto 0; width: 310rpx; }
.divider-line { flex: 1; height: 2rpx; background: #a5b6a7; }
.hero-divider :deep(.app-icon) { width: 28rpx !important; height: 28rpx !important; flex: 0 0 28rpx; }
.subtitle { margin-top: 18rpx; font-size: 25rpx; color: #787d71; }
.form { margin: 0 34rpx; padding: 38rpx 32rpx 34rpx; display: flex; flex-direction: column; gap: 28rpx; border: none; border-radius: 36rpx; background: #fffefa; box-shadow: 0 10rpx 34rpx rgba(64,76,55,.07); }
.field { display: flex; align-items: center; gap: 28rpx; height: 94rpx; padding: 0 28rpx; background: #f4f5f0; border-radius: 26rpx; }
.field input { flex: 1; min-width: 0; height: 100%; font-size: 30rpx; }
/* 只修管理员登录页，不改变公共图标组件及首页。 */
.field :deep(.app-icon) { width: 40rpx !important; height: 40rpx !important; flex: 0 0 40rpx; }
.back :deep(.app-icon) { width: 28rpx !important; height: 28rpx !important; flex: 0 0 28rpx; }
@media (min-width: 600px) { .field :deep(.app-icon) { width: 22px !important; height: 22px !important; flex-basis: 22px; } .back :deep(.app-icon) { width: 16px !important; height: 16px !important; flex-basis: 16px; } }
.btn-primary { margin-top: 4rpx; padding: 0; height: 92rpx; line-height: 92rpx; font-size: 36rpx; letter-spacing: 4rpx; border-radius: 26rpx; background: #587962; box-shadow: 0 6rpx 16rpx rgba(61,86,65,.12); }
.back { display: flex; align-items: center; justify-content: center; gap: 8rpx; color: #68816d; font-size: 26rpx; min-height: 88rpx; margin: 8rpx 34rpx 0; }
@media (min-width: 600px) { .hero-divider { width: 180px; gap: 12px; margin-top: 12px; } .hero-divider :deep(.app-icon) { width: 16px !important; height: 16px !important; flex-basis: 16px; } .back { min-height: 44px; margin-top: 8px; } }
@media (min-width: 600px) { .hero,.form { max-width: 650rpx; margin-left: auto; margin-right: auto; } }
@media (max-height: 740px) { .admin-login { padding-top: 80rpx; } .admin-logo { width: 150rpx; height: 150rpx; margin-bottom: 24rpx; } .hero { padding-bottom: 38rpx; } }
@media (min-width: 600px) and (max-height: 760px) { .admin-login { padding-top: 30px; } .admin-logo { width: 100px; height: 100px; margin-bottom: 20px; } .title { font-size: 30px; } .subtitle { font-size: 15px; margin-top: 10px; } .hero { padding-bottom: 24px; } .form { width: 430px; padding: 24px; gap: 18px; } .field { height: 54px; border-radius: 18px; padding: 0 20px; gap: 16px; } .field input { font-size: 17px; } .btn-primary { height: 54px; line-height: 54px; font-size: 22px; border-radius: 18px; } .back { font-size: 16px; } }
</style>
