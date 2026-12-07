<template>
  <view class="page form-page">
    <view class="section-title">AI 一句话录入</view>
    <view class="card ai-card">
      <view class="ai-row">
        <view class="ai-input-wrap">
          <app-icon name="sparkles" :size="32" color="primary" />
          <input class="ai-input" v-model="aiText" placeholder="如：明天下午3点交电费，高优先级" />
        </view>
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
          <view class="picker-text">{{ categoryName || "请选择" }}
            <app-icon name="chevron-right" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row"><text class="f-label">优先级</text>
        <picker class="f-input" :range="priorityNames" :value="priorityIndex" @change="onPickPriority">
          <view class="picker-text">{{ priorityText[form.priority] }}
            <app-icon name="chevron-right" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row"><text class="f-label">截止时间</text>
        <picker class="f-input" mode="date" :value="datePart" @change="onPickDate">
          <view class="picker-text">{{ form.due_at || "选择截止时间" }}
            <app-icon name="calendar" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row" v-if="form.due_at"><text class="f-label">时刻</text>
        <picker class="f-input" mode="time" :value="timePart" @change="onPickTime">
          <view class="picker-text">{{ timePart || "00:00" }}
            <app-icon name="clock" :size="26" color="grey" />
          </view>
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
import AppIcon from "../../components/app-icon/app-icon.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { AppIcon },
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
    if (!ensureUser()) return;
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

.form-page { padding: 16rpx 0 48rpx; }

.ai-row { display: flex; gap: 16rpx; }
.ai-input-wrap {
  flex: 1; display: flex; align-items: center; gap: 12rpx;
  background: $color-primary-bg; border-radius: $radius;
  padding: 0 24rpx; height: 76rpx;
  .ai-input { flex: 1; font-size: $fs-sub; color: $color-text; }
}
.ai-draft { margin-top: 24rpx; border-top: 1rpx solid $color-line; padding-top: 20rpx; }
.ai-draft-head {
  display: flex; justify-content: space-between; font-size: $fs-caption; color: $color-text-sub;
  padding-bottom: 12rpx;
  .discard { color: $color-danger; }
}
.ai-field {
  display: flex; align-items: center; gap: 16rpx; padding: 12rpx 0;
  .f-label { width: 200rpx; }
  .f-input { border: 1rpx solid $color-line; border-radius: $radius; padding: 12rpx 20rpx; }
}
.ai-missing { color: $color-warn; font-size: $fs-caption; padding: 12rpx 0; }

.picker-text {
  display: flex; align-items: center; justify-content: space-between;
  color: $color-text;
}
</style>
