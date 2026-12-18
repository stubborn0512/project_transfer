<template>
  <view class="page register-page">
    <image class="hero-img" src="/static/illustrations/register-hero.png" mode="aspectFit" />
    <view class="card form">
      <view class="head">
        <view class="t1">创建账号</view>
        <view class="t2">注册后自动创建您的独立家庭空间</view>
      </view>
      <input class="input" v-model="username" placeholder="用户名（3-32位字母数字）" />
      <input class="input" v-model="nickname" placeholder="昵称（选填）" />
      <input class="input" v-model="password" password placeholder="密码（至少6位）" />
      <input class="input" v-model="confirm" password placeholder="确认密码" />
      <button class="btn-primary" :disabled="loading" @click="onRegister">
        {{ loading ? "注册中…" : "注 册" }}
      </button>
      <view class="back" @click="goBack">已有账号？返回登录</view>
    </view>
  </view>
</template>

<script>
import { apiRegister } from "../../api";
import { setToken, saveUser } from "../../api/request";

export default {
  data() {
    return { username: "", nickname: "", password: "", confirm: "", loading: false };
  },
  methods: {
    async onRegister() {
      const u = this.username.trim();
      if (!u || u.length < 3) return uni.showToast({ title: "用户名至少3个字符", icon: "none" });
      if (this.password.length < 6) return uni.showToast({ title: "密码至少6位", icon: "none" });
      if (this.password !== this.confirm) return uni.showToast({ title: "两次密码不一致", icon: "none" });
      this.loading = true;
      try {
        const data = await apiRegister({
          username: u,
          password: this.password,
          nickname: this.nickname.trim() || undefined,
        });
        setToken(data.access_token);
        saveUser(data.user);
        uni.showToast({ title: "注册成功", icon: "success" });
        setTimeout(() => uni.switchTab({ url: "/pages/home/home" }), 600);
      } catch (e) {
        // 统一错误提示
      } finally {
        this.loading = false;
      }
    },
    goBack() {
      uni.navigateBack();
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.register-page { padding-top: 48rpx; }
.hero-img { width: 260rpx; height: 260rpx; margin: 0 auto 16rpx; display: block; }
.form { margin: 0 48rpx; display: flex; flex-direction: column; gap: 26rpx; }
.head {
  padding-bottom: 8rpx;
  .t1 { font-size: $fs-title; font-weight: 600; }
  .t2 { margin-top: 10rpx; font-size: $fs-sub; color: $color-text-sub; }
}
.back { text-align: center; color: $color-primary; font-size: $fs-sub; }
</style>
