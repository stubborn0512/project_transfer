<template>
  <view class="page space-page">
    <!-- 空间概览 -->
    <view class="card space-card">
      <view class="space-head">
        <view class="space-icon"><app-icon name="database" :size="44" color="primary" /></view>
        <view class="space-main">
          <view class="space-name">{{ space.name || "加载中…" }}</view>
          <view class="space-sub">创建于 {{ createdAtText }}</view>
        </view>
      </view>
      <view class="space-stats">
        <view class="stat">
          <view class="stat-num">{{ space.item_count ?? "—" }}</view>
          <view class="stat-label">物品</view>
        </view>
        <view class="stat">
          <view class="stat-num">{{ space.todo_count ?? "—" }}</view>
          <view class="stat-label">待办</view>
        </view>
        <view class="stat">
          <view class="stat-num">{{ space.status === "ACTIVE" ? "正常" : "已归档" }}</view>
          <view class="stat-label">状态</view>
        </view>
      </view>
    </view>

    <!-- 空间信息编辑 -->
    <view class="section-title">空间信息</view>
    <view class="card form">
      <view class="f-row"><text class="f-label">空间名称</text>
        <input class="f-input" v-model="form.name" placeholder="必填" /></view>
      <view class="f-row"><text class="f-label">空间说明</text>
        <input class="f-input" v-model="form.description" placeholder="如：记录家里日常物品与待办" /></view>
      <view class="space-tip">单人家庭空间：空间与您的账号一一对应，仅支持修改名称与说明</view>
    </view>

    <view class="card op-card">
      <button class="btn-primary" @click="onSave" :disabled="saving">{{ saving ? "保存中…" : "保 存" }}</button>
    </view>
  </view>
</template>

<script>
import { apiMySpace, apiUpdateSpace } from "../../api";
import AppIcon from "../../components/app-icon/app-icon.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { AppIcon },
  data() {
    return {
      space: {},
      form: { name: "", description: "" },
      saving: false,
    };
  },
  computed: {
    createdAtText() {
      const t = this.space.created_at;
      return t ? String(t).slice(0, 10) : "—";
    },
  },
  onShow() {
    if (!ensureUser()) return;
    this.fetch();
  },
  methods: {
    async fetch() {
      const space = await apiMySpace();
      this.space = space;
      this.form = { name: space.name, description: space.description || "" };
    },
    async onSave() {
      if (!this.form.name.trim()) return uni.showToast({ title: "空间名称不能为空", icon: "none" });
      this.saving = true;
      try {
        // 仅提交 name/description，owner_user_id 等字段不可通过本接口修改
        const space = await apiUpdateSpace({
          name: this.form.name.trim(),
          description: this.form.description.trim(),
        });
        this.space = space;
        uni.showToast({ title: "已保存", icon: "success" });
      } catch (e) {
      } finally {
        this.saving = false;
      }
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.space-page { padding: 16rpx 0 48rpx; }

.space-card { padding: 36rpx $pad-card; background-color: $color-bg; background-image: url("/static/illustrations/space-hero.png"); background-size: cover; background-position: right center; }
.space-head { display: flex; align-items: center; gap: 26rpx; }
.space-icon {
  width: 96rpx; height: 96rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  background: $color-primary-bg; border-radius: $radius;
}
.space-name { font-size: $fs-title; font-weight: 600; }
.space-sub { margin-top: 8rpx; font-size: $fs-caption; color: $color-text-sub; }
.space-stats {
  display: flex; margin-top: 30rpx; padding-top: 24rpx;
  border-top: 1rpx solid $color-line;
}
.stat { flex: 1; text-align: center; }
.stat-num { font-size: $fs-title; font-weight: 600; color: $color-primary; }
.stat-label { margin-top: 6rpx; font-size: $fs-caption; color: $color-text-sub; }

.space-tip { margin-top: 8rpx; font-size: $fs-caption; color: $color-text-sub; }
</style>
