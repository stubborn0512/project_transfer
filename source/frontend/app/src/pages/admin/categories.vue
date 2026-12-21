<template>
  <view class="page cat-page">
    <view class="add-panel">
      <view class="add-title"><app-icon name="plus" :size="34" /><text>新增分类</text></view>
      <view class="add-row">
        <view class="add-input-wrap"><input class="add-input" v-model="newName" placeholder="请输入新分类名称" @confirm="onAdd" /></view>
        <button class="btn" :disabled="adding || acting" @click="onAdd">{{ adding ? '新增中' : '新增' }}</button>
      </view>
    </view>
    <view v-if="actionError" class="load-state error">{{ actionError }}</view>
    <view class="list-heading"><text>分类列表</text><text class="count">共 {{ list.length }} 个分类</text></view>
    <view class="load-state" v-if="loading">正在加载分类…</view>
    <view class="load-state error" v-else-if="error" @click="reload">{{ error }} · 点击重试</view>
    <view class="cat-card" v-for="c in list" :key="c.id">
      <view class="cat-info">
        <view class="cat-icon"><image v-if="categoryImage(c.name)" :src="categoryImage(c.name)" mode="aspectFit" /><app-icon v-else name="tag" :size="46" /></view>
        <view class="main"><view class="name">{{ c.name }}</view><view class="meta">关联物品 {{ c.item_count }} 件 <text class="dot">·</text> 排序 {{ c.sort_order }}</view></view>
        <view class="status" :class="{ disabled: c.status !== 'ACTIVE' }">{{ c.status === 'ACTIVE' ? '启用中' : '已停用' }}</view>
      </view>
      <view class="actions">
        <view class="action-btn" @click="onEdit(c)"><app-icon name="edit" :size="26" />重命名</view>
        <view class="action-btn" v-if="c.status === 'ACTIVE'" @click="onToggle(c, 'DISABLED')"><app-icon name="x" :size="26" />停用</view>
        <view class="action-btn" v-else @click="onToggle(c, 'ACTIVE')"><app-icon name="check" :size="26" />启用</view>
        <view class="action-btn danger" @click="onDelete(c)"><app-icon name="trash" :size="26" color="danger" />删除</view>
      </view>
    </view>
    <view class="empty-card" v-if="!loading && !error && !list.length">
      <empty-state image="/static/illustrations/admin-categories-empty.png" icon="tag" title="暂无分类" />
    </view>

    <prompt-form
      :visible="editVisible"
      title="重命名分类"
      :fields="editFields"
      @update:visible="onEditVisible"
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
    return { list: [], newName: "", editVisible: false, editId: null, editFields: [], loading: false, adding: false, acting: false, editSubmitting: false, actionError: "", error: "" };
  },
  onShow() {
    if (!ensureAdmin()) return;
    this.reload();
  },
  onUnload() {
    this._unloaded = true;
    this.reloadQueued = false;
    if (this._confirmCancel) this._confirmCancel();
    this.editVisible = false;
  },
  methods: {
    categoryImage(name) {
      const images = { 食品: 'cat-food', 食品饮料: 'cat-food', 药品: 'cat-medicine', 药品保健: 'cat-medicine', 衣物: 'cat-clothing', 衣物服饰: 'cat-clothing', 厨具: 'cat-kitchen', 厨房用品: 'cat-kitchen', 工具: 'cat-tools', 工具杂物: 'cat-tools', 证件: 'cat-documents', 证件文件: 'cat-documents' };
      return images[name] ? `/static/illustrations/${images[name]}.png` : '';
    },
    reload() {
      if (this._unloaded) return Promise.resolve();
      this.reloadQueued = true;
      if (this._reloadPromise) return this._reloadPromise;
      this.loading = true;
      this._reloadPromise = Promise.resolve().then(async () => {
        do {
          this.reloadQueued = false;
          this.error = "";
          try {
            const data = await apiAdminCategories();
            if (this._unloaded) return;
            if (!data || !Array.isArray(data.list)) throw new Error("分类响应无效");
            this.list = data.list;
          } catch (e) { if (!this._unloaded) this.error = (e && e.message) || "分类加载失败"; }
        } while (this.reloadQueued && !this._unloaded);
      }).finally(() => { this.loading = false; this._reloadPromise = null; });
      return this._reloadPromise;
    },
    async confirmAction(options) {
      if (this._unloaded) return false;
      try {
        return await new Promise((resolve, reject) => {
          this._confirmCancel = () => resolve(false);
          uni.showModal({ ...options, success: res => resolve(!!(res && res.confirm)), fail: reject });
        });
      } finally { this._confirmCancel = null; }
    },
    async onAdd() {
      if (this._unloaded || this.adding || this.acting) return;
      const snapshot = { name: this.newName.trim(), sort_order: this.list.length };
      if (!snapshot.name) return uni.showToast({ title: "请输入名称", icon: "none" });
      this.adding = true;
      this.actionError = "";
      try {
        await apiAdminCreateCategory(snapshot);
        if (this.newName.trim() === snapshot.name) this.newName = "";
        uni.showToast({ title: "已新增", icon: "success" });
        await this.reload();
      } catch (e) { this.actionError = (e && e.message) || "新增分类失败，请重试"; }
      finally { this.adding = false; }
    },
    onEdit(c) {
      if (this._unloaded || this.adding || this.acting) return;
      this.acting = true;
      this.actionError = "";
      // 弹窗打开前持有共享锁，取消才释放，提交期间继续持有。
      // H5 保留通用输入弹窗，不使用 editable showModal
      this.editId = c.id;
      this.editFields = [{ key: "name", label: "分类名称", value: c.name, placeholder: "输入新名称" }];
      this.editVisible = true;
    },
    onEditVisible(visible) {
      this.editVisible = visible;
      if (!visible && !this.editSubmitting) {
        this.acting = false;
        this.editId = null;
      }
    },
    async onEditConfirm(vals) {
      if (this._unloaded || !this.acting || !this.editVisible || this.editSubmitting || this.adding) return;
      const snapshot = { id: this.editId, name: String((vals && vals.name) || "").trim() };
      if (!snapshot.name || snapshot.id == null) {
        this.actionError = "分类和名称不能为空，请重新编辑";
        this.onEditVisible(false);
        return;
      }
      this.editSubmitting = true;
      this.actionError = "";
      try {
        await apiAdminUpdateCategory(snapshot.id, { name: snapshot.name });
        uni.showToast({ title: "已更新", icon: "success" });
        await this.reload();
      } catch (e) { this.actionError = (e && e.message) || "重命名失败，请重试"; }
      finally { this.editSubmitting = false; this.acting = false; this.editVisible = false; this.editId = null; }
    },
    async onToggle(c, status) {
      if (this._unloaded || this.acting || this.adding) return;
      const snapshot = { id: c.id, name: c.name, count: c.item_count, status };
      this.acting = true;
      this.actionError = "";
      try {
        if (snapshot.id == null || !['ACTIVE', 'DISABLED'].includes(snapshot.status)) throw new Error("分类状态无效");
        if (!await this.confirmAction({
          title: snapshot.status === 'ACTIVE' ? "启用分类" : "停用分类",
          content: `确定${snapshot.status === 'ACTIVE' ? '启用' : '停用'}「${snapshot.name}」？`,
        }) || this._unloaded) return;
        await apiAdminUpdateCategory(snapshot.id, { status: snapshot.status });
        await this.reload();
      } catch (e) { this.actionError = (e && e.message) || "分类状态更新失败，请重试"; }
      finally { this.acting = false; }
    },
    async onDelete(c) {
      if (this._unloaded || this.acting || this.adding) return;
      const snapshot = { id: c.id, name: c.name, count: c.item_count, status: c.status };
      this.acting = true;
      this.actionError = "";
      try {
        if (!await this.confirmAction({
          title: "删除分类",
          content: `删除「${snapshot.name}」后其下 ${snapshot.count} 件物品将变为未分类（历史保留快照），确定继续？`,
        }) || this._unloaded) return;
        await apiAdminDeleteCategory(snapshot.id);
        uni.showToast({ title: "已删除", icon: "success" });
        await this.reload();
      } catch (e) { this.actionError = (e && e.message) || "删除分类失败，请重试"; }
      finally { this.acting = false; }
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";
.cat-page { padding: 32rpx 30rpx 60rpx; color: #3f5442; background: #f6f5ef; }
.add-panel { padding: 28rpx; margin-bottom: 34rpx; border-radius: 28rpx; background: #fffefa; box-shadow: 0 6rpx 20rpx rgba(71,83,57,.05); }.add-title { display: flex; align-items: center; gap: 12rpx; font-size: 30rpx; font-weight: 600; margin-bottom: 24rpx; }
.add-row { display: flex; gap: 20rpx; }.add-input-wrap { flex: 1; min-width: 0; display: flex; align-items: center; height: 80rpx; padding: 0 22rpx; background: #f3f4ed; border-radius: 24rpx; }.add-input { flex: 1; min-width: 0; font-size: 26rpx; }
.btn { padding: 0 34rpx; height: 80rpx; line-height: 80rpx; background: #63816b; color: #fff; border-radius: 24rpx; font-size: 28rpx; }.btn::after { border: none; }
.list-heading { display: flex; align-items: center; justify-content: space-between; margin: 0 4rpx 24rpx; font-size: 30rpx; font-weight: 600; }.count { font-size: 24rpx; color: #929984; font-weight: 400; }
.cat-card { padding: 26rpx 26rpx 22rpx; margin-bottom: 22rpx; border-radius: 28rpx; background: #fffefa; box-shadow: 0 7rpx 20rpx rgba(72,83,53,.05); }.cat-info { display: flex; align-items: center; gap: 20rpx; }
.cat-icon { width: 86rpx; height: 86rpx; flex-shrink: 0; display: flex; align-items: center; justify-content: center; border-radius: 24rpx; background: #eef0e5; }.cat-icon image { width: 80rpx; height: 80rpx; }
.main { flex: 1; min-width: 0; }.name { font-size: 30rpx; font-weight: 600; }.meta { margin-top: 10rpx; font-size: 23rpx; color: #8b947e; }.dot { padding: 0 8rpx; }.status { padding: 8rpx 14rpx; background: #e8efdd; color: #788c68; font-size: 21rpx; border-radius: 16rpx; flex-shrink: 0; }.status.disabled { background: #f1ede4; color: #aa9478; }
.actions { display: flex; justify-content: flex-end; flex-wrap: wrap; gap: 16rpx; margin-top: 22rpx; padding-top: 20rpx; border-top: 1rpx solid #eeede6; }.action-btn { display: flex; align-items: center; gap: 8rpx; padding: 10rpx 16rpx; border-radius: 16rpx; background: #edf1e6; color: #768c68; font-size: 23rpx; }.action-btn.danger { color: #ba8c73; background: #f4ede4; }
.empty-card { background: #fffefa; border-radius: 28rpx; }.load-state { color: #7e8c79; font-size: 25rpx; padding: 24rpx; }.error { color: #b87761; }
@media (min-width: 600px) { .cat-page { max-width: 1000px; margin: auto; } }
</style>
