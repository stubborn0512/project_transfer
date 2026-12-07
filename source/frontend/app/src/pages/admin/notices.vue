<template>
  <view class="page notice-page">
    <view class="card">
      <button class="btn-primary" @click="onCreate">+ 新建公告</button>
    </view>

    <view class="n-card" v-for="n in list" :key="n.id">
      <view class="main">
        <view class="n-title">
          {{ n.title }}
          <text class="tag" :class="{ danger: n.level === 'IMPORTANT' }">
            {{ n.level === "IMPORTANT" ? "重要" : "普通" }}
          </text>
          <text class="tag" :class="statusClass(n.status)">{{ statusText[n.status] }}</text>
        </view>
        <view class="n-content">{{ n.content }}</view>
        <view class="n-time">发布于 {{ formatDate(n.published_at, true) || "—" }}</view>
      </view>
      <view class="actions">
        <view class="mini-btn" v-if="n.status !== 'PUBLISHED'" @click="onPublish(n)">发布</view>
        <view class="mini-btn" v-else @click="onOffline(n)">下线</view>
        <view class="mini-btn danger" @click="onDelete(n)">删除</view>
      </view>
    </view>
    <view v-if="!list.length" class="empty">暂无公告</view>

    <prompt-form
      :visible="createVisible"
      title="新建公告"
      confirm-text="发布"
      :fields="createFields"
      @update:visible="createVisible = $event"
      @confirm="onCreateConfirm"
    />
  </view>
</template>

<script>
import { apiAdminNotices, apiAdminCreateNotice, apiAdminUpdateNotice, apiAdminDeleteNotice } from "../../api";
import { formatDate } from "../../utils/format";
import { ensureAdmin } from "../../utils/auth";
import PromptForm from "../../components/prompt-form/prompt-form.vue";

export default {
  components: { PromptForm },
  data() {
    return {
      list: [],
      statusText: { DRAFT: "草稿", PUBLISHED: "已发布", OFFLINE: "已下线" },
      createVisible: false,
      createFields: [
        { key: "title", label: "公告标题", placeholder: "输入公告标题", maxlength: 60 },
        { key: "content", label: "公告正文", type: "textarea", placeholder: "输入公告正文" },
      ],
    };
  },
  onShow() {
    if (!ensureAdmin()) return;
    this.reload();
  },
  methods: {
    formatDate,
    statusClass: (s) => (s === "PUBLISHED" ? "" : "plain"),
    async reload() {
      const data = await apiAdminNotices();
      this.list = data.list;
    },
    onCreate() {
      // H5 不支持 showModal({editable})，改用通用输入弹窗（标题 + 正文一次填完）
      this.createVisible = true;
    },
    async onCreateConfirm(vals) {
      const title = (vals.title || "").trim();
      const content = (vals.content || "").trim();
      if (!title) return uni.showToast({ title: "请输入公告标题", icon: "none" });
      if (!content) return uni.showToast({ title: "请输入公告正文", icon: "none" });
      await apiAdminCreateNotice({ title, content, level: "NORMAL", status: "PUBLISHED" });
      uni.showToast({ title: "已发布", icon: "success" });
      this.reload();
    },
    async onPublish(n) {
      await apiAdminUpdateNotice(n.id, { status: "PUBLISHED" });
      this.reload();
    },
    async onOffline(n) {
      await apiAdminUpdateNotice(n.id, { status: "OFFLINE" });
      this.reload();
    },
    onDelete(n) {
      uni.showModal({
        title: "删除公告",
        content: `确定删除「${n.title}」吗？`,
        success: async (res) => {
          if (!res.confirm) return;
          await apiAdminDeleteNotice(n.id);
          this.reload();
        },
      });
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.notice-page { padding: 24rpx 0 40rpx; }
.n-card {
  display: flex; margin: 0 $pad 20rpx; padding: 24rpx;
  background: #fff; border-radius: $radius-lg; gap: 16rpx;
  box-shadow: 0 2rpx 12rpx rgba(94, 128, 104, 0.06);
}
.main { flex: 1; min-width: 0; }
.n-title { font-size: 28rpx; font-weight: 500; display: flex; gap: 10rpx; align-items: center; flex-wrap: wrap; }
.n-content {
  margin-top: 12rpx; font-size: 24rpx; color: $color-text-sub;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}
.n-time { margin-top: 10rpx; font-size: 20rpx; color: $color-text-sub; }
.actions { display: flex; flex-direction: column; gap: 10rpx; }
.mini-btn {
  font-size: 22rpx; color: $color-primary; border: 1rpx solid $color-primary;
  padding: 6rpx 18rpx; border-radius: 999rpx; text-align: center;
  &.danger { color: $color-danger; border-color: $color-danger; }
}
</style>
