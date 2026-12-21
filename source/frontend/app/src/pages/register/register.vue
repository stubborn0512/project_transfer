<template>
  <view class="page register-page">
    <image class="leaf-decor" src="/static/illustrations/leaf-sprig-bottom.png" mode="aspectFit" aria-hidden="true" />
    <view class="brand"><app-icon name="home" :size="44" /><text>家庭生活助手</text></view>
    <view class="head">
      <view class="t1">创建账号</view>
      <view class="t2">注册后自动创建您的家庭空间</view>
      <image class="hero-img" src="/static/illustrations/register-hero.png" mode="aspectFit" />
    </view>
    <view class="card form">
      <view class="field"><app-icon name="user" :size="38" /><input v-model="username" placeholder="用户名（3-32位字母数字）" /></view>
      <view class="field"><app-icon name="edit" :size="38" /><input v-model="nickname" placeholder="昵称（选填）" /></view>
      <view class="field"><app-icon name="shield" :size="38" /><input v-model="password" password placeholder="密码（至少6位）" /></view>
      <view class="field"><app-icon name="shield" :size="38" /><input v-model="confirm" password placeholder="确认密码" @confirm="onRegister" /></view>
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
import AppIcon from "../../components/app-icon/app-icon.vue";

export default {
  components: { AppIcon },
  data() {
    return { username: "", nickname: "", password: "", confirm: "", loading: false };
  },
  methods: {
    async onRegister() {
      if (this.loading) return;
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
      uni.reLaunch({ url: "/pages/login/login" });
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";
.register-page { padding: 124rpx 0 100rpx; color: #3e5846; background: #f6f4ec; position: relative; overflow: hidden; }
.leaf-decor { position: absolute; left: -28rpx; bottom: 0; width: 300rpx; height: 340rpx; z-index: 0; pointer-events: none; opacity: .95; }
.register-page::after { content: ''; position: absolute; bottom: -90rpx; left: -15%; width: 130%; height: 240rpx; background: #dee3d6; border-radius: 60% 45% 0 0; opacity: .65; pointer-events: none; }
.brand { display: flex; align-items: center; gap: 12rpx; margin: 0 46rpx; color: #5e8068; font-size: 26rpx; font-weight: 600; }
.head { margin: 78rpx 46rpx 0; height: 222rpx; position: relative; z-index: 1; }
.t1 { font-size: 54rpx; font-weight: 700; }
.t2 { margin-top: 12rpx; font-size: 24rpx; color: #545d52; max-width: 330rpx; }
.hero-img { position: absolute; right: -34rpx; bottom: 14rpx; width: 380rpx; height: 290rpx; z-index: -1; }
.form { margin: 0 36rpx; padding: 56rpx 30rpx 38rpx; display: flex; flex-direction: column; gap: 22rpx; border-radius: 34rpx; border: none; background: #fdfcf9; box-shadow: 0 12rpx 26rpx rgba(66,74,54,.07); position: relative; z-index: 1; }
.field { display: flex; align-items: center; gap: 28rpx; height: 94rpx; padding: 0 30rpx; background: #f4f3ee; border-radius: 26rpx; }
.field input { flex: 1; min-width: 0; height: 100%; font-size: 28rpx; }
/* 页面内限定图标，避免 H5 按桌面窗口计算的内联 px 尺寸撑破输入框。 */
.brand :deep(.app-icon) { width: 44rpx !important; height: 44rpx !important; flex: 0 0 44rpx; }
.field :deep(.app-icon) { width: 38rpx !important; height: 38rpx !important; flex: 0 0 38rpx; }
@media (min-width: 600px) { .brand :deep(.app-icon) { width: 24px !important; height: 24px !important; flex-basis: 24px; } .field :deep(.app-icon) { width: 21px !important; height: 21px !important; flex-basis: 21px; } }
.btn-primary { margin-top: 20rpx; height: 88rpx; line-height: 88rpx; padding: 0; font-size: 36rpx; letter-spacing: 5rpx; border-radius: 44rpx; background: linear-gradient(#76917a,#597460); box-shadow: 0 9rpx 16rpx rgba(70,90,68,.12); }
.back { display: flex; align-items: center; gap: 22rpx; justify-content: center; margin-top: 20rpx; color: #5e8068; font-size: 28rpx; }
.back::before,.back::after { content: ''; flex: 1; height: 1rpx; background: #e8e8e0; }
@media (max-height: 740px) { .register-page { padding-top: 44rpx; } .head { margin-top: 30rpx; height: 180rpx; } .hero-img { width: 290rpx; height: 230rpx; } .form { padding-top: 30rpx; } }
@media (min-width: 600px) { .brand,.head { max-width: 620rpx; margin-left: auto; margin-right: auto; } .form { max-width: 640rpx; margin-left: auto; margin-right: auto; } }
@media (min-width: 600px) and (max-height: 760px) { .register-page { padding-top: 18px; } .brand { max-width: 430px; font-size: 16px; } .head { max-width: 430px; margin-top: 16px; height: 105px; } .t1 { font-size: 30px; } .t2 { font-size: 14px; max-width: 230px; } .hero-img { width: 170px; height: 145px; } .form { width: 430px; padding: 22px; gap: 12px; } .field { height: 48px; border-radius: 16px; padding: 0 16px; gap: 14px; } .field input { font-size: 15px; } .btn-primary { height: 48px; line-height: 48px; font-size: 22px; margin-top: 8px; } .back { font-size: 16px; margin-top: 6px; } }
</style>
