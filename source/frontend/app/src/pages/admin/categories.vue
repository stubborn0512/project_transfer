<template>
  <view class="page cat-page">
    <view class="card">
      <view class="add-row">
        <input class="input add-input" v-model="newName" placeholder="新分类名称" />
        <view class="btn" @click="onAdd">新增</view>
      </view>
    </view>

    <view class="cat-card" v-for="c in list" :key="c.id">
      <view class="main">
        <view class="name">{{ c.name }}</view>
        <view class="meta">关联物品 {{ c.item_count }} 件 · 排序 {{ c.sort_order }}</view>
      </view>
      <view class="actions">
        <view class="mini-btn" @click="onEdit(c)">重命名</view>
        <view class="mini-btn" v-if="c.status === 'ACTIVE'" @click="onToggle(c, 'DISABLED')">停用</view>
        <view class="mini-btn" v-else @click="onToggle(c, 'ACTIVE')">启用</view>
        <view class="mini-btn danger" @click="onDelete(c)">删除</view>
      </view>
    </view>
    <view v-if="!list.length" class="empty">暂无分类</view>

    <prompt-form
      :visible="editVisible"
      title="重命名分类"
      :fields="editFields"
      @update:visible="editVisible = $event"
      @confirm="onEditConfirm"
    />
  </view>
</template>

<script>
import { apiAdminCategories, apiAdminCreateCategory, apiAdminUpdateCategory, apiAdminDeleteCategory } from "../../api";
import { ensureAdmin } from "../../utils/auth";
import PromptForm from "../../components/prompt-form/prompt-form.vue";

export default {
  components: { PromptForm },
  data() {
    return { list: [], newName: "", editVisible: false, editId: null, editFields: [] };
  },
  onShow() {
    if (!ensureAdmin()) return;
    this.reload();
  },
  methods: {
    async reload() {
      const data = await apiAdminCategories();
      this.list = data.list;
    },
    async onAdd() {
      const name = this.newName.trim();
      if (!name) return uni.showToast({ title: "请输入名称", icon: "none" });
      await apiAdminCreateCategory({ name, sort_order: this.list.length });
      this.newName = "";
      uni.showToast({ title: "已新增", icon: "success" });
      this.reload();
    },
    onEdit(c) {
      // H5 不支持 showModal({editable})，改用通用输入弹窗
      this.editId = c.id;
      this.editFields = [{ key: "name", label: "分类名称", value: c.name, placeholder: "输入新名称" }];
      this.editVisible = true;
    },
    async onEditConfirm(vals) {
      const name = (vals.name || "").trim();
      if (!name) return uni.showToast({ title: "名称不能为空", icon: "none" });
      await apiAdminUpdateCategory(this.editId, { name });
      uni.showToast({ title: "已更新", icon: "success" });
      this.reload();
    },
    async onToggle(c, status) {
      await apiAdminUpdateCategory(c.id, { status });
      this.reload();
    },
    onDelete(c) {
      uni.showModal({
        title: "删除分类",
        content: `删除「${c.name}」后其下 ${c.item_count} 件物品将变为未分类（历史保留快照），确定继续？`,
        success: async (res) => {
          if (!res.confirm) return;
          await apiAdminDeleteCategory(c.id);
          uni.showToast({ title: "已删除", icon: "success" });
          this.reload();
        },
      });
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.cat-page { padding: 24rpx 0 40rpx; }
.add-row { display: flex; gap: 16rpx; }
.add-input { flex: 1; }
.btn {
  padding: 0 36rpx; line-height: 72rpx; background: $color-primary; color: #fff;
  border-radius: $radius; font-size: 26rpx;
}
.cat-card {
  display: flex; align-items: center; margin: 0 $pad 20rpx; padding: 24rpx;
  background: #fff; border-radius: $radius-lg;
  box-shadow: 0 2rpx 12rpx rgba(94, 128, 104, 0.06);
}
.main { flex: 1; }
.name { font-size: 28rpx; font-weight: 500; }
.meta { margin-top: 8rpx; font-size: 22rpx; color: $color-text-sub; }
.actions { display: flex; gap: 10rpx; flex-wrap: wrap; justify-content: flex-end; }
.mini-btn {
  font-size: 22rpx; color: $color-primary; border: 1rpx solid $color-primary;
  padding: 6rpx 18rpx; border-radius: 999rpx;
  &.danger { color: $color-danger; border-color: $color-danger; }
}
</style>
