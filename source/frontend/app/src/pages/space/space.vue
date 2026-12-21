<template>
  <view class="page space-page">
    <view v-if="loading" class="state-line">正在加载家庭空间…</view>
    <view v-else-if="loadError" class="state-line error" @click="fetch">{{ loadError }} · 点击重试</view>
    <template v-if="!loading && !loadError && space.id">
    <!-- 空间概览 -->
    <view class="card space-card">
      <view class="space-head">
        <view class="space-icon"><image class="space-art" src="/static/illustrations/space-house-icon.png" mode="aspectFit" aria-hidden="true" /></view>
        <view class="space-main">
          <view class="space-name">{{ space.name }}</view>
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
        <view class="stat status-stat">
          <view class="status-pill"><app-icon name="check" :size="30" color="primary" /><text>{{ space.status ? (space.status === "ACTIVE" ? "正常" : "已归档") : "—" }}</text></view>
        </view>
      </view>
    </view>

    <!-- 空间信息编辑 -->
    <view class="panel-title">空间信息</view>
    <view class="card form">
      <view class="f-row"><text class="f-label">空间名称</text>
        <input class="f-input" v-model="form.name" :disabled="loading || !!loadError || saving" maxlength="100" placeholder="请输入空间名称" /></view>
      <view class="f-row"><text class="f-label">空间说明</text>
        <textarea class="f-input description" v-model="form.description" :disabled="loading || !!loadError || saving" maxlength="500" placeholder="如：记录家里日常物品与待办" /></view>
      <view class="space-tip"><app-icon name="shield" :size="26" /><text>单人家庭空间：空间与您的账号一一对应，仅支持修改名称与说明</text></view>
    </view>

    <view class="card op-card">
      <button class="btn-primary" @click="onSave" :disabled="saving || loading || !!loadError || !space.id">{{ saving ? "保存中…" : "保 存" }}</button>
    </view>
    </template>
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
      saving: false, loading: true, loadError: "", requestSeq: 0,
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
  onUnload() { this.requestSeq += 1; },
  methods: {
    async fetch() {
      const seq = ++this.requestSeq; this.loading = true; this.loadError = "";
      try {
        const space = await apiMySpace();
        if (seq !== this.requestSeq) return;
        if (!space || !space.id) throw new Error("家庭空间响应无效");
        this.space = space; this.form = { name: space.name || "", description: space.description || "" };
      } catch (e) { if (seq === this.requestSeq) this.loadError = "家庭空间加载失败"; }
      finally { if (seq === this.requestSeq) this.loading = false; }
    },
    async onSave() {
      if (this.saving || this.loading || this.loadError || !this.space.id) return;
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
        uni.showToast({ title: "保存失败，请重试", icon: "none" });
      } finally {
        this.saving = false;
      }
    },
  },
};
</script>

<style lang="scss" scoped>
/* 空间卡、同行字段与保存胶囊按参考图布局，不绘制手机系统栏。 */
.space-page .space-card { padding: 44rpx 36rpx 30rpx; background: linear-gradient(155deg, #e8eee2 0%, #faf9f4 54%, #ffffff 100%); border: 0; }
.space-page .space-head { gap: 26rpx; min-height: 122rpx; }
.space-page .space-icon { width: 126rpx; height: 126rpx; border-radius: 50%; background: #f4f7ed; box-shadow: none; }
.space-page .space-name { font-size: 36rpx; color: #29362e; line-height: 1.4; overflow-wrap: anywhere; }
.space-page .space-sub { font-size: 25rpx; color: #8b9189; margin-top: 14rpx; }
.space-page .space-stats { border-top: 0; margin-top: 24rpx; padding-top: 20rpx; align-items: center; }
.space-page .stat + .stat { border-color: #eeeee8; }
.space-page .stat-num { font-size: 40rpx; color: #60816a; }
.space-page .stat-label { font-size: 26rpx; color: #6c736d; }
.space-page .status-pill { display: flex; align-items: center; justify-content: center; gap: 10rpx; padding: 14rpx 16rpx; margin: 0 8rpx; border-radius: 60rpx; background: #eef4e7; color: #60816a; font-size: 28rpx; font-weight: 600; }
.space-page > .panel-title { margin: 52rpx 32rpx 28rpx; padding-left: 20rpx; border-left: 7rpx solid #719374; line-height: 1; font-size: 32rpx; color: #303931; }
.space-page .form { padding: 26rpx 32rpx; }
.space-page .f-row { display: flex; align-items: flex-start; gap: 24rpx; margin: 0; padding: 16rpx 0 20rpx; }
.space-page .f-label { width: 136rpx; flex-shrink: 0; padding-top: 22rpx; margin: 0; font-size: 27rpx; color: #303831; font-weight: 600; }
.space-page .f-input { flex: 1; min-width: 0; width: 0; box-sizing: border-box; min-height: 76rpx; border: 1rpx solid #eceee8; background: #f7f7f5; border-radius: 20rpx; padding: 20rpx; color: #303831; font-size: 26rpx; }
.space-page .description { height: 180rpx; }
.space-page .space-tip { border-radius: 0; background: transparent; padding: 24rpx 0 0; border-top: 1rpx solid #eeeee8; font-size: 24rpx; color: #858b83; line-height: 1.7; }
.space-page .op-card { margin-top: 54rpx; }
.space-page .btn-primary { display: flex; align-items: center; justify-content: center; padding: 0; height: 88rpx; border-radius: 60rpx; background: #709476; font-size: 32rpx; }

@import "../../styles/theme.scss";

.space-page { padding: 20rpx 0 64rpx; background: #f8f7f3; }
.card { margin: 0 32rpx 28rpx; background: #fffefa; border: 1rpx solid #e8ebe1; border-radius: 30rpx; box-shadow: 0 8rpx 20rpx #77876714; }
.space-card { padding: 32rpx; background: #edf2e6; }
.panel-title { font-size: 29rpx; color: #505c48; font-weight: 600; margin-bottom: 24rpx; }
.state-line { padding: 20rpx 32rpx; font-size: 24rpx; color: #919a87; }.error { color: #ba7a66; }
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
.space-icon { width: 104rpx; height: 104rpx; border-radius: 26rpx; background: #e0e9d4; box-shadow: inset 0 3rpx 6rpx #ffffff99, 0 5rpx 10rpx #85956d16; }.space-name { font-size: 32rpx; color: #56664d; }.space-sub { font-size: 21rpx; color: #939d86; }.space-stats { margin-top: 28rpx; padding-top: 24rpx; border-color: #dce4d1; }.stat-num { color: #788e67; font-size: 35rpx; }.stat-label { font-size: 22rpx; color: #8a967b; }.stat + .stat { border-left: 1rpx solid #dce4d1; }
.form { padding: 28rpx; }.f-row { display: block; padding: 0; margin: 24rpx 0; border: none; }.f-label { display: block; font-size: 25rpx; color: #727e65; width: auto; margin-bottom: 16rpx; }.f-input { width: auto; font-size: 25rpx; padding: 23rpx 24rpx; background: #f7f8f1; border: 1rpx solid #e0e6d7; border-radius: 20rpx; color: #647258; min-height: 40rpx; }.description { height: 132rpx; line-height: 1.6; }
.space-tip { display: flex; align-items: flex-start; gap: 12rpx; margin-top: 24rpx; padding: 20rpx; background: #f1f5e9; border-radius: 18rpx; font-size: 21rpx; line-height: 1.8; color: #8d997d; }.op-card { padding: 0; background: transparent; border: 0; box-shadow: none; }.btn-primary { background: #819b70; border-radius: 24rpx; box-shadow: 0 8rpx 18rpx #6d845c24; font-size: 28rpx; padding: 27rpx 0; }
/* 第二次效果图：手绘风格房子底块图标替换通用 AppIcon。 */
.space-page .space-icon { width: 116rpx; height: 116rpx; border-radius: 30rpx; background: transparent; box-shadow: none; overflow: visible; }
.space-art { width: 116rpx; height: 112rpx; display: block; }
/* 业务图标与页面 rpx 同尺度，不修改公共图标组件。 */
.space-icon :deep(.app-icon) { width: 60rpx !important; height: 60rpx !important; }
.status-pill :deep(.app-icon) { width: 30rpx !important; height: 30rpx !important; }
.space-tip :deep(.app-icon) { width: 26rpx !important; height: 26rpx !important; }
</style>
