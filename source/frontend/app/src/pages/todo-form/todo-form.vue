<template>
  <view class="page form-page">
    <!-- AI 辅助录入（解析 → 填入表单 → 用户逐项修改 → 统一保存，解析不写库） -->
    <template v-if="!isEdit">
      <view class="section-title">AI 一句话录入</view>
      <view class="card ai-card">
        <view class="ai-row">
          <view class="ai-input-wrap">
            <app-icon name="sparkles" :size="32" color="primary" />
            <input class="ai-input" v-model="aiText" placeholder="如：明天下午3点交电费，高优先级" />
          </view>
          <view class="ai-btn" @click="aiParse">解析</view>
        </view>
        <view v-if="aiResult" class="ai-draft">
          <view class="ai-draft-head">
            <text>已填入 {{ aiResult.count }} 项（置信度 {{ aiResult.confidence ?? "—" }}）</text>
            <text class="discard" @click="aiResult = null">收起</text>
          </view>
          <view class="ai-field" v-for="(v, k) in aiResult.display" :key="k">
            <text class="f-label">{{ k }}</text>
            <text class="f-value">{{ v === "" || v === null || v === undefined ? "未识别" : v }}</text>
          </view>
          <view v-if="aiResult.notes" class="ai-notes">AI 备注：{{ aiResult.notes }}</view>
          <view v-if="aiResult.missing_fields.length" class="ai-missing">
            必填缺失：{{ aiResult.missing_fields.join("、") }}，请在下方表单手动补填
          </view>
          <view class="ai-tip">解析结果已填入下方表单，可逐项修改；点击"保 存"后才会创建待办</view>
        </view>
      </view>
    </template>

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
import { apiTodo, apiCreateTodo, apiUpdateTodo, apiTodoCategories, apiAiParse } from "../../api";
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
      aiText: "", aiDraft: null, aiResult: null, aiApplied: false,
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
    // ---------- AI 两阶段（解析 → 填表 → 用户修改 → 统一保存，解析不写库） ----------
    async aiParse() {
      if (!this.aiText.trim()) return uni.showToast({ title: "请输入一句话描述", icon: "none" });
      uni.showLoading({ title: "AI 解析中" });
      try {
        const draft = await apiAiParse({ text: this.aiText.trim(), expected_type: "todo" });
        this.applyAiResult(draft);
      } catch (e) {
        // 解析失败：保留用户已填内容，可手动录入
      } finally {
        uni.hideLoading();
      }
    },
    formIsDirty() {
      return !!(this.form.title || this.form.description || this.form.due_at)
        || this.form.category_id !== null || this.form.priority !== "MEDIUM";
    },
    applyAiResult(draft) {
      const f = draft.fields || {};
      const str = (v) => (v === null || v === undefined ? "" : String(v).trim());
      const doApply = (overwrite) => {
        const filled = [];
        const title = str(f.title);
        if (title && (overwrite || !this.form.title)) {
          this.form.title = title.slice(0, 200); filled.push("title");
        }
        const desc = str(f.description);
        if (desc && (overwrite || !this.form.description)) {
          this.form.description = desc; filled.push("description");
        }
        if (["LOW", "MEDIUM", "HIGH", "URGENT"].includes(f.priority)
            && (overwrite || this.form.priority === "MEDIUM")) {
          this.form.priority = f.priority; filled.push("priority");
        }
        // 截止时间：ISO → 日期/时刻拆分填入选择器，非法值忽略不阻断
        if (f.due_at && (overwrite || !this.form.due_at)) {
          const s = String(f.due_at);
          const d = s.slice(0, 10);
          const t = s.slice(11, 16) || "12:00";
          this.datePart = d; this.timePart = t;
          this.form.due_at = `${d} ${t}:00`;
          filled.push("due_at");
        }
        // category 名称 → category_id；映射失败不阻断
        if (str(f.category) && (overwrite || this.form.category_id === null)) {
          const c = this.categories.find((x) => x.name === str(f.category));
          if (c) { this.form.category_id = c.id; filled.push("category_id"); }
          else uni.showToast({ title: `分类「${str(f.category)}」未匹配，请手动选择`, icon: "none" });
        }
        this.aiApplied = filled.length > 0;
        this.aiResult = {
          count: filled.length, confidence: draft.confidence, notes: draft.notes,
          missing_fields: draft.missing_fields || [],
          display: {
            "标题": title, "分类": str(f.category), "优先级": f.priority || "",
            "截止时间": f.due_at ? str(f.due_at).replace("T", " ") : "", "备注": desc,
          },
        };
        if (filled.length) uni.showToast({ title: `已填入 ${filled.length} 项，请核对后保存`, icon: "none" });
        else uni.showToast({ title: "AI 未识别到可填字段，请手动录入", icon: "none" });
      };
      // 再次解析覆盖策略：表单已有输入时必须明确确认
      if (this.formIsDirty()) {
        uni.showModal({
          title: "覆盖确认",
          content: "表单中已有填写内容。点「确定」AI 结果将覆盖这些字段；点「取消」仅填入空白字段。",
          success: (res) => doApply(!!res.confirm),
        });
      } else {
        doApply(true);
      }
      this.aiText = "";
    },
    async onSave() {
      if (!this.form.title.trim()) return uni.showToast({ title: "标题必填", icon: "none" });
      this.saving = true;
      // 统一入库路径：AI 解析与手动录入共用普通创建接口
      const payload = { ...this.form, source: this.aiApplied ? "AI" : "MANUAL" };
      try {
        if (this.isEdit) {
          await apiUpdateTodo(this.id, this.form);
        } else {
          await apiCreateTodo(payload);
          this.aiApplied = false;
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
  .f-value { color: $color-text; font-size: $fs-sub; word-break: break-all; }
}
.ai-notes { color: $color-text-sub; font-size: $fs-caption; padding: 8rpx 0; }
.ai-tip { color: $color-primary; font-size: $fs-caption; padding-top: 8rpx; }
.ai-missing { color: $color-warn; font-size: $fs-caption; padding: 12rpx 0; }

.picker-text {
  display: flex; align-items: center; justify-content: space-between;
  color: $color-text;
}
</style>
