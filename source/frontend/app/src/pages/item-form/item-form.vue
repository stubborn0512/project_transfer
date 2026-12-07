<template>
  <view class="page form-page">
    <!-- AI 辅助录入（F08 两阶段：解析 → 填入表单 → 用户逐项修改 → 统一保存入库。
         AI 解析绝不直接写库，最终入库只走下方统一"保存"按钮） -->
    <template v-if="!isEdit">
      <view class="section-title">AI 一句话录入</view>
      <view class="card ai-card">
        <view class="ai-row">
          <view class="ai-input-wrap">
            <app-icon name="sparkles" :size="32" color="primary" />
            <input class="ai-input" v-model="aiText"
                   placeholder="如：昨天买的牛奶两箱放冰箱保质期7天" />
          </view>
          <view class="ai-btn" @click="aiParse">解析</view>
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

    <!-- 手动表单 -->
    <view class="section-title">{{ isEdit ? "编辑物品" : "新增物品" }}</view>
    <view class="card form">
      <view class="f-row"><text class="f-label">名称 *</text>
        <input class="f-input" v-model="form.name" placeholder="必填" /></view>
      <view class="f-row"><text class="f-label">分类</text>
        <picker class="f-input" :range="categoryNames" @change="onPickCategory">
          <view class="picker-text">{{ categoryName || "请选择" }}
            <app-icon name="chevron-right" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row"><text class="f-label">规格型号</text>
        <input class="f-input" v-model="form.spec_model" /></view>
      <view class="f-row"><text class="f-label">存放位置</text>
        <input class="f-input" v-model="form.location" placeholder="如：冰箱 / 储物柜" /></view>
      <view class="f-row"><text class="f-label">数量</text>
        <input class="f-input" type="number" v-model="form.quantity" /></view>
      <view class="f-row"><text class="f-label">单位</text>
        <input class="f-input" v-model="form.unit" placeholder="件 / 箱 / 包" /></view>
      <view class="f-row"><text class="f-label">购买日期</text>
        <picker class="f-input" mode="date" :value="form.purchase_date" @change="d => form.purchase_date = d.detail.value">
          <view class="picker-text">{{ form.purchase_date || "选择日期" }}
            <app-icon name="calendar" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row"><text class="f-label">购买渠道</text>
        <input class="f-input" v-model="form.purchase_channel" /></view>
      <view class="f-row"><text class="f-label">支出金额(元)</text>
        <input class="f-input" type="digit" v-model="form.purchase_amount" /></view>
      <view class="f-row"><text class="f-label">有效期至</text>
        <picker class="f-input" mode="date" :value="form.expiry_date" @change="d => form.expiry_date = d.detail.value">
          <view class="picker-text">{{ form.expiry_date || "选择日期" }}
            <app-icon name="calendar" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row"><text class="f-label">保修到期</text>
        <picker class="f-input" mode="date" :value="form.warranty_end_date" @change="d => form.warranty_end_date = d.detail.value">
          <view class="picker-text">{{ form.warranty_end_date || "选择日期" }}
            <app-icon name="calendar" :size="26" color="grey" />
          </view>
        </picker></view>
      <view class="f-row"><text class="f-label">耗材属性</text>
        <switch :checked="form.is_consumable" @change="e => form.is_consumable = e.detail.value" color="#5E8068" /></view>
      <view class="f-row" v-if="form.is_consumable"><text class="f-label">更换周期(天)</text>
        <input class="f-input" type="number" v-model="form.replacement_cycle_days" /></view>
      <view class="f-row"><text class="f-label">备注</text>
        <input class="f-input" v-model="form.remark" /></view>

      <!-- 单图上传（Q5） -->
      <view class="f-row"><text class="f-label">物品图片</text>
        <view class="img-area" @click="chooseImage">
          <image v-if="form.image_url" class="img" :src="uploadPrefix + form.image_url" mode="aspectFill" />
          <view v-else class="img-add">
            <app-icon name="upload" :size="40" color="primary" />
            <text class="img-add-text">上传</text>
          </view>
        </view></view>
    </view>

    <view class="card op-card">
      <button class="btn-primary" @click="onSave" :disabled="saving">{{ saving ? "保存中…" : "保 存" }}</button>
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
      id: null, isEdit: false, saving: false,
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
  onLoad(query) {
    if (!ensureUser()) return;
    if (query.id) {
      this.id = Number(query.id);
      this.isEdit = true;
      uni.setNavigationBarTitle({ title: "编辑物品" });
    }
    this.loadCategories();
    if (this.id) this.fetch();
  },
  methods: {
    async loadCategories() {
      const data = await apiCategories();
      this.categories = data.list || [];
    },
    async fetch() {
      const it = await apiItem(this.id);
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
    },
    onPickCategory(e) {
      const c = this.categories[Number(e.detail.value)];
      if (c) this.form.category_id = c.id;
    },
    async chooseImage() {
      const res = await uni.chooseImage({ count: 1, sizeType: ["compressed"] });
      const filePath = res.tempFilePaths[0];
      uni.showLoading({ title: "上传中" });
      try {
        const data = await apiUploadImage(filePath);
        this.form.image_url = data.image_url;
      } finally {
        uni.hideLoading();
      }
    },
    // ---------- AI 两阶段（解析 → 填表 → 用户修改 → 统一保存，解析不写库） ----------
    async aiParse() {
      if (!this.aiText.trim()) return uni.showToast({ title: "请输入一句话描述", icon: "none" });
      uni.showLoading({ title: "AI 解析中" });
      try {
        const draft = await apiAiParse({ text: this.aiText.trim(), expected_type: "item" });
        this.applyAiResult(draft);
      } catch (e) {
        // 解析失败：保留用户已填内容与输入文本，可手动录入
      } finally {
        uni.hideLoading();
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
        return Number.isNaN(n) || n < (min ?? 0) ? "" : String(n);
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
    applyAiResult(draft) {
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
    // ---------- 保存 ----------
    async onSave() {
      if (!this.form.name.trim()) return uni.showToast({ title: "名称必填", icon: "none" });
      this.saving = true;
      const payload = {
        ...this.form,
        source: this.aiApplied ? "AI" : "MANUAL",
        quantity: Number(this.form.quantity) || 1,
        purchase_amount: this.form.purchase_amount === "" ? null : Number(this.form.purchase_amount),
        replacement_cycle_days: this.form.replacement_cycle_days === "" ? null : Number(this.form.replacement_cycle_days),
      };
      try {
        if (this.isEdit) {
          await apiUpdateItem(this.id, payload);
          uni.showToast({ title: "已保存", icon: "success" });
          setTimeout(() => uni.navigateBack(), 600);
        } else {
          // 统一入库路径：AI 解析与手动录入共用普通创建接口
          const created = await apiCreateItem(payload);
          uni.showToast({ title: "创建成功", icon: "success" });
          this.aiApplied = false;
          setTimeout(() => uni.redirectTo({ url: `/pages/item-detail/item-detail?id=${created.id}` }), 600);
        }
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
</style>
