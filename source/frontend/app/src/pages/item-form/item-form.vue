<template>
  <view class="page form-page">
    <!-- AI 辅助录入组件（F08 两阶段：解析 → 待确认表单 → 确认入库） -->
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
      <!-- 待确认表单预览 -->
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
        <button class="btn-primary" @click="aiConfirm">确认保存到物品表单</button>
      </view>
    </view>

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
import { apiItem, apiCreateItem, apiUpdateItem, apiCategories, apiAiParse, apiAiConfirm, apiUploadImage } from "../../api";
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
      aiText: "", aiDraft: null,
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
    // ---------- AI 两阶段 ----------
    async aiParse() {
      if (!this.aiText.trim()) return uni.showToast({ title: "请输入一句话描述", icon: "none" });
      uni.showLoading({ title: "AI 解析中" });
      try {
        this.aiDraft = await apiAiParse({ text: this.aiText.trim(), expected_type: "item" });
      } catch (e) {
        // 无 Key/失败已提示
      } finally {
        uni.hideLoading();
      }
    },
    async aiConfirm() {
      try {
        const data = await apiAiConfirm({ draft_id: this.aiDraft.draft_id, payload: this.aiDraft.fields, target: "item" });
        uni.showToast({ title: "已保存入库", icon: "success" });
        this.aiDraft = null;
        this.aiText = "";
        // 将 AI 结果带入表单继续编辑
        setTimeout(() => {
          uni.redirectTo({ url: `/pages/item-detail/item-detail?id=${data.item_id}` });
        }, 800);
      } catch (e) {}
    },
    // ---------- 保存 ----------
    async onSave() {
      if (!this.form.name.trim()) return uni.showToast({ title: "名称必填", icon: "none" });
      this.saving = true;
      const payload = {
        ...this.form,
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
          await apiCreateItem(payload);
          uni.showToast({ title: "创建成功", icon: "success" });
          setTimeout(() => uni.navigateBack(), 600);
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
}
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
