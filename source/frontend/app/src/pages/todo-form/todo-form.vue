<template>
  <view class="page form-page">
    <view class="todo-landscape" aria-hidden="true"><view class="hill hill-back" /><view class="hill hill-front" /></view>
    <view v-if="loading || loadError" class="load-state"><text>{{ loading ? '正在加载待办信息…' : loadError }}</text><button v-if="loadError" class="retry-btn" @click="fetch">重新加载</button></view>
    <view v-if="categoryError" class="inline-error" @click="loadCategories">{{ categoryError }} · 点击重试</view>
    <!-- AI 辅助录入（解析 → 填入表单 → 用户逐项修改 → 统一保存，解析不写库） -->
    <template v-if="!isEdit">
      <view class="card ai-card">
        <image class="parse-avatar" src="/static/illustrations/todo-ai-chip.png" mode="aspectFit" />
        <view class="ai-card-content"><view class="ai-card-title">AI 一句话录入</view>
        <view class="ai-row">
          <view class="ai-input-wrap">
            <app-icon name="sparkles" :size="32" color="primary" />
            <input class="ai-input" v-model="aiText" placeholder="如：明天下午3点交电费，高优先级" />
          </view>
          <button class="ai-btn" @click="aiParse" :disabled="parsing || saving || saved || loading || !!loadError">{{ parsing ? '解析中' : '解析' }}</button>
        </view></view>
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
      <view class="f-row option-row"><app-icon name="box" :size="46" color="primary" /><text class="f-label">分类</text>
        <picker class="f-input" :range="categoryNames" @change="onPickCategory">
          <view class="picker-text">{{ categoryName || "请选择" }}
            <app-icon name="chevron-right" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row option-row"><app-icon name="alert" :size="46" color="primary" /><text class="f-label">优先级</text>
        <picker class="f-input priority-picker" :range="priorityLabels" :value="priorityIndex" @change="onPickPriority">
          <view class="picker-text">{{ priorityText[form.priority] }}
            <app-icon name="chevron-right" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row option-row"><app-icon name="calendar" :size="46" color="primary" /><text class="f-label">截止时间</text>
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
        <view class="textarea-wrap"><textarea class="f-input description-input" v-model="form.description" placeholder="请输入备注信息…" maxlength="200" /><text class="word-count">{{ form.description.length }}/200</text></view></view>
    </view>

    <view class="card op-card">
      <view v-if="actionError" class="inline-error">{{ actionError }}</view>
      <button class="btn-primary" @click="onSave" :disabled="saving || saved || parsing || loading || !!loadError">{{ saving ? "保存中…" : "保 存" }}</button>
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
      id: null, isEdit: false, saving: false, saved: false, parsing: false,
      loading: false, loadError: '', categoryError: '', actionError: '',
      unloaded: false, lifecycleSerial: 0, categoriesSerial: 0, detailReady: false,
      redirectTimer: null, pendingAiResolve: null, loadingShown: false,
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
    priorityLabels() { return this.priorityNames.map(key => PRIORITY_TEXT[key]); },
    priorityIndex() { return this.priorityNames.indexOf(this.form.priority); },
  },
  onLoad(query = {}) {
    if (!ensureUser()) return;
    if (Object.prototype.hasOwnProperty.call(query, 'id')) {
      this.isEdit = true;
      this.id = /^\d+$/.test(String(query.id)) ? Number(query.id) : null;
      if (!this.validId(this.id)) { this.loadError = '待办编号无效，无法编辑或保存'; return; }
      uni.setNavigationBarTitle({ title: "编辑待办" });
    }
    this.loadCategories();
    if (this.isEdit) this.fetch();
  },
  onUnload() {
    this.unloaded = true; this.lifecycleSerial++; this.categoriesSerial++;
    if (this.redirectTimer !== null) clearTimeout(this.redirectTimer);
    this.redirectTimer = null;
    if (this.pendingAiResolve) this.pendingAiResolve(null);
    this.pendingAiResolve = null;
    if (this.loadingShown) uni.hideLoading();
    this.loadingShown = false;
  },
  methods: {
    validId(value) { return Number.isSafeInteger(value) && value > 0; },
    active(serial) { return !this.unloaded && serial === this.lifecycleSerial; },
    validObject(value) { return !!value && typeof value === 'object' && !Array.isArray(value); },
    validDraft(draft) {
      return this.validObject(draft) && this.validObject(draft.fields)
        && Object.values(draft.fields).every(v => v === null || ['string', 'number', 'boolean'].includes(typeof v))
        && Array.isArray(draft.missing_fields) && draft.missing_fields.every(v => typeof v === 'string')
        && (draft.notes == null || typeof draft.notes === 'string')
        && (draft.confidence == null || (typeof draft.confidence === 'number' && Number.isFinite(draft.confidence)));
    },
    validDetail(t, id) {
      return this.validObject(t) && t.id === id && this.validId(t.id)
        && typeof t.title === 'string' && !!t.title.trim()
        && (t.category_id === null || this.validId(t.category_id))
        && ['LOW', 'MEDIUM', 'HIGH', 'URGENT'].includes(t.priority)
        && (t.description === null || typeof t.description === 'string')
        && (t.due_at === null || (typeof t.due_at === 'string' && /^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}/.test(t.due_at) && Number.isFinite(Date.parse(t.due_at))));
    },
    confirmAiOverwrite(serial) {
      return new Promise((resolve, reject) => {
        let handled = false;
        const finish = (value, error) => {
          if (handled) return;
          handled = true; this.pendingAiResolve = null;
          if (error) reject(error); else resolve(value);
        };
        this.pendingAiResolve = value => finish(value);
        try {
          uni.showModal({ title: '覆盖确认',
            content: '表单中已有填写内容。点「确定」AI 结果将覆盖这些字段；点「取消」仅填入空白字段。',
            success: res => finish(this.active(serial) ? !!res.confirm : null),
            fail: error => finish(null, error || new Error('确认失败')) });
        } catch (error) { finish(null, error); }
      });
    },
    async loadCategories() {
      if (this.unloaded) return;
      const serial = ++this.categoriesSerial;
      this.categoryError = '';
      try {
        const data = await apiTodoCategories();
        if (this.unloaded || serial !== this.categoriesSerial) return;
        if (!data || !Array.isArray(data.list) || !data.list.every(c => c && this.validId(c.id) && typeof c.name === 'string' && c.name.trim())) throw new Error('分类响应无效');
        this.categories = data.list;
      } catch (e) { if (!this.unloaded && serial === this.categoriesSerial) this.categoryError = '分类加载失败，暂可填写其他信息'; }
    },
    async fetch() {
      if (this.unloaded || this.loading || this.saving || this.saved || this.parsing) return;
      if (!this.validId(this.id)) { this.loadError = '待办编号无效，无法编辑或保存'; return; }
      const id = this.id, serial = this.lifecycleSerial;
      this.detailReady = false;
      this.loading = true; this.loadError = '';
      try {
      const t = await apiTodo(id);
      if (!this.active(serial)) return;
      if (!this.validDetail(t, id)) throw new Error('详情响应无效');
      this.form = {
        title: t.title, category_id: t.category_id, priority: t.priority,
        due_at: t.due_at ? t.due_at.replace("T", " ").slice(0, 16) : "",
        description: t.description || "",
      };
      if (t.due_at) {
        this.datePart = t.due_at.slice(0, 10);
        this.timePart = t.due_at.slice(11, 16) || "12:00";
      }
      this.detailReady = true;
      } catch (e) { if (this.active(serial)) this.loadError = '待办信息加载失败，请重试后再保存'; }
      finally { if (this.active(serial)) this.loading = false; }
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
      if (this.unloaded || this.parsing || this.saving || this.saved || this.loading || this.loadError || this.isEdit) return;
      this.actionError = '';
      if (!this.aiText.trim()) return uni.showToast({ title: "请输入一句话描述", icon: "none" });
      const serial = this.lifecycleSerial, text = this.aiText.trim();
      this.parsing = true;
      try {
        this.loadingShown = true; uni.showLoading({ title: "AI 解析中" });
        const draft = await apiAiParse({ text, expected_type: "todo" });
        if (!this.active(serial)) return;
        if (!this.validDraft(draft)) throw new Error('AI 响应无效');
        uni.hideLoading(); this.loadingShown = false;
        await this.applyAiResult(draft, serial);
      } catch (e) {
        if (this.active(serial)) this.actionError = 'AI 解析失败，已保留填写内容，可重试或手动录入';
      } finally {
        if (this.active(serial)) {
          this.parsing = false;
          if (this.loadingShown) uni.hideLoading();
          this.loadingShown = false;
        }
      }
    },
    formIsDirty() {
      return !!(this.form.title || this.form.description || this.form.due_at)
        || this.form.category_id !== null || this.form.priority !== "MEDIUM";
    },
    async applyAiResult(draft, serial = this.lifecycleSerial) {
      if (!this.active(serial) || this.saved || this.saving || !this.validDraft(draft)) return;
      const f = { ...draft.fields };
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
        if (typeof f.due_at === 'string' && /^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}/.test(f.due_at) && Number.isFinite(Date.parse(f.due_at)) && (overwrite || !this.form.due_at)) {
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
      const overwrite = this.formIsDirty() ? await this.confirmAiOverwrite(serial) : true;
      if (overwrite === null || !this.active(serial) || this.saved || this.saving) return;
      doApply(overwrite);
      this.aiText = "";
    },
    async onSave() {
      if (this.unloaded || this.saving || this.saved || this.parsing || this.loading || this.loadError || (this.isEdit && (!this.validId(this.id) || !this.detailReady))) return;
      this.actionError = '';
      if (!this.form.title.trim()) return uni.showToast({ title: "标题必填", icon: "none" });
      const serial = this.lifecycleSerial, id = this.id, isEdit = this.isEdit;
      this.saving = true;
      // 创建和编辑均使用快照，不传递可继续修改的表单引用。
      const payload = { ...this.form, source: this.aiApplied ? "AI" : "MANUAL" };
      try {
        const result = isEdit ? await apiUpdateTodo(id, payload) : await apiCreateTodo(payload);
        if (!this.active(serial)) return;
        if (!result || !this.validId(result.id) || (isEdit && result.id !== id)) throw new Error('保存响应无效');
        this.saved = true; this.aiApplied = false;
        uni.showToast({ title: "已保存", icon: "success" });
        this.redirectTimer = setTimeout(() => {
          if (!this.active(serial)) return;
          this.redirectTimer = null;
          uni.navigateBack();
        }, 600);
      } catch (e) {
        if (this.active(serial)) this.actionError = '保存失败，已保留填写内容，请重试';
      } finally {
        if (this.active(serial)) this.saving = false;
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
/* 第二次效果图：大面积白色待办表单与绿色保存胶囊。 */
.form-page { background:#f7f5ef; padding:28rpx 0 60rpx; color:#2d362e; }.form-page .section-title { display:none; }.form-page .card { margin:0 28rpx 32rpx; border-radius:32rpx; padding:28rpx; background:white; box-shadow:0 10rpx 22rpx rgba(84,99,72,.06); }.form-page .ai-card { background:#f3f8ef; padding:20rpx; margin-bottom:36rpx; }.ai-card-title { display:flex; align-items:center; gap:16rpx; font-size:26rpx; font-weight:600; margin-bottom:12rpx; }.ai-row { align-items:center; gap:12rpx; }.ai-input-wrap { background:white; border:1rpx solid #e5ebe0; border-radius:22rpx; height:58rpx; padding:0 16rpx; .ai-input { font-size:20rpx; } }.ai-btn { background:#70936f; color:white; font-size:26rpx; font-weight:600; padding:18rpx 24rpx; border-radius:34rpx; }.form-page .f-row { padding:24rpx 0; min-height:66rpx; border-color:#eeeeea; gap:22rpx; }.form-page .f-label { width:160rpx; font-size:28rpx; color:#30372f; font-weight:500; }.form-page .f-input { flex:1; min-width:0; font-size:25rpx; }.picker-text { color:#989e94; font-size:24rpx; }.form-page .f-row:first-child { flex-direction:column; align-items:stretch; padding-top:8rpx; padding-bottom:36rpx; .f-label { width:auto; border-left:6rpx solid #749573; padding-left:18rpx; }.f-input { flex:auto; border:1rpx solid #e4e4df; border-radius:24rpx; background:#f8f8f7; height:86rpx; padding:0 28rpx; } }.form-page .f-row:last-child { flex-direction:column; align-items:stretch; border-bottom:0; padding-bottom:0; .f-label { width:auto; border-left:6rpx solid #749573; padding-left:18rpx; } }.form-page .description-input { width:100%; height:174rpx; padding:24rpx; border:1rpx solid #e4e4df; background:#f8f8f7; border-radius:24rpx; box-sizing:border-box; }.form-page .op-card { background:transparent; padding:0; margin-top:46rpx; box-shadow:none; }.op-card .btn-primary { background:#70936f; color:white; border-radius:50rpx; height:94rpx; font-size:34rpx; font-weight:600; display:flex; align-items:center; justify-content:center; box-shadow:0 10rpx 18rpx rgba(84,104,74,.08); }
/* 原生导航下保留轻景观留白，主体是可编辑的真实待办字段。 */
.form-page { position:relative; isolation:isolate; min-height:100vh; padding:126rpx 0 54rpx; background:#f8f6f0 url("/static/illustrations/todo-form-hero.png") no-repeat top center / 100% auto; }
.todo-landscape { position:absolute; left:0; right:0; top:0; height:160rpx; overflow:hidden; pointer-events:none; z-index:-1; }
.hill { position:absolute; width:120%; height:130rpx; border-radius:50%; background:#edf4e6; }
.hill-back { top:-20rpx; left:-38%; transform:rotate(13deg); }
.hill-front { top:65rpx; right:-30%; background:#e6f0e0; transform:rotate(-12deg); }
.form-page .card { margin:0 28rpx 34rpx; padding:28rpx; border-radius:28rpx; background:#fff; box-shadow:0 10rpx 20rpx rgba(63,79,55,.06); }
.form-page .ai-card { display:flex; flex-wrap:wrap; align-items:center; gap:12rpx; padding:16rpx 18rpx; background:#f6faf2; border:14rpx solid #fff; margin-bottom:36rpx; }
.parse-avatar { width:86rpx; height:86rpx; flex-shrink:0; }
.ai-card-content { flex:1; min-width:0; }
.ai-card-title { padding:0; margin:0 0 6rpx; font-size:25rpx; font-weight:500; }
.ai-row { gap:10rpx; }
.ai-input-wrap { padding:0 14rpx; height:54rpx; border-radius:20rpx; border:1rpx solid #e8ece2; background:#fff; }
.ai-input-wrap .ai-input { font-size:19rpx; min-width:0; }
.ai-input-wrap .app-icon { display:none; }
.ai-btn { margin:-32rpx 0 0; padding:0 20rpx; height:74rpx; min-width:100rpx; border-radius:28rpx; font-size:26rpx; background:#64896c; line-height:74rpx; flex-shrink:0; }
.ai-btn::after { border:0; }
.ai-btn[disabled] { background:#a3b29d; color:white; }
.ai-draft { width:100%; flex-basis:100%; }
.form-page .f-row { display:flex; align-items:center; gap:20rpx; min-height:102rpx; padding:0; border-color:#efefeb; }
.form-page .f-label { font-size:29rpx; width:160rpx; }
.form-page .option-row .f-label { flex:1; width:auto; }
.form-page .option-row .f-input { flex:1.3; text-align:right; font-size:24rpx; }
.option-row .picker-text { justify-content:flex-end; gap:28rpx; }
.form-page .f-row:first-child { padding:8rpx 0 36rpx; min-height:0; gap:18rpx; }
.form-page .f-row:first-child .f-label,.form-page .f-row:last-child .f-label { border-left:6rpx solid #6b8e70; padding-left:18rpx; font-size:28rpx; font-weight:500; }
.form-page .f-row:first-child .f-input { height:84rpx; padding:0 28rpx; border-color:#e4e5e1; background:#f8f8f8; border-radius:22rpx; font-size:27rpx; }
.priority-picker .picker-text { display:flex; justify-content:space-between; background:#e6f0e2; border-radius:40rpx; padding:9rpx 22rpx; color:#527259; font-size:25rpx; }
.form-page .f-row:last-child { padding:28rpx 0 8rpx; gap:18rpx; min-height:0; }
.textarea-wrap { position:relative; width:100%; }
.form-page .description-input { width:100%; height:180rpx; padding:24rpx 28rpx 40rpx; border:1rpx solid #e4e5e1; background:#f8f8f8; border-radius:22rpx; font-size:27rpx; box-sizing:border-box; }
.word-count { position:absolute; bottom:14rpx; right:18rpx; font-size:21rpx; color:#969a92; }
.form-page .op-card { padding:0; margin-top:48rpx; background:transparent; box-shadow:none; }
.op-card .btn-primary { height:92rpx; font-size:34rpx; background:#64896c; border-radius:48rpx; }
.inline-error,.load-state { margin:14rpx 28rpx; padding:18rpx; border-radius:16rpx; background:#fff1e8; color:#936b50; font-size:23rpx; line-height:1.5; }
.op-card .inline-error { margin:0 0 18rpx; }
.retry-btn { margin-top:14rpx; background:#fff; color:#597c60; font-size:24rpx; }
</style>
