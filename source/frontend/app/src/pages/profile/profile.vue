<template>
  <view class="page profile-page">
    <!-- 个人信息区 -->
    <view class="card user-card">
      <image class="avatar-img" src="/static/illustrations/default-avatar.png" mode="aspectFill" />
      <view class="user-main">
        <view class="user-name">{{ nickname }}</view>
        <view class="user-sub">{{ username }} · {{ spaceName }}</view>
      </view>
    </view>

    <!-- 账户安全 -->
    <view class="section-title">账户安全</view>
    <view class="card">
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
    <view class="section-title">数据与服务</view>
    <view class="card">
      <view class="cell" @click="goSpace">
        <view class="cell-left">
          <view class="cell-icon"><app-icon name="database" :size="34" color="primary" /></view>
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
    <view class="card">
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

export default {
  components: { PromptForm, AppIcon, CustomTabbar },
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
    if (!ensureUser()) return;
    // 通知自定义 TabBar：本页显示，重放滑动胶囊/图标动效（参数为本 tab 序号）
    uni.$emit("tabbar-show", 4);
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
</style>
