<template>
  <view class="page form-page">
    <view v-if="loading || loadError" class="load-state"><text>{{ loading ? '正在加载物品信息…' : loadError }}</text><button v-if="loadError" class="retry-btn" @click="fetch">重新加载</button></view>
    <view v-if="categoryError" class="inline-error" @click="loadCategories">{{ categoryError }} · 点击重试</view>
    <!-- AI 辅助录入（F08 两阶段：解析 → 填入表单 → 用户逐项修改 → 统一保存入库。
         AI 解析绝不直接写库，最终入库只走下方统一"保存"按钮） -->
    <template v-if="!isEdit">
      <view class="card ai-card">
        <image class="ai-sprig" src="/static/illustrations/profile-leaf-sprig.png" mode="aspectFit" aria-hidden="true" />
        <view class="ai-card-title"><image class="parse-avatar" src="/static/illustrations/ai-assistant-avatar.png" mode="aspectFit" /><view><text>AI 一句话录入</text><view class="ai-caption">描述物品信息，解析后请逐项核对</view></view></view>
        <view class="ai-row">
          <view class="ai-input-wrap">
            <app-icon name="sparkles" :size="32" color="primary" />
            <input class="ai-input" v-model="aiText"
                   placeholder="如：昨天买的牛奶两箱放冰箱保质期7天" />
          </view>
          <button class="ai-btn" @click="aiParse" :disabled="parsing || uploading || saving || saved || loading || !!loadError">{{ parsing ? '解析中' : '解析' }}</button>
        </view>
        <!-- 解析结果摘要（编辑在下方主表单进行） -->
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
          <view class="ai-tip">解析结果已填入下方表单，可逐项修改，图片需手动上传；点击"保 存"后才会创建物品</view>
        </view>
      </view>
    </template>

    <!-- 手动表单（字段左侧统一线性图标列，沿用现有图标库，不新增栅格图标） -->
    <view class="section-title">基础信息</view>
    <view class="card form">
      <view class="f-row"><view class="f-label"><app-icon name="edit" :size="28" color="grey" /><text>名称 <text class="req">*</text></text></view>
        <input class="f-input" v-model="form.name" placeholder="必填" /></view>
      <view class="f-row"><view class="f-label"><app-icon name="tag" :size="28" color="grey" /><text>分类</text></view>
        <picker class="f-input" :range="categoryNames" @change="onPickCategory">
          <view class="picker-text">{{ categoryName || "请选择" }}
            <app-icon name="chevron-right" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row"><view class="f-label"><app-icon name="box" :size="28" color="grey" /><text>规格型号</text></view>
        <input class="f-input" v-model="form.spec_model" /></view>
      <view class="f-row"><view class="f-label"><app-icon name="map-pin" :size="28" color="grey" /><text>存放位置</text></view>
        <input class="f-input" v-model="form.location" placeholder="如：冰箱 / 储物柜" /></view>
      <view class="f-row quantity-row"><view class="f-label"><app-icon name="list-check" :size="28" color="grey" /><text>数量</text></view>
        <view class="quantity-fields"><input class="f-input quantity-input" type="number" v-model="form.quantity" /><text class="unit-label">单位</text><input class="f-input unit-input" v-model="form.unit" placeholder="件 / 箱 / 包" /></view></view>
    </view>
    <view class="section-title">购买信息</view>
    <view class="card form">
      <view class="f-row"><view class="f-label"><app-icon name="calendar" :size="28" color="grey" /><text>购买日期</text></view>
        <picker class="f-input" mode="date" :value="form.purchase_date" @change="d => form.purchase_date = d.detail.value">
          <view class="picker-text">{{ form.purchase_date || "选择日期" }}
            <app-icon name="calendar" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row"><view class="f-label"><app-icon name="tag" :size="28" color="grey" /><text>购买渠道</text></view>
        <input class="f-input" v-model="form.purchase_channel" /></view>
      <view class="f-row"><view class="f-label"><app-icon name="wallet" :size="28" color="grey" /><text>支出金额(元)</text></view>
        <input class="f-input" type="digit" v-model="form.purchase_amount" /></view>
    </view>
    <view class="section-title">有效期与保修</view>
    <view class="card form">
      <view class="f-row"><view class="f-label"><app-icon name="clock" :size="28" color="grey" /><text>有效期至</text></view>
        <picker class="f-input" mode="date" :value="form.expiry_date" @change="d => form.expiry_date = d.detail.value">
          <view class="picker-text">{{ form.expiry_date || "选择日期" }}
            <app-icon name="calendar" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row"><view class="f-label"><app-icon name="shield" :size="28" color="grey" /><text>保修到期</text></view>
        <picker class="f-input" mode="date" :value="form.warranty_end_date" @change="d => form.warranty_end_date = d.detail.value">
          <view class="picker-text">{{ form.warranty_end_date || "选择日期" }}
            <app-icon name="calendar" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row"><view class="f-label"><app-icon name="refresh" :size="28" color="grey" /><text>耗材属性</text></view>
        <switch :checked="form.is_consumable" @change="e => form.is_consumable = e.detail.value" color="#5E8068" /></view>
      <view class="f-row" v-if="form.is_consumable"><view class="f-label"><app-icon name="clock" :size="28" color="grey" /><text>更换周期(天)</text></view>
        <input class="f-input" type="number" v-model="form.replacement_cycle_days" /></view>
      <view class="f-row remark-row"><view class="f-label"><app-icon name="edit" :size="28" color="grey" /><text>备注</text></view>
        <view class="textarea-wrap"><textarea class="f-input remark-input" v-model="form.remark" placeholder="请输入备注信息…" maxlength="200" /><text class="word-count">{{ form.remark.length }}/200</text></view></view>

    </view>
    <view class="section-title">物品图片</view>
    <view class="card photo-card">
      <!-- 单图上传（Q5） -->
      <view class="f-row photo-row">
        <view class="img-area" @click="chooseImage">
          <image v-if="form.image_url" class="img" :src="uploadPrefix + form.image_url" mode="aspectFill" />
          <view v-else class="img-add">
            <app-icon name="upload" :size="58" color="primary" />
            <text class="img-add-text">{{ uploading ? '上传中…' : '上传图片' }}</text>
          </view>
        </view></view>
    </view>

    <view class="card op-card">
      <view v-if="actionError" class="inline-error">{{ actionError }}</view>
      <button class="btn-primary" @click="onSave" :disabled="saving || saved || parsing || uploading || loading || !!loadError">{{ saving ? "保存中…" : "保 存" }}</button>
    </view>
  </view>
</template>

<script>
import { apiItem, apiCreateItem, apiUpdateItem, apiCategories, apiAiParse, apiUploadImage } from "../../api";
import config from "../../config";
import AppIcon from "../../components/app-icon/app-icon.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { AppIcon },
  data() {
    return {
      id: null, isEdit: false, saving: false, saved: false, parsing: false, uploading: false,
      loading: false, loadError: '', categoryError: '', actionError: '',
      unloaded: false, lifecycleSerial: 0, categoriesSerial: 0, detailReady: false,
      redirectTimer: null, pendingAiResolve: null, loadingShown: false,
      categories: [],
      form: {
        name: "", category_id: null, spec_model: "", location: "",
        quantity: 1, unit: "件", purchase_date: "", purchase_channel: "",
        purchase_amount: "", expiry_date: "", warranty_end_date: "",
        is_consumable: false, replacement_cycle_days: "", remark: "", image_url: "",
      },
      aiText: "", aiDraft: null, aiResult: null, aiApplied: false,
      uploadPrefix: config.UPLOAD_PREFIX,
    };
  },
  computed: {
    categoryNames() {
      return this.categories.map((c) => c.name);
    },
    categoryName() {
      const c = this.categories.find((x) => x.id === this.form.category_id);
      return c ? c.name : "";
    },
  },
  onLoad(query = {}) {
    if (!ensureUser()) return;
    if (Object.prototype.hasOwnProperty.call(query, 'id')) {
      this.isEdit = true;
      this.id = /^\d+$/.test(String(query.id)) ? Number(query.id) : null;
      if (!this.validId(this.id)) { this.loadError = '物品编号无效，无法编辑或保存'; return; }
      uni.setNavigationBarTitle({ title: "编辑物品" });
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
    validImageUrl(value) { return typeof value === 'string' && /^\/uploads\/[A-Za-z0-9_-]+\.(?:jpe?g|png|webp)$/i.test(value); },
    validDetail(it, id) {
      const textFields = ['spec_model', 'location', 'unit', 'purchase_channel', 'remark'];
      const dateFields = ['purchase_date', 'expiry_date', 'warranty_end_date'];
      return this.validObject(it) && it.id === id && this.validId(it.id)
        && typeof it.name === 'string' && !!it.name.trim()
        && (it.category_id === null || this.validId(it.category_id))
        && Number.isSafeInteger(it.quantity) && it.quantity >= 0 && typeof it.is_consumable === 'boolean'
        && textFields.every(k => it[k] === null || typeof it[k] === 'string')
        && dateFields.every(k => it[k] === null || (typeof it[k] === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(it[k])))
        && (it.purchase_amount === null || (typeof it.purchase_amount === 'number' && Number.isFinite(it.purchase_amount) && it.purchase_amount >= 0))
        && (it.replacement_cycle_days === null || (Number.isSafeInteger(it.replacement_cycle_days) && it.replacement_cycle_days > 0))
        && (it.image_url === null || it.image_url === '' || this.validImageUrl(it.image_url));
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
        const data = await apiCategories();
        if (this.unloaded || serial !== this.categoriesSerial) return;
        if (!data || !Array.isArray(data.list) || !data.list.every(c => c && this.validId(c.id) && typeof c.name === 'string' && c.name.trim())) throw new Error('分类响应无效');
        this.categories = data.list;
      } catch (e) { if (!this.unloaded && serial === this.categoriesSerial) this.categoryError = '分类加载失败，暂可填写其他信息'; }
    },
    async fetch() {
      if (this.unloaded || this.loading || this.saving || this.saved || this.parsing || this.uploading) return;
      if (!this.validId(this.id)) { this.loadError = '物品编号无效，无法编辑或保存'; return; }
      const id = this.id, serial = this.lifecycleSerial;
      this.detailReady = false;
      this.loading = true; this.loadError = '';
      try {
      const it = await apiItem(id);
      if (!this.active(serial)) return;
      if (!this.validDetail(it, id)) throw new Error('详情响应无效');
      this.form = {
        name: it.name, category_id: it.category_id, spec_model: it.spec_model || "",
        location: it.location || "", quantity: it.quantity, unit: it.unit || "件",
        purchase_date: it.purchase_date || "", purchase_channel: it.purchase_channel || "",
        purchase_amount: it.purchase_amount !== null ? String(it.purchase_amount) : "",
        expiry_date: it.expiry_date || "", warranty_end_date: it.warranty_end_date || "",
        is_consumable: it.is_consumable,
        replacement_cycle_days: it.replacement_cycle_days ? String(it.replacement_cycle_days) : "",
        remark: it.remark || "", image_url: it.image_url || "",
      };
      this.detailReady = true;
      } catch (e) { if (this.active(serial)) this.loadError = '物品信息加载失败，请重试后再保存'; }
      finally { if (this.active(serial)) this.loading = false; }
    },
    onPickCategory(e) {
      const c = this.categories[Number(e.detail.value)];
      if (c) this.form.category_id = c.id;
    },
    async chooseImage() {
      if (this.unloaded || this.uploading || this.parsing || this.saving || this.saved || this.loading || this.loadError || (this.isEdit && !this.detailReady)) return;
      const serial = this.lifecycleSerial;
      this.uploading = true; // 选择器打开前即锁定，避免选择期间保存或解析
      this.actionError = '';
      try {
        const res = await uni.chooseImage({ count: 1, sizeType: ['compressed'] });
        if (!this.active(serial)) return;
        if (!res || !Array.isArray(res.tempFilePaths) || typeof res.tempFilePaths[0] !== 'string' || !res.tempFilePaths[0].trim()) throw new Error('图片选择响应无效');
        const filePath = res.tempFilePaths[0];
        this.loadingShown = true; uni.showLoading({ title: '上传中' });
        const data = await apiUploadImage(filePath);
        if (!this.active(serial)) return;
        if (!data || !this.validImageUrl(data.image_url)) throw new Error('上传响应无效');
        this.form.image_url = data.image_url;
      } catch (e) {
        if (this.active(serial) && !String((e && e.errMsg) || '').includes('cancel')) this.actionError = '图片上传失败，请重新选择';
      } finally {
        if (this.active(serial)) {
          if (this.loadingShown) uni.hideLoading();
          this.loadingShown = false; this.uploading = false;
        }
      }
    },
    // ---------- AI 两阶段（解析 → 填表 → 用户修改 → 统一保存，解析不写库） ----------
    async aiParse() {
      if (this.unloaded || this.parsing || this.uploading || this.saving || this.saved || this.loading || this.loadError || this.isEdit) return;
      this.actionError = '';
      if (!this.aiText.trim()) return uni.showToast({ title: "请输入一句话描述", icon: "none" });
      const serial = this.lifecycleSerial, text = this.aiText.trim();
      this.parsing = true;
      try {
        this.loadingShown = true; uni.showLoading({ title: "AI 解析中" });
        const draft = await apiAiParse({ text, expected_type: "item" });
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
    // 字段空值判定（AI 未识别字段保持空白/默认，不覆盖手动输入）
    fieldIsEmpty(key) {
      const v = this.form[key];
      if (key === "category_id") return v === null;
      if (key === "quantity") return v === "" || v === 1;
      if (key === "unit") return !v || v === "件";
      if (key === "is_consumable") return !v;
      return v === "" || v === null || v === undefined;
    },
    formIsDirty() {
      const keys = ["name", "spec_model", "location", "purchase_channel", "purchase_amount",
        "purchase_date", "expiry_date", "warranty_end_date", "replacement_cycle_days", "remark"];
      if (keys.some((k) => this.form[k])) return true;
      return this.form.category_id !== null || this.form.is_consumable
        || (this.form.quantity !== 1 && this.form.quantity !== "")
        || (this.form.unit && this.form.unit !== "件");
    },
    // 解析结果归一化：字符串日期→YYYY-MM-DD、金额/数量数值化、空值保持空白，
    // 避免 422/500；图片字段永不由 AI 产出
    normalizeAiFields(f) {
      f = f || {};
      const str = (v) => (v === null || v === undefined ? "" : String(v).trim());
      const date = (v) => (v ? String(v).slice(0, 10) : ""); // ISO→YYYY-MM-DD
      const num = (v, min) => {
        if (v === null || v === undefined || v === "") return "";
        const n = Number(v);
        return !Number.isFinite(n) || n < (min ?? 0) ? "" : String(n);
      };
      const qty = parseInt(f.quantity, 10);
      return {
        name: str(f.name), spec_model: str(f.spec_model), location: str(f.location),
        unit: str(f.unit), purchase_channel: str(f.purchase_channel), remark: str(f.remark),
        purchase_date: date(f.purchase_date), expiry_date: date(f.expiry_date),
        warranty_end_date: date(f.warranty_end_date),
        purchase_amount: num(f.purchase_amount),
        quantity: Number.isNaN(qty) || qty < 0 ? "" : String(qty),
        replacement_cycle_days: num(f.replacement_cycle_days, 1),
        is_consumable: f.is_consumable === true,
        category_name: str(f.category), // 分类为名称，需映射为 category_id
      };
    },
    async applyAiResult(draft, serial = this.lifecycleSerial) {
      if (!this.active(serial) || this.saved || this.saving || !this.validDraft(draft)) return;
      const norm = this.normalizeAiFields(draft.fields);
      const doApply = (overwrite) => {
        const filled = [];
        // [归一化key, 表单key]；值为空表示 AI 未识别，跳过保持空白
        const pairs = [
          ["name", "name"], ["spec_model", "spec_model"], ["location", "location"],
          ["unit", "unit"], ["purchase_channel", "purchase_channel"], ["remark", "remark"],
          ["purchase_date", "purchase_date"], ["expiry_date", "expiry_date"],
          ["warranty_end_date", "warranty_end_date"], ["purchase_amount", "purchase_amount"],
          ["quantity", "quantity"], ["replacement_cycle_days", "replacement_cycle_days"],
        ];
        for (const [src, dst] of pairs) {
          const v = norm[src];
          if (v === "" || v === null || v === undefined) continue;
          if (!overwrite && !this.fieldIsEmpty(dst)) continue; // 不覆盖手动输入
          this.form[dst] = v;
          filled.push(dst);
        }
        if (norm.is_consumable && (overwrite || !this.form.is_consumable)) {
          this.form.is_consumable = true;
          filled.push("is_consumable");
        }
        // category 名称 → category_id；映射失败不阻断，提示手动选择
        if (norm.category_name && (overwrite || this.form.category_id === null)) {
          const c = this.categories.find((x) => x.name === norm.category_name);
          if (c) { this.form.category_id = c.id; filled.push("category_id"); }
          else uni.showToast({ title: `分类「${norm.category_name}」未匹配，请手动选择`, icon: "none" });
        }
        this.aiApplied = filled.length > 0;
        this.aiResult = {
          count: filled.length, confidence: draft.confidence, notes: draft.notes,
          missing_fields: draft.missing_fields || [],
          display: {
            "名称": norm.name, "分类": norm.category_name, "规格型号": norm.spec_model,
            "存放位置": norm.location, "数量": norm.quantity, "单位": norm.unit,
            "购买日期": norm.purchase_date, "购买渠道": norm.purchase_channel,
            "支出金额(元)": norm.purchase_amount, "有效期至": norm.expiry_date,
            "保修到期": norm.warranty_end_date,
            "耗材": norm.is_consumable ? "是" : "未识别",
            "更换周期(天)": norm.replacement_cycle_days, "备注": norm.remark,
          },
        };
        if (filled.length) uni.showToast({ title: `已填入 ${filled.length} 项，请核对后保存`, icon: "none" });
        else uni.showToast({ title: "AI 未识别到可填字段，请手动录入", icon: "none" });
      };
      // 再次解析覆盖策略：表单已有输入时必须明确确认，避免丢失手动输入
      const overwrite = this.formIsDirty() ? await this.confirmAiOverwrite(serial) : true;
      if (overwrite === null || !this.active(serial) || this.saved || this.saving) return;
      doApply(overwrite);
      this.aiText = "";
    },
    // ---------- 保存 ----------
    async onSave() {
      if (this.unloaded || this.saving || this.saved || this.parsing || this.uploading || this.loading || this.loadError || (this.isEdit && (!this.validId(this.id) || !this.detailReady))) return;
      this.actionError = '';
      const quantity = Number(this.form.quantity);
      if (!Number.isInteger(quantity) || quantity < 0 || this.form.quantity === '') return uni.showToast({ title: '数量须为非负整数', icon: 'none' });
      if (this.form.purchase_amount !== '' && (!Number.isFinite(Number(this.form.purchase_amount)) || Number(this.form.purchase_amount) < 0)) return uni.showToast({ title: '金额须为非负数', icon: 'none' });
      if (!this.form.name.trim()) return uni.showToast({ title: "名称必填", icon: "none" });
      const serial = this.lifecycleSerial, id = this.id, isEdit = this.isEdit;
      this.saving = true;
      const payload = {
        ...this.form,
        source: this.aiApplied ? "AI" : "MANUAL",
        quantity,
        purchase_amount: this.form.purchase_amount === "" ? null : Number(this.form.purchase_amount),
        replacement_cycle_days: this.form.replacement_cycle_days === "" ? null : Number(this.form.replacement_cycle_days),
      };
      try {
        const result = isEdit ? await apiUpdateItem(id, payload) : await apiCreateItem(payload);
        if (!this.active(serial)) return;
        if (!result || !this.validId(result.id) || (isEdit && result.id !== id)) throw new Error('保存响应无效');
        const savedId = result.id;
        this.saved = true; this.aiApplied = false;
        uni.showToast({ title: isEdit ? '已保存' : '创建成功', icon: 'success' });
        this.redirectTimer = setTimeout(() => {
          if (!this.active(serial)) return;
          this.redirectTimer = null;
          if (isEdit) uni.navigateBack();
          else uni.redirectTo({ url: `/pages/item-detail/item-detail?id=${savedId}` });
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
.img-area {
  width: 180rpx; height: 180rpx; border: 2rpx dashed $color-primary-light;
  border-radius: $radius; display: flex; align-items: center; justify-content: center;
  background: $color-primary-bg;
}
.img { width: 100%; height: 100%; border-radius: $radius; }
.img-add {
  display: flex; flex-direction: column; align-items: center; gap: 8rpx;
}
.img-add-text { font-size: $fs-caption; color: $color-primary; }
.op-card { }
/* 第二次效果图：分组信息表单、独立上传区域与统一保存动作。 */
.form-page { background:#f7f5ef; padding:24rpx 0 50rpx; color:#343b34; }.form-page .card { margin:0 26rpx 22rpx; background:#fffdfa; border-radius:24rpx; padding:8rpx 22rpx; box-shadow:none; }.form-page .section-title { margin:28rpx 26rpx 14rpx; font-size:25rpx; padding-left:16rpx; line-height:1.3; border-left:6rpx solid #80997d; color:#343b34; }.form-page .ai-card { background:#edf1e8; border-radius:26rpx; padding:22rpx 18rpx; box-shadow:0 8rpx 20rpx rgba(86,105,68,.08); }.ai-card-title { display:flex; gap:18rpx; align-items:center; padding:0 12rpx 20rpx; font-size:26rpx; font-weight:600; }.ai-caption { font-size:19rpx; font-weight:400; color:#888e80; margin-top:6rpx; }.ai-row { gap:0; }.ai-input-wrap { background:#fff; height:78rpx; border-radius:40rpx 0 0 40rpx; padding:0 20rpx; .ai-input { font-size:21rpx; } }.ai-btn { display:flex; align-items:center; justify-content:center; width:138rpx; background:#799376; color:white; border-radius:40rpx; font-size:27rpx; font-weight:600; margin-left:-22rpx; z-index:1; }.form-page .f-row { min-height:68rpx; padding:0; gap:10rpx; border-bottom:1rpx solid #f0efeb; &:last-child { border:0; } }.form-page .f-label { width:184rpx; flex-shrink:0; color:#41473f; font-size:23rpx; }.form-page .f-input { min-width:0; flex:1; height:64rpx; border:1rpx solid #f3f1ed; border-radius:24rpx; padding:0 16rpx; font-size:22rpx; background:#fffdfa; box-sizing:border-box; }.picker-text { height:100%; font-size:22rpx; color:#8b8e86; }.form-page .photo-card { padding:0; background:transparent; }.photo-row { border:0!important; }.img-area { width:100%; height:138rpx; background:transparent; border:1rpx dashed #d0d3c9; border-radius:20rpx; }.img { width:138rpx; height:138rpx; }.img-add-text { font-size:23rpx; }.form-page .op-card { background:transparent; padding:0; margin-top:30rpx; }.op-card .btn-primary { background:#799376; height:90rpx; border-radius:46rpx; font-size:32rpx; display:flex; align-items:center; justify-content:center; box-shadow:none; }
/* 信息录入采用紧凑分组，数量/单位同行，图片区不冒充真实物品。 */
.form-page { min-height:100vh; padding:18rpx 0 36rpx; background:#f8f6f0; }
.form-page .card { margin:0 26rpx 22rpx; border-radius:22rpx; padding:0 22rpx; background:#fffdfb; }
.form-page .section-title { margin:30rpx 26rpx 16rpx; font-size:25rpx; border-left:6rpx solid #799779; padding-left:14rpx; }
.form-page .ai-card { padding:18rpx 16rpx; background:#edf1e8; border-radius:26rpx; }
.ai-card-title { gap:12rpx; padding:0 10rpx 16rpx; font-size:26rpx; font-weight:500; }
.parse-avatar { width:98rpx; height:98rpx; flex-shrink:0; }
.ai-caption { font-size:19rpx; line-height:1.5; margin-top:5rpx; }
.ai-row { gap:0; }
.ai-input-wrap { height:78rpx; border-radius:40rpx; padding:0 20rpx; background:#fff; }
.ai-input-wrap .ai-input { min-width:0; font-size:21rpx; }
.ai-btn { margin:0 0 0 -20rpx; padding:0; width:134rpx; height:78rpx; line-height:78rpx; background:#749177; font-size:27rpx; border-radius:40rpx; flex-shrink:0; }
.ai-btn::after { border:0; }
.ai-btn[disabled] { background:#a3b29d; color:white; }
.form-page .f-row { display:flex; align-items:center; min-height:69rpx; padding:0; gap:12rpx; }
.form-page .f-label { width:186rpx; font-size:23rpx; }
.form-page .f-input { font-size:23rpx; height:65rpx; border:1rpx solid #f1f0ed; border-radius:24rpx; padding:0 16rpx; background:transparent; }
.picker-text { font-size:23rpx; }
.quantity-fields { display:flex; align-items:center; flex:1; min-width:0; }
.quantity-fields .quantity-input { flex:1; width:80rpx; }
.unit-label { margin:0 16rpx; padding-left:18rpx; border-left:1rpx solid #e8e9e3; font-size:23rpx; }
.quantity-fields .unit-input { flex:1; width:80rpx; }
.form-page .remark-row { align-items:flex-start; padding:6rpx 0; }
.remark-row > .f-label { padding-top:18rpx; }
.textarea-wrap { position:relative; flex:1; min-width:0; }
.form-page .remark-input { width:100%; height:110rpx; padding:14rpx 16rpx 35rpx; box-sizing:border-box; }
.word-count { position:absolute; right:16rpx; bottom:10rpx; color:#93988e; font-size:21rpx; }
.form-page .photo-card { background:transparent; padding:0; }
.form-page .photo-row { padding:0; }
.img-area { height:140rpx; border:1rpx dashed #cdd1c5; border-radius:20rpx; background:transparent; }
.img-add { gap:0; }
.img-add-text { font-size:23rpx; }
.form-page .op-card { padding:0; margin-top:30rpx; background:transparent; }
.op-card .btn-primary { height:88rpx; font-size:30rpx; background:#749177; border-radius:44rpx; }
.inline-error,.load-state { margin:14rpx 26rpx; padding:18rpx; border-radius:16rpx; background:#fff1e8; font-size:23rpx; line-height:1.5; color:#936b50; }
.op-card .inline-error { margin:0 0 18rpx; }
.retry-btn { margin:14rpx 0 0; color:#597c60; background:#fff; font-size:24rpx; }
.ai-draft { line-height:1.5; }
.ai-field .f-label { width:180rpx; }
/* 第二次效果图补充：AI 卡右上小叶片 + 字段左侧统一线性图标列。 */
.form-page .ai-card { position: relative; overflow: hidden; }
.ai-sprig { position: absolute; top: 8rpx; right: 22rpx; width: 56rpx; height: 68rpx; opacity: .72; pointer-events: none; }
.form-page .form .f-row { min-height: 76rpx; }
.form-page .form .f-label { width: 224rpx; flex-shrink: 0; display: flex; align-items: center; gap: 8rpx; font-size: 22rpx; line-height: 1.3; }
.form-page .form .f-label :deep(.app-icon) { width: 28rpx !important; height: 28rpx !important; flex: 0 0 28rpx; }
.form-page .form .f-label text { min-width: 0; }
.req { color: $color-danger; font-weight: 600; }
.form-page .form .f-input { height: 68rpx; }
.form-page .form .picker-text { height: 68rpx; align-items: center; }
.form-page .form .picker-text :deep(.app-icon) { width: 26rpx !important; height: 26rpx !important; flex: 0 0 26rpx; }
.quantity-fields .unit-label { margin: 0 8rpx; padding-left: 10rpx; font-size: 21rpx; }
.remark-row { padding-top: 6rpx !important; }
.remark-row > .f-label { padding-top: 14rpx; align-items: flex-start; }
</style>
