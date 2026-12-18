<template>
  <view class="page cat-page">
    <view class="card">
      <view class="add-row">
        <view class="add-input-wrap">
          <app-icon name="plus" :size="30" color="grey" />
          <input class="add-input" v-model="newName" placeholder="新分类名称" />
        </view>
        <view class="btn" @click="onAdd">新增</view>
      </view>
    </view>

    <view class="cat-card" v-for="c in list" :key="c.id">
      <view class="cat-icon">
        <app-icon name="tag" :size="34" color="primary" />
      </view>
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
    <view class="card" v-if="!list.length">
      <empty-state image="/static/illustrations/admin-categories-empty.png" icon="tag" title="暂无分类" />
    </view>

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
import AppIcon from "../../components/app-icon/app-icon.vue";
import EmptyState from "../../components/empty-state/empty-state.vue";

export default {
  components: { PromptForm, AppIcon, EmptyState },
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

.cat-page { padding: 16rpx 0 48rpx; }
.add-row { display: flex; gap: 16rpx; }
.add-input-wrap {
  flex: 1; display: flex; align-items: center; gap: 12rpx;
  background: $color-bg; border-radius: $radius;
  padding: 0 24rpx; height: 76rpx;
  .add-input { flex: 1; font-size: $fs-sub; }
}
.btn {
  padding: 0 36rpx; height: 76rpx; line-height: 76rpx;
  background: $color-primary; color: #fff;
  border-radius: $radius; font-size: $fs-sub; font-weight: 500;
}
.cat-card {
  display: flex; align-items: center; gap: 20rpx; margin: 0 $pad 20rpx; padding: 26rpx;
  background: $color-card; border-radius: $radius-lg;
  box-shadow: $shadow-card; box-sizing: border-box;
}
.cat-icon {
  width: 72rpx; height: 72rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  background: $color-primary-bg; border-radius: $radius;
}
.main { flex: 1; min-width: 0; }
.name { font-size: $fs-body; font-weight: 500; }
.meta { margin-top: 8rpx; font-size: $fs-caption; color: $color-text-sub; }
.actions { display: flex; gap: 10rpx; flex-wrap: wrap; justify-content: flex-end; }
</style>
