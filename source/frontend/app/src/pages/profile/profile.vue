<template>
  <view class="page profile-page">
    <view class="profile-hero">
      <image class="profile-top-bg" src="/static/illustrations/profile-top-bg.png" mode="aspectFit" aria-hidden="true" />
      <image class="profile-sprig" src="/static/illustrations/profile-leaf-sprig.png" mode="aspectFit" aria-hidden="true" />
      <view class="card user-card">
        <view class="user-row">
          <image v-if="avatarUrl && !avatarFailed" class="avatar-img" :src="avatarUrl" mode="aspectFill" @error="avatarFailed = true" />
          <image v-else class="avatar-img avatar-default" src="/static/illustrations/default-avatar.png" mode="aspectFill" />
          <view class="user-main">
            <view class="user-name">{{ nickname }}</view><view class="user-sub">{{ username }}</view>
            <view class="user-space" @click="goSpace"><app-icon name="home" :size="25" color="primary" /><text>{{ spaceName || (spaceError ? '家庭空间加载失败' : '正在加载家庭空间') }}</text><app-icon name="chevron-right" :size="21" color="grey" /></view>
          </view>
          <view class="user-arrow" @click="showEditProfile"><app-icon name="chevron-right" :size="34" color="grey" /></view>
        </view>
        <view class="profile-counts">
          <view class="profile-count" @click="goItems"><app-icon name="box" :size="46" color="primary" /><view><text>物品</text><view class="count-value">{{ spaceInfo ? spaceInfo.item_count : '—' }}</view></view></view>
          <view class="profile-count" @click="goTodos"><app-icon name="calendar-check" :size="46" color="primary" /><view><text>待办</text><view class="count-value">{{ spaceInfo ? spaceInfo.todo_count : '—' }}</view></view></view>
        </view>
        <view v-if="spaceError" class="space-retry" @click="loadSpace">加载失败 · 点击重试</view>
      </view>
    </view>

    <!-- 账户安全 -->
    <view class="card service-card">
      <view class="section-title"><app-icon name="shield" :size="36" color="primary" /><text>账户安全</text></view>
      <view class="cell" @click="showChangePassword">
        <view class="cell-left">
          <view class="cell-icon"><app-icon name="shield" :size="34" color="primary" /></view>
          <text>修改密码</text>
        </view>
        <app-icon class="arrow" name="chevron-right" :size="30" color="grey" />
      </view>
      <view class="cell" @click="showEditProfile">
        <view class="cell-left">
          <view class="cell-icon"><app-icon name="edit" :size="34" color="primary" /></view>
          <text>修改昵称</text>
        </view>
        <app-icon class="arrow" name="chevron-right" :size="30" color="grey" />
      </view>
    </view>

    <!-- 数据与服务 -->
    <view class="card service-card">
      <view class="section-title"><app-icon name="database" :size="36" color="primary" /><text>数据与服务</text></view>
      <view class="cell" @click="goSpace">
        <view class="cell-left">
          <view class="cell-icon"><app-icon name="home" :size="34" color="primary" /></view>
          <text>我的家庭空间</text>
        </view>
        <app-icon class="arrow" name="chevron-right" :size="30" color="grey" />
      </view>
      <view class="cell" @click="goBackup">
        <view class="cell-left">
          <view class="cell-icon"><app-icon name="database" :size="34" color="primary" /></view>
          <text>数据备份恢复</text>
        </view>
        <app-icon class="arrow" name="chevron-right" :size="30" color="grey" />
      </view>
      <view class="cell" @click="goReminders">
        <view class="cell-left">
          <view class="cell-icon"><app-icon name="bell" :size="34" color="primary" /></view>
          <text>提醒中心</text>
        </view>
        <app-icon class="arrow" name="chevron-right" :size="30" color="grey" />
      </view>
      <view class="cell" @click="goStats">
        <view class="cell-left">
          <view class="cell-icon"><app-icon name="chart" :size="34" color="primary" /></view>
          <text>数据统计</text>
        </view>
        <app-icon class="arrow" name="chevron-right" :size="30" color="grey" />
      </view>
    </view>

    <!-- 退出 -->
    <view class="card logout-card">
      <button class="btn-danger-ghost" @click="onLogout">
        <view class="logout-inner">
          <app-icon name="logout" :size="32" color="danger" />
          <text>退出登录</text>
        </view>
      </button>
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

    <custom-tabbar :tab-index="4" />
  </view>
</template>

<script>
import { apiChangePassword, apiUpdateProfile, apiLogout } from "../../api";
import { request } from "../../api/request";
import { getUser, saveUser, clearAuth } from "../../api/request";
import PromptForm from "../../components/prompt-form/prompt-form.vue";
import AppIcon from "../../components/app-icon/app-icon.vue";
import CustomTabbar from "../../components/custom-tabbar/custom-tabbar.vue";
import { ensureUser } from "../../utils/auth";
import config from "../../config";

export default {
  components: { PromptForm, AppIcon, CustomTabbar },
  data() {
    return {
      spaceName: "", spaceInfo: null, spaceError: false, spaceSerial: 0, avatarFailed: false,
      submitBusy: false, unloaded: false, passwordReloginTimer: null,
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
    avatarUrl() {
      const url = this.user.avatar_url;
      if (typeof url !== "string" || /[\s\\\u0000-\u001f\u007f]/.test(url)) return "";
      if (/^https?:\/\/[^/?#]+(?:[/?#]|$)/i.test(url)) return url;
      if (!/^\/uploads\/[A-Za-z0-9_./-]+$/.test(url) || url.split("/").some(part => part === "." || part === "..")) return "";
      return config.UPLOAD_PREFIX.replace(/\/$/, "") + url;
    },
  },
  onShow() {
    if (!ensureUser()) return;
    // 通知自定义 TabBar：本页显示，重放滑动胶囊/图标动效（参数为本 tab 序号）
    uni.$emit("tabbar-show", 4);
    this.userInfo = getUser() || {};
    this.avatarFailed = false;
    this.loadSpace();
  },
  onUnload() { this.unloaded = true; this.spaceSerial += 1; if (this.passwordReloginTimer !== null) clearTimeout(this.passwordReloginTimer); },
  methods: {
    async loadSpace() {
      const serial = ++this.spaceSerial;
      try {
        // 静默请求：管理员账号本身没有家庭空间（404），不应弹错误提示。
        const space = await request({ url: "/users/me/space", method: "GET", silent: true });
        if (serial !== this.spaceSerial) return;
        if (!space || !Number.isSafeInteger(space.id) || space.id <= 0 || typeof space.name !== "string" || !space.name.trim() || ![space.item_count, space.todo_count].every(n => Number.isSafeInteger(n) && n >= 0)) throw new Error("家庭空间响应无效");
        this.spaceInfo = space;
        this.spaceName = space.name || "我的家庭空间";
        this.spaceError = false;
      } catch (e) { if (serial === this.spaceSerial) this.spaceError = true; }
    },
    showChangePassword() {
      this.pwdVisible = true;
    },
    async onPwdConfirm(vals = {}) {
      if (this.unloaded || this.submitBusy) return;
      const oldPwd = vals && typeof vals.old === "string" ? vals.old.trim() : "";
      const newPwd = vals && typeof vals.new === "string" ? vals.new.trim() : "";
      if (!oldPwd) return uni.showToast({ title: "请输入原密码", icon: "none" });
      if (newPwd.length < 6) return uni.showToast({ title: "新密码至少 6 位", icon: "none" });
      this.submitBusy = true;
      let relogin = false;
      try {
        await apiChangePassword({ old_password: oldPwd, new_password: newPwd });
        if (this.unloaded) return;
        uni.showToast({ title: "密码已修改，请重新登录", icon: "none" });
        clearAuth();
        this.pwdVisible = false;
        this.passwordReloginTimer = setTimeout(() => { if (!this.unloaded) uni.reLaunch({ url: "/pages/login/login" }); }, 1200);
        relogin = true;
      } catch (e) { /* 请求层提示失败，不清除登录信息。 */ }
      finally { if (!relogin) this.submitBusy = false; }
    },
    showEditProfile() {
      this.nickFields = [{ key: "nickname", label: "新昵称", value: this.nickname, placeholder: "输入新昵称" }];
      this.nickVisible = true;
    },
    async onNickConfirm(vals = {}) {
      if (this.unloaded || this.submitBusy) return;
      const nickname = vals && typeof vals.nickname === "string" ? vals.nickname.trim() : "";
      if (!nickname) return uni.showToast({ title: "昵称不能为空", icon: "none" });
      this.submitBusy = true;
      try {
        const data = await apiUpdateProfile({ nickname });
        if (this.unloaded) return;
        if (!data || !Number.isSafeInteger(data.id) || data.id <= 0 || typeof data.username !== "string" || typeof data.nickname !== "string") throw new Error("用户信息响应无效");
        saveUser(data);
        this.userInfo = getUser() || {};
        this.nickVisible = false;
        uni.showToast({ title: "已保存", icon: "success" });
      } catch (e) { /* 请求失败不覆盖用户缓存，不产生未处理拒绝。 */ }
      finally { this.submitBusy = false; }
    },
    goItems() { uni.switchTab({ url: "/pages/items/items" }); },
    goTodos() { uni.switchTab({ url: "/pages/todos/todos" }); },
    goSpace() { uni.navigateTo({ url: "/pages/space/space" }); },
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

.profile-page { padding: 16rpx 0 162rpx; }

.user-card {
  display: flex; align-items: center; gap: 26rpx;
  padding: 36rpx $pad-card;
}
.avatar-img { width: 116rpx; height: 116rpx; flex-shrink: 0; border-radius: 50%; border: 4rpx solid #FFFFFF; box-shadow: $shadow-clay-tile; }
.avatar {
  width: 116rpx; height: 116rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(160deg, $color-primary 0%, $color-primary-dark 100%);
  color: #fff; border-radius: 50%; font-size: 46rpx; font-weight: 600;
  box-shadow: $shadow-primary;
}
.user-name { font-size: $fs-title; font-weight: 600; }
.user-sub { margin-top: 10rpx; font-size: $fs-sub; color: $color-text-sub; }

.cell-left { display: flex; align-items: center; gap: 20rpx; }
.cell-icon {
  width: 64rpx; height: 64rpx;
  display: flex; align-items: center; justify-content: center;
  background: $color-primary-bg; border-radius: $radius;
}
.logout-inner {
  display: flex; align-items: center; justify-content: center; gap: 10rpx;
}
/* 没有头像接口时用真实昵称首字，不捏造用户照片。 */
.profile-page { background:#f7f5ef; padding:30rpx 0 180rpx; color:#2d352e; }.profile-heading { font-size:36rpx; font-weight:700; margin:0 28rpx 28rpx; }.profile-page .card { background:#fffefa; margin:0 28rpx 24rpx; border-radius:30rpx; box-shadow:none; padding:0 24rpx; }.profile-page .user-card { padding:32rpx 26rpx; gap:24rpx; }.avatar-initial { width:110rpx; height:110rpx; border-radius:50%; background:#dce8d5; color:#728b66; display:flex; align-items:center; justify-content:center; font-size:44rpx; font-weight:700; flex-shrink:0; border:5rpx solid white; }.user-name { font-size:33rpx; }.user-sub { font-size:21rpx; line-height:1.7; color:#91978b; }.profile-page .section-title { font-size:23rpx; margin:30rpx 40rpx 16rpx; color:#7b8275; font-weight:500; }.profile-page .cell { padding:24rpx 0; min-height:98rpx; border-color:#f0f0e9; font-size:27rpx; }.cell-left { gap:22rpx; }.cell-icon { background:#edf3e8; width:64rpx; height:64rpx; border-radius:20rpx; }.profile-page .btn-danger-ghost { border:0; background:transparent; padding:28rpx 0; font-size:27rpx; }.logout-inner { color:#b77169; }
/* 参考图：身份卡带真实家庭计数，安全与服务标题归入各自白卡。 */
/* 参考图：原生导航栏已有标题，内容区不再重复“我的”；顶部使用房屋+盆栽背景插画。 */
.profile-page { position: relative; padding: 0 0 calc(330rpx + env(safe-area-inset-bottom, 0px)); background: #f7f5ef; color: #303b33; overflow-x: hidden; }
.profile-hero { position: relative; padding: calc(var(--status-bar-height, 0px) + 170rpx) 0 8rpx; margin-bottom: 26rpx; background: transparent; }
.profile-top-bg { position: absolute; top: 0; left: 0; width: 100%; height: 400rpx; z-index: 0; pointer-events: none; }
.profile-sprig { position: absolute; left: 66rpx; top: calc(var(--status-bar-height, 0px) + 56rpx); width: 68rpx; height: 82rpx; z-index: 1; pointer-events: none; opacity: .95; }
.profile-hero .card { position: relative; z-index: 2; }
.profile-page .card { border:0; box-shadow:none; background:#fff; border-radius:32rpx; margin:0 24rpx 30rpx; padding:0 32rpx; }
.profile-hero .user-card { background: #fffefa; box-shadow: 0 10rpx 26rpx rgba(70, 92, 62, .07); border-radius: 36rpx; display:block; padding:0 16rpx 12rpx; margin-bottom:0; }
.user-row { display:flex; align-items:center; gap:24rpx; padding:0 16rpx 26rpx; min-height:168rpx; box-sizing:border-box; }
.avatar-img,.avatar-initial { width:138rpx; height:138rpx; border:8rpx solid #fff; border-radius:50%; box-sizing:border-box; flex-shrink:0; margin-top:-24rpx; box-shadow:0 8rpx 18rpx rgba(67,91,59,.07); background:#e9eede; }
.avatar-default { background:#e7eedf; }
.user-main { flex:1; min-width:0; padding-top:12rpx; }.user-name { font-size:34rpx; font-weight:700; line-height:1.3; overflow-wrap:anywhere; }.user-sub { font-size:24rpx; color:#929a90; line-height:1.4; margin-top:8rpx; overflow-wrap:anywhere; }
.user-space { display:flex; align-items:center; gap:8rpx; margin-top:20rpx; font-size:21rpx; color:#414d42; line-height:1.4; text { min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } }
.user-arrow { flex-shrink:0; padding:20rpx 0 20rpx 4rpx; }
.profile-counts { display:flex; padding:26rpx 10rpx; background:#edf3e7; border-radius:24rpx; }.profile-count { flex:1; display:flex; align-items:center; justify-content:center; gap:22rpx; font-size:24rpx; border-right:1rpx solid #e0e9d9; &:last-child { border:0; } }.count-value { font-size:34rpx; font-weight:650; line-height:1.15; }.space-retry { text-align:center; font-size:20rpx; color:$color-danger; padding:14rpx 0 2rpx; }
.profile-page .section-title { margin:0; padding:28rpx 0 22rpx; gap:16rpx; font-size:30rpx; font-weight:650; color:#303b33; border-bottom:1rpx solid #f1f2ee; }
.profile-page .cell { display:flex; justify-content:space-between; padding:18rpx 0; min-height:94rpx; box-sizing:border-box; border-color:#f1f2ee; font-size:27rpx; }.cell-left { flex:1; min-width:0; gap:26rpx; }.cell-icon { width:70rpx; height:70rpx; border-radius:50%; background:#edf3e9; flex-shrink:0; }
.profile-page .logout-card { padding:18rpx 12rpx; background:#fbfaf6; }
.profile-page .btn-danger-ghost { background:#eef3e9; color:#6b8968; padding:22rpx 0; border:2rpx solid #a8bea0; border-radius:44rpx; box-shadow:none; line-height:1.1; font-size:28rpx; &::after { border:0; } }.logout-inner { color:#6b8968; gap:12rpx; }
/* 业务图标沿用调用尺寸，避免宽屏 H5 内联 px 与页面 rpx 尺度分离。 */
.user-space :deep(.app-icon) { width:25rpx !important; height:25rpx !important; }
.user-space :deep(.app-icon:last-child) { width:21rpx !important; height:21rpx !important; }
.user-arrow :deep(.app-icon) { width:34rpx !important; height:34rpx !important; }
.profile-count :deep(.app-icon) { width:46rpx !important; height:46rpx !important; }
.section-title :deep(.app-icon) { width:36rpx !important; height:36rpx !important; }
.cell-icon :deep(.app-icon) { width:34rpx !important; height:34rpx !important; }
.cell :deep(.app-icon.arrow) { width:30rpx !important; height:30rpx !important; }
.logout-inner :deep(.app-icon) { width:32rpx !important; height:32rpx !important; }
@media screen and (max-width:360px) { .user-row { gap:16rpx; padding-left:8rpx; padding-right:8rpx; }.avatar-img,.avatar-initial { width:126rpx; height:126rpx; }.user-name { font-size:32rpx; }.user-space { font-size:20rpx; }.profile-page .card { padding-left:26rpx; padding-right:26rpx; }.profile-page .user-card { padding-left:12rpx; padding-right:12rpx; } }
</style>
