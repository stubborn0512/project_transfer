<template>
  <view class="page form-page">
    <view class="section-title">AI 一句话录入</view>
    <view class="card ai-card">
      <view class="ai-row">
        <input class="input ai-input" v-model="aiText" placeholder="如：明天下午3点交电费，高优先级" />
        <view class="ai-btn" @click="aiParse">解析</view>
      </view>
      <view v-if="aiDraft" class="ai-draft">
        <view class="ai-draft-head">
          <text>AI 解析结果（置信度 {{ aiDraft.confidence ?? "—" }}）</text>
          <text class="discard" @click="aiDraft = null">放弃</text>
        </view>
        <view class="ai-field" v-for="(v, k) in aiDraft.fields" :key="k">
          <text class="f-label">{{ aiDraft.field_meta.labels[k] || k }}</text>
          <input class="f-input" v-model="aiDraft.fields[k]" />
        </view>
        <view v-if="aiDraft.missing_fields.length" class="ai-missing">
          必填缺失：{{ aiDraft.missing_fields.join("、") }}
        </view>
        <button class="btn-primary" @click="aiConfirm">确认保存为待办</button>
      </view>
    </view>

    <view class="section-title">{{ isEdit ? "编辑待办" : "新建待办" }}</view>
    <view class="card form">
      <view class="f-row"><text class="f-label">标题 *</text>
        <input class="f-input" v-model="form.title" placeholder="必填" /></view>
      <view class="f-row"><text class="f-label">分类</text>
        <picker class="f-input" :range="categoryNames" @change="onPickCategory">
          <view>{{ categoryName || "请选择" }}</view>
        </picker></view>
      <view class="f-row"><text class="f-label">优先级</text>
        <picker class="f-input" :range="priorityNames" :value="priorityIndex" @change="onPickPriority">
          <view>{{ priorityText[form.priority] }}</view>
        </picker></view>
      <view class="f-row"><text class="f-label">截止时间</text>
        <picker class="f-input" mode="date" :value="datePart" @change="onPickDate">
          <view>{{ form.due_at || "选择截止时间" }}</view>
        </picker></view>
      <view class="f-row" v-if="form.due_at"><text class="f-label">时刻</text>
        <picker class="f-input" mode="time" :value="timePart" @change="onPickTime">
          <view>{{ timePart || "00:00" }}</view>
        </picker></view>
      <view class="f-row"><text class="f-label">备注</text>
        <input class="f-input" v-model="form.description" /></view>
    </view>

    <view class="card op-card">
      <button class="btn-primary" @click="onSave" :disabled="saving">{{ saving ? "保存中…" : "保 存" }}</button>
    </view>
  </view>
</template>

<script>
import { apiTodo, apiCreateTodo, apiUpdateTodo, apiTodoCategories, apiAiParse, apiAiConfirm } from "../../api";
import { PRIORITY_TEXT } from "../../utils/format";

export default {
  data() {
    return {
      id: null, isEdit: false, saving: false,
      categories: [],
      form: { title: "", category_id: null, priority: "MEDIUM", due_at: "", description: "" },
      datePart: "", timePart: "12:00",
      aiText: "", aiDraft: null,
      priorityText: PRIORITY_TEXT,
    };
  },
  computed: {
    categoryNames() { return this.categories.map((c) => c.name); },
    categoryName() {
      const c = this.categories.find((x) => x.id === this.form.category_id);
      return c ? c.name : "";
    },
    priorityNames() { return Object.keys(PRIORITY_TEXT); },
    priorityIndex() { return this.priorityNames.indexOf(this.form.priority); },
  },
  onLoad(query) {
    if (query.id) {
      this.id = Number(query.id);
      this.isEdit = true;
      uni.setNavigationBarTitle({ title: "编辑待办" });
    }
    this.loadCategories();
    if (this.id) this.fetch();
  },
  methods: {
    async loadCategories() {
      const data = await apiTodoCategories();
      this.categories = data.list || [];
    },
    async fetch() {
      const t = await apiTodo(this.id);
      this.form = {
        title: t.title, category_id: t.category_id, priority: t.priority,
        due_at: t.due_at ? t.due_at.replace("T", " ").slice(0, 16) : "",
        description: t.description || "",
      };
      if (t.due_at) {
        this.datePart = t.due_at.slice(0, 10);
        this.timePart = t.due_at.slice(11, 16) || "12:00";
      }
    },
    onPickCategory(e) {
      const c = this.categories[Number(e.detail.value)];
      if (c) this.form.category_id = c.id;
    },
    onPickPriority(e) {
      this.form.priority = this.priorityNames[Number(e.detail.value)];
    },
    onPickDate(e) {
      this.datePart = e.detail.value;
      this.form.due_at = `${this.datePart} ${this.timePart}:00`;
    },
    onPickTime(e) {
      this.timePart = e.detail.value;
      if (this.datePart) this.form.due_at = `${this.datePart} ${this.timePart}:00`;
    },
    async aiParse() {
      if (!this.aiText.trim()) return uni.showToast({ title: "请输入一句话描述", icon: "none" });
      uni.showLoading({ title: "AI 解析中" });
      try {
        this.aiDraft = await apiAiParse({ text: this.aiText.trim(), expected_type: "todo" });
      } catch (e) {
      } finally {
        uni.hideLoading();
      }
    },
    async aiConfirm() {
      try {
        const data = await apiAiConfirm({ draft_id: this.aiDraft.draft_id, payload: this.aiDraft.fields, target: "todo" });
        uni.showToast({ title: "已保存入库", icon: "success" });
        this.aiDraft = null;
        this.aiText = "";
        setTimeout(() => uni.switchTab({ url: "/pages/todos/todos" }), 800);
      } catch (e) {}
    },
    async onSave() {
      if (!this.form.title.trim()) return uni.showToast({ title: "标题必填", icon: "none" });
      this.saving = true;
      try {
        if (this.isEdit) {
          await apiUpdateTodo(this.id, this.form);
        } else {
          await apiCreateTodo(this.form);
        }
        uni.showToast({ title: "已保存", icon: "success" });
        setTimeout(() => uni.navigateBack(), 600);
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

.form-page { padding: 24rpx 0 40rpx; }
.f-row {
  display: flex; align-items: center; gap: 20rpx; padding: 16rpx 0;
  border-bottom: 1rpx solid $color-line;
  &:last-child { border-bottom: none; }
}
.f-label { width: 180rpx; flex-shrink: 0; font-size: 26rpx; color: $color-text-sub; }
.f-input { flex: 1; font-size: 28rpx; }
.ai-row { display: flex; gap: 16rpx; }
.ai-input { flex: 1; }
.ai-btn {
  padding: 0 36rpx; line-height: 72rpx; background: $color-primary; color: #fff;
  border-radius: $radius; font-size: 26rpx; flex-shrink: 0;
}
.ai-draft { margin-top: 24rpx; border-top: 1rpx solid $color-line; padding-top: 16rpx; }
.ai-draft-head {
  display: flex; justify-content: space-between; font-size: 24rpx; color: $color-text-sub;
  padding-bottom: 8rpx;
  .discard { color: $color-danger; }
}
.ai-field {
  display: flex; align-items: center; gap: 16rpx; padding: 10rpx 0;
  .f-label { width: 200rpx; }
  .f-input { border: 1rpx solid $color-line; border-radius: $radius; padding: 10rpx 16rpx; }
}
.ai-missing { color: $color-warn; font-size: 24rpx; padding: 10rpx 0; }
</style>
