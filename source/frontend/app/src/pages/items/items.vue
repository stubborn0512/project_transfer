<template>
  <view class="page items-page" @keydown="onPageKeydown">
    <image class="items-decor" src="/static/illustrations/items-header-decor.png" mode="aspectFit" aria-hidden="true" />
    <view class="items-header">
      <view class="header-copy">
        <view class="page-title" role="heading" aria-level="1"><app-icon name="home" :size="38" color="primary" />物品管理</view>
        <view class="page-summary">
          <text>共 <text class="summary-number">{{ overview ? overview.item_total : '—' }}</text> 件物品</text>
          <view class="summary-dot" />
          <text class="summary-expiry">临期 <text class="summary-number">{{ overview && overview.expiring_next_7_days !== undefined ? overview.expiring_next_7_days : '—' }}</text> 件 · 过期 <text class="summary-number">{{ overview && overview.expired_total !== undefined ? overview.expired_total : '—' }}</text> 件</text>
        </view>
        <view v-if="overviewError" class="summary-retry" @click="loadOverview">概览加载失败，点击重试</view>
      </view>
      <button role="button" tabindex="0" class="header-trash" :aria-label="showTrash ? '返回正常物品' : '打开回收站'"
        @click="setTrash(!showTrash)">
        <view class="ui-symbol symbol-trash" aria-hidden="true" />
      </button>
    </view>

    <view class="overview-strip">
      <view class="overview-cell"><view class="stat-mark cube-mark"><app-icon name="box" :size="50" color="primary" /></view><view><text class="stat-value">{{ overview ? overview.item_total : '—' }}</text><view>物品总数</view></view></view>
      <view class="overview-cell"><view class="stat-mark clock-mark"><app-icon name="clock" :size="50" color="warn" /></view><view><text class="stat-value">{{ overview && overview.expiring_next_7_days !== undefined ? overview.expiring_next_7_days : '—' }}</text><view>临期提醒</view></view></view>
      <view class="overview-cell"><view class="stat-mark alert-mark"><app-icon name="alert" :size="50" color="danger" /></view><view><text class="stat-value">{{ overview && overview.expired_total !== undefined ? overview.expired_total : '—' }}</text><view>已过期</view></view></view>
    </view>
    <view class="search-bar">
      <view class="search-box">
        <button class="search-submit" aria-label="执行搜索" @click="reload"><view class="ui-symbol symbol-search" aria-hidden="true" /></button>
        <input class="search-input" v-model="keyword" placeholder="搜索名称、型号、备注或位置"
          aria-label="搜索物品" confirm-type="search" @confirm="reload" />
        <button role="button" tabindex="0" v-if="keyword" class="clear-search" aria-label="清空搜索" @click="clearSearch">
          <view class="ui-symbol symbol-close" aria-hidden="true" />
        </button>
      </view>
      <button role="button" tabindex="0" class="search-btn" :aria-label="showTrash ? '返回正常物品' : '打开回收站'" @click="setTrash(!showTrash)"><view class="ui-symbol symbol-trash" aria-hidden="true" />{{ showTrash ? '返回列表' : '回收站' }}</button>
    </view>

    <view class="category-wrap">
      <scroll-view scroll-x class="cat-bar" :show-scrollbar="false">
        <view class="cat-track">
          <button role="button" tabindex="0" class="chip" :class="{ active: categoryId === null }" @click="filterCat(null)"><app-icon name="dashboard" :size="24" :color="categoryId === null ? 'white' : 'grey'" />全部</button>
          <button role="button" tabindex="0" class="chip" :class="{ active: categoryId === c.id }"
            v-for="c in categories" :key="c.id" @click="filterCat(c.id)"><app-icon :name="categoryIcon(c)" :size="24" :color="categoryId === c.id ? 'white' : 'grey'" />{{ c.name }}</button>
        </view>
      </scroll-view>
      <view v-if="categoriesError" class="category-retry" @click="loadCategories">分类加载失败 · 点击重试</view>
    </view>

    <view class="list-toolbar">
      <view class="trash-toggle">
        <button role="button" tabindex="0" :class="{ active: !showTrash }" @click="setTrash(false)">正常物品</button>
        <button role="button" tabindex="0" :class="{ active: showTrash }" @click="setTrash(true)">
          <view class="ui-symbol symbol-trash" aria-hidden="true" />回收站
        </button>
      </view>
      <view class="toolbar-right">
        <text class="result-count">{{ loading && !list.length ? '加载中…' : listError && !list.length ? '加载失败' : `共 ${total} 件` }}</text>
        <button role="button" tabindex="0" class="sort-btn" :class="{ active: sortKey !== 'updated_at:desc' }" :aria-label="`切换排序，当前：${sortLabel}`" @click="toggleSort">
          <app-icon name="list-check" :size="26" :color="sortKey !== 'updated_at:desc' ? 'white' : 'grey'" /><text>{{ sortLabel }}</text>
        </button>
      </view>
    </view>
    <view v-if="showTrash" class="trash-tip">删除的物品保留在这里，恢复后可继续查看和管理。</view>

    <view v-if="listError" class="list-error">
      <text>{{ listError }}</text>
      <button role="button" tabindex="0" @click="retryList">重新加载</button>
    </view>
    <view v-if="loading && !list.length" class="skeleton-list" aria-label="正在加载物品">
      <view class="skeleton-card" v-for="n in 3" :key="n">
        <view class="skeleton-cover" />
        <view class="skeleton-copy"><view /><view /><view /></view>
      </view>
    </view>

    <view v-else class="items-list">
      <view class="item-card" v-for="it in list" :key="it.id" role="button" tabindex="0"
        :aria-label="`${it.name}，${showTrash ? '恢复后可查看详情' : '查看物品详情'}`"
        @click="goDetail(it)" @keydown.enter.self.prevent.stop="goDetail(it)">
        <view class="item-body">
          <view class="item-cover" :class="{ 'is-fallback': !it.image_url || failedImages[it.id] }">
            <image class="item-img" :src="itemImage(it)" :mode="!it.image_url || failedImages[it.id] ? 'aspectFit' : 'aspectFill'"
              @error="onImageError(it.id)" />
          </view>
          <view class="item-main">
            <view class="item-heading">
              <view class="item-name">{{ it.name }}</view>
              <text class="card-status" :class="expiryTone(it.expiry_date)">{{ it.expiry_date ? expiryLabel(it.expiry_date) : '未设期限' }}</text>
            </view>
            <view class="item-tags">
              <view class="item-category"><app-icon name="box" :size="18" color="grey" />{{ it.category_name || '未分类' }}</view>
              <view class="item-location">
                <view class="ui-symbol symbol-pin" aria-hidden="true" />
                <text>{{ it.location || '未设位置' }}</text>
              </view>
            </view>
            <view class="item-values">
              <view class="item-quantity">数量 <text>{{ it.quantity }}{{ it.unit || '' }}</text></view>
              <text class="item-price" :class="{ 'price-empty': it.purchase_amount === null || it.purchase_amount === undefined }">
                {{ it.purchase_amount !== null && it.purchase_amount !== undefined ? formatMoney(it.purchase_amount) : '未记录价格' }}
              </text>
            </view>
            <view class="item-footer" :class="expiryTone(it.expiry_date)">
              <view class="expiry-date"><view class="ui-symbol symbol-clock" aria-hidden="true" /><text>{{ it.expiry_date ? `有效期至 ${it.expiry_date}` : '未设置有效期' }}</text></view>
            </view>
          </view>
          <view class="item-actions">
            <button role="button" tabindex="0" class="item-action" :class="{ restore: showTrash }" :disabled="busyActionId !== null" :aria-label="`${showTrash ? '恢复' : '删除'}${it.name}`" @click.stop="showTrash ? onRestore(it) : onDelete(it)">
              <view class="ui-symbol" :class="showTrash ? 'symbol-restore' : 'symbol-trash'" aria-hidden="true" /><text>{{ busyActionId === it.id ? '处理中' : (showTrash ? '恢复' : '删除') }}</text>
            </button>
            <button v-if="!showTrash" class="manage-action" @click.stop="goDetail(it)"><app-icon name="settings" :size="20" color="primary" />管理</button>
          </view>
        </view>
      </view>

      <view v-if="!list.length && !listError" class="empty-panel">
        <empty-state :image="showTrash ? '/static/illustrations/items-trash-empty.png' : '/static/illustrations/items-empty.png'"
          icon="inbox" :title="emptyTitle" :desc="emptyDescription" />
        <button role="button" tabindex="0" v-if="hasFilters" class="empty-action" @click="clearFilters">清除筛选</button>
        <button role="button" tabindex="0" v-else-if="!showTrash" class="empty-action" @click="goForm()">添加第一件物品</button>
      </view>
    </view>

    <button role="button" tabindex="0" v-if="hasMore && !listError" class="load-more" :disabled="loading" @click="loadMore">
      {{ loading ? '正在加载…' : '加载更多物品' }}
    </button>
    <view v-else-if="list.length && !loading && !listError" class="list-end">已展示全部 {{ total }} 件{{ showTrash ? '回收站物品' : '物品' }}</view>
    <view class="expiry-explanation" v-if="list.length">临期：7 天内到期 · 过期：有效期早于今天</view>

    <button role="button" tabindex="0" v-if="!showTrash" class="fab items-fab" aria-label="新增物品" @click="goForm()">
      <view class="ui-symbol symbol-plus" aria-hidden="true" />
    </button>
    <custom-tabbar :tab-index="1" />
  </view>
</template>

<script>
import { apiItems, apiCategories, apiDeleteItem, apiRestoreItem, apiStatsOverview } from "../../api";
import { formatMoney } from "../../utils/format";
import config from "../../config";
import EmptyState from "../../components/empty-state/empty-state.vue";
import AppIcon from "../../components/app-icon/app-icon.vue";
import CustomTabbar from "../../components/custom-tabbar/custom-tabbar.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { EmptyState, AppIcon, CustomTabbar },
  data() {
    return {
      keyword: "", appliedKeyword: "", categoryId: null, showTrash: false,
      sortKey: "updated_at:desc",
      sortOptions: [
        { value: "updated_at:desc", label: "默认" },
        { value: "name:asc", label: "名称" },
        { value: "purchase_amount:desc", label: "金额" },
        { value: "expiry_date:asc", label: "有效期" },
      ],
      list: [], categories: [], overview: null,
      page: 1, pageSize: 20, total: 0,
      loading: false, listError: "", categoriesError: false, overviewError: false,
      requestSerial: 0, overviewSerial: 0, categoriesSerial: 0,
      loadedQuery: null, failedRequest: null, busyActionId: null, failedImages: {},
      uploadPrefix: config.UPLOAD_PREFIX, actionSerial: 0, unloaded: false,
    };
  },
  computed: {
    hasMore() { return this.list.length < this.total; },
    hasFilters() { return !!this.appliedKeyword || this.categoryId !== null; },
    sortLabel() { return (this.sortOptions.find(s => s.value === this.sortKey) || this.sortOptions[0]).label; },
    emptyTitle() {
      if (this.hasFilters) return "没有找到匹配的物品";
      return this.showTrash ? "回收站是空的" : "还没有登记物品";
    },
    emptyDescription() {
      if (this.hasFilters) return "试试其他关键词或分类，也可以清除筛选重新查看。";
      return this.showTrash ? "暂时没有删除的物品，家里的物品都在正常管理中。" : "记录物品与收纳位置，让每一件东西都有归处。";
    },
  },
  onShow() {
    if (!ensureUser()) return;
    uni.$emit("tabbar-show", 1);
    this.failedImages = {};
    this.loadCategories();
    const pre = uni.getStorageSync("homePreFillKeyword");
    if (pre) {
      this.keyword = pre;
      uni.removeStorageSync("homePreFillKeyword");
    }
    this.reload();
  },
  onPullDownRefresh() {
    Promise.all([this.reload(), this.loadCategories()]).finally(() => uni.stopPullDownRefresh());
  },
  onUnload() {
    this.unloaded = true;
    this.actionSerial += 1;
    this.busyActionId = null;
    this.requestSerial += 1;
    this.overviewSerial += 1;
    this.categoriesSerial += 1;
  },
  methods: {
    validCount(value) { return Number.isSafeInteger(value) && value >= 0; },
    validId(value) { return Number.isSafeInteger(value) && value > 0; },
    validPage(data) { return !!(data && Array.isArray(data.list) && this.validCount(data.total) && data.list.every(it => it && this.validId(it.id) && typeof it.name === "string")); },
    formatMoney,
    onPageKeydown(event) {
      // #ifdef H5
      // uni-button 在 H5 是自定义元素，补齐 Enter / Space 键激活，输入框回车仍走搜索。
      if (event.key !== "Enter" && event.key !== " ") return;
      const button = event.target && event.target.closest && event.target.closest("uni-button");
      if (!button || button.hasAttribute("disabled")) return;
      event.preventDefault();
      event.stopPropagation();
      button.click();
      // #endif
    },
    // 按本地日历日期比较，避免 YYYY-MM-DD 被解释为 UTC 后当天提前显示过期。
    expiryDays(dateStr) {
      if (!dateStr) return null;
      const parts = String(dateStr).slice(0, 10).split("-").map(Number);
      if (parts.length !== 3 || parts.some((n) => !Number.isFinite(n))) return null;
      const date = new Date(parts[0], parts[1] - 1, parts[2]);
      if (date.getFullYear() !== parts[0] || date.getMonth() !== parts[1] - 1 || date.getDate() !== parts[2]) return null;
      const now = new Date();
      return Math.round((Date.UTC(parts[0], parts[1] - 1, parts[2]) - Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())) / 86400000);
    },
    expiryTone(dateStr) {
      const days = this.expiryDays(dateStr);
      return days === null ? "" : days < 0 ? "is-expired" : days <= 7 ? "is-soon" : "is-normal";
    },
    expiryLabel(dateStr) {
      const days = this.expiryDays(dateStr);
      if (days === null) return "日期待确认";
      if (days < 0) return "已过期";
      if (days === 0) return "今天到期";
      if (days <= 7) return `${days} 天后到期`;
      return "有效期内";
    },
    categoryIcon(c) {
      const n = String((c && c.name) || "");
      if (/(食品|饮品|零食|茶|酒|粮|米|油|乳|果)/.test(n)) return "apple";
      if (/(家用|电器|电子|数码|设备)/.test(n)) return "settings";
      if (/(厨房|厨具|餐|锅|厨房用具)/.test(n)) return "home";
      if (/(服饰|衣|鞋|帽)/.test(n)) return "tag";
      if (/(文具|书籍|书|学习|办公)/.test(n)) return "edit";
      if (/(工具|耗材|维修|五金)/.test(n)) return "wrench";
      if (/(药|医|保健)/.test(n)) return "shield";
      if (/(清洁|日用|百货|生活)/.test(n)) return "box";
      return "tag";
    },
    placeholderCover(categoryName) {
      const n = String(categoryName || "");
      if (/(食品|饮品|零食|茶|酒|粮|米|油|乳|果)/.test(n)) return "/static/illustrations/cat-food.png";
      if (/(厨房|厨具|餐|锅|厨房用具)/.test(n)) return "/static/illustrations/cat-kitchen.png";
      if (/(服饰|衣|鞋|帽)/.test(n)) return "/static/illustrations/cat-clothing.png";
      if (/(文具|书籍|书|学习|办公|电子|数码)/.test(n)) return "/static/illustrations/cat-documents.png";
      if (/(药|医|保健)/.test(n)) return "/static/illustrations/cat-medicine.png";
      if (/(工具|耗材|维修|五金)/.test(n)) return "/static/illustrations/cat-tools.png";
      return "/static/illustrations/default-item-cover.png";
    },
    itemImage(it) {
      const fallback = this.placeholderCover(it && it.category_name);
      if (!it || this.failedImages[it.id] || typeof it.image_url !== "string") return fallback;
      const url = it.image_url;
      if (/[\s\\\u0000-\u001f\u007f]/.test(url)) return fallback;
      if (/^https?:\/\/[^/?#]+(?:[/?#]|$)/i.test(url)) return url;
      if (!/^\/uploads\/[A-Za-z0-9_./-]+$/.test(url) || url.split("/").some(part => part === "." || part === "..")) return fallback;
      return String(this.uploadPrefix || "").replace(/\/$/, "") + url;
    },
    onImageError(id) { this.failedImages = { ...this.failedImages, [id]: true }; },
    async loadOverview() {
      const serial = ++this.overviewSerial;
      try {
        const data = await apiStatsOverview();
        if (serial !== this.overviewSerial) return;
        if (!data || ![data.item_total, data.expiring_next_7_days, data.expired_total].every(this.validCount)) throw new Error("物品概览响应无效");
        this.overview = data;
        this.overviewError = false;
      } catch (e) {
        if (serial === this.overviewSerial) this.overviewError = true;
      }
    },
    async loadCategories() {
      const serial = ++this.categoriesSerial;
      try {
        const data = await apiCategories();
        if (serial !== this.categoriesSerial) return;
        if (!data || !Array.isArray(data.list) || !data.list.every(c => c && this.validId(c.id) && typeof c.name === "string")) throw new Error("分类响应无效");
        this.categories = data.list;
        this.categoriesError = false;
      } catch (e) {
        if (serial === this.categoriesSerial) this.categoriesError = true;
      }
    },
    queryKey() {
      return JSON.stringify([this.appliedKeyword, this.categoryId, this.showTrash, this.sortKey]);
    },
    toggleSort() {
      const idx = this.sortOptions.findIndex(s => s.value === this.sortKey);
      this.sortKey = this.sortOptions[(idx + 1) % this.sortOptions.length].value;
      this.reload();
    },
    filterCat(id) {
      if (this.categoryId === id) return;
      this.categoryId = id;
      this.reload();
    },
    setTrash(value) {
      if (this.showTrash === value) return;
      this.showTrash = value;
      this.reload();
    },
    clearSearch() { this.keyword = ""; this.reload(); },
    clearFilters() { this.keyword = ""; this.categoryId = null; this.reload(); },
    async reload() {
      this.appliedKeyword = this.keyword.trim();
      // 同一筛选刷新时保留已有结果，成功后再替换；不同筛选不能显示旧结果。
      if (this.loadedQuery !== this.queryKey()) {
        this.page = 1;
        this.list = [];
        this.total = 0;
      }
      await Promise.all([this.fetchPage(true, 1), this.loadOverview()]);
    },
    retryList() {
      if (this.loading || !this.failedRequest) return;
      // 重试失败的那一页，不根据当前列表推断页码，也不提交尚未搜索的输入。
      return this.fetchPage(this.failedRequest.reset, this.failedRequest.page);
    },
    async loadMore() {
      if (this.loading || this.listError || !this.hasMore) return;
      await this.fetchPage(false, this.page + 1);
    },
    async fetchPage(reset, nextPage) {
      const serial = ++this.requestSerial;
      const query = this.queryKey();
      this.loading = true;
      this.listError = "";
      this.failedRequest = null;
      try {
        const data = await apiItems({
          page: nextPage, page_size: this.pageSize,
          keyword: this.appliedKeyword, category_id: this.categoryId,
          include_deleted: this.showTrash ? "1" : undefined,
          sort: this.sortKey,
        });
        if (serial !== this.requestSerial) return;
        if (!this.validPage(data)) throw new Error("物品列表响应无效");
        this.total = data.total;
        this.list = reset ? data.list : this.list.concat(data.list);
        this.page = nextPage;
        this.loadedQuery = query;
      } catch (e) {
        if (serial === this.requestSerial) {
          this.failedRequest = { reset, page: nextPage };
          this.listError = reset
            ? (this.list.length ? "刷新失败，仍展示上次结果，请重试。" : "物品加载失败，请检查网络后重试。")
            : "更多物品加载失败，已有内容仍保留。";
        }
      } finally {
        if (serial === this.requestSerial) this.loading = false;
      }
    },
    goDetail(it) {
      if (this.showTrash) {
        uni.showToast({ title: "恢复物品后可查看详情", icon: "none" });
        return;
      }
      uni.navigateTo({ url: `/pages/item-detail/item-detail?id=${it.id}` });
    },
    goForm(id) {
      uni.navigateTo({ url: id ? `/pages/item-form/item-form?id=${id}` : "/pages/item-form/item-form" });
    },
    onDelete(it) {
      if (this.unloaded || this.busyActionId !== null || !it || !this.validId(it.id)) return;
      const id = it.id, name = it.name, serial = ++this.actionSerial;
      this.busyActionId = id;
      let handled = false;
      const release = () => { if (serial === this.actionSerial) this.busyActionId = null; };
      const fail = () => { if (!handled) { handled = true; release(); } };
      try {
        uni.showModal({
          title: "移入回收站", content: `确定删除「${name}」吗？历史记录保留，可在回收站恢复。`,
          confirmText: "删除", confirmColor: "#C5655A", fail,
          success: async (res) => {
            if (handled) return;
            handled = true;
            if (!res || !res.confirm || this.unloaded || serial !== this.actionSerial) { release(); return; }
            try {
              await apiDeleteItem(id);
              if (this.unloaded || serial !== this.actionSerial) return;
              uni.showToast({ title: "已移入回收站", icon: "success" });
              await this.reload();
            } catch (e) { /* 删除失败保留物品；请求层展示错误。 */ }
            finally { release(); }
          },
        });
      } catch (e) { fail(); }
    },
    async onRestore(it) {
      if (this.unloaded || this.busyActionId !== null || !it || !this.validId(it.id)) return;
      const id = it.id, serial = ++this.actionSerial;
      this.busyActionId = id;
      try {
        await apiRestoreItem(id);
        if (this.unloaded || serial !== this.actionSerial) return;
        uni.showToast({ title: "已恢复", icon: "success" });
        await this.reload();
      } catch (e) {
        // 请求封装已提示错误，保留当前回收站内容。
      } finally { if (serial === this.actionSerial) this.busyActionId = null; }
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

/* 只覆盖物品页；首页、全局令牌、原玻璃 TabBar 均保持不变。 */
.items-page {
  padding: calc(var(--status-bar-height, 0px) + 28rpx) 0 calc(330rpx + env(safe-area-inset-bottom, 0px));
  overflow-x: hidden;
  button { margin: 0; border: 0; line-height: normal; font-family: inherit; &::after { border: 0; } }
}
.items-header { display: flex; align-items: center; justify-content: space-between; gap: 20rpx; margin: 0 $pad 34rpx; }
.header-copy { flex: 1; min-width: 0; }
.page-title { font-size: 46rpx; line-height: 1.35; font-weight: 700; letter-spacing: 1rpx; }
.page-summary { display: flex; align-items: center; flex-wrap: wrap; gap: 12rpx; margin-top: 14rpx; color: $color-text-sub; font-size: 24rpx; line-height: 1.5; }
.summary-number { font-weight: 700; color: $color-primary-dark; }
.summary-dot { width: 5rpx; height: 5rpx; border-radius: 50%; background: $color-text-hint; }
.summary-expiry { color: $color-warn; .summary-number { color: $color-warn; } }
.summary-retry, .category-retry { color: $color-danger; font-size: 22rpx; padding: 12rpx 0; }
.header-trash { width: 86rpx; height: 86rpx; padding: 0; display: flex; align-items: center; justify-content: center; flex-shrink: 0; color: $color-text-sub; background: $color-card; border-radius: 50%; box-shadow: $shadow-card-pale; .ui-symbol { width: 34rpx; height: 34rpx; } }

.search-bar { padding: 0 $pad; margin-bottom: 26rpx; gap: 16rpx; }
.search-box { flex: 1; min-width: 0; height: 88rpx; padding: 0 24rpx; display: flex; align-items: center; gap: 18rpx; background: $color-card; border-radius: 44rpx; box-shadow: $shadow-card-pale; }
.search-input { flex: 1; min-width: 0; font-size: 24rpx; color: $color-text; height: 56rpx; }
.clear-search { background: transparent; padding: 0; width: 52rpx; height: 64rpx; flex-shrink: 0; display: flex; align-items: center; justify-content: center; }
.search-btn { height: 88rpx; min-width: 112rpx; padding: 0 28rpx; flex-shrink: 0; display: flex; align-items: center; justify-content: center; color: $color-card; background: $color-primary; font-size: 26rpx; font-weight: 600; border-radius: 44rpx; box-shadow: $shadow-primary; }
.category-wrap { margin-bottom: 26rpx; }
.cat-bar { width: 100%; white-space: nowrap; }
.cat-track { display: inline-flex; align-items: center; gap: 14rpx; padding: 4rpx $pad 10rpx; }
.items-page .chip { display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; min-height: 80rpx; padding: 0 30rpx; border-radius: $radius-full; background: $color-card; color: $color-text-sub; font-size: 25rpx; box-shadow: $shadow-card-pale; &.active { color: $color-card; background: $color-primary; font-weight: 600; box-shadow: $shadow-primary; } }
.category-retry { margin: 0 $pad; }
.list-toolbar { margin: 0 $pad 24rpx; display: flex; align-items: center; justify-content: space-between; gap: 18rpx; }
.trash-toggle { display: inline-flex; align-items: center; padding: 6rpx; background: $color-primary-bg; border-radius: $radius-full; gap: 6rpx; button { height: 78rpx; padding: 0 26rpx; display: inline-flex; align-items: center; justify-content: center; gap: 10rpx; color: $color-text-sub; background: transparent; border-radius: $radius-full; font-size: 25rpx; &.active { background: $color-card; color: $color-primary-dark; font-weight: 600; box-shadow: 0 4rpx 12rpx rgba($color-primary-dark, 0.08); } } .ui-symbol { width: 24rpx; height: 24rpx; } }
.result-count { color: $color-text-sub; font-size: 23rpx; flex-shrink: 0; }
.trash-tip { margin: -4rpx $pad 24rpx; color: $color-text-sub; font-size: 23rpx; line-height: 1.65; }

.item-card:focus-visible { outline: 4rpx solid $color-primary-light; outline-offset: 4rpx; }
.item-card { margin: 0 $pad 24rpx; padding: 26rpx 26rpx 0; border-radius: 44rpx; background: $color-card; box-shadow: $shadow-card; overflow: hidden; }
.item-body { display: flex; align-items: center; gap: 24rpx; padding-bottom: 24rpx; }
.item-cover { width: 148rpx; height: 160rpx; flex-shrink: 0; border-radius: 28rpx; background: $color-primary-bg; overflow: hidden; &.is-fallback { background: $color-bg; .item-img { width: 100%; height: 100%; } } }
.item-img { width: 100%; height: 100%; }
.item-main { flex: 1; min-width: 0; }
.item-heading { display: flex; align-items: flex-start; gap: 12rpx; }
.item-name { flex: 1; min-width: 0; color: $color-text; font-size: 32rpx; line-height: 1.4; font-weight: 650; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; overflow-wrap: anywhere; }
.item-action { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 5rpx; flex-shrink: 0; width: 76rpx; min-height: 80rpx; padding: 8rpx 0; border-radius: 22rpx; background: $color-danger-bg; color: $color-danger; font-size: 20rpx; .ui-symbol { width: 26rpx; height: 26rpx; } &.restore { color: $color-primary; background: $color-primary-bg; } &[disabled] { opacity: 0.55; } }
.item-category { display: table; max-width: 100%; margin-top: 8rpx; padding: 6rpx 14rpx; border-radius: $radius-full; color: $color-primary-dark; background: $color-primary-bg; font-size: 22rpx; line-height: 1.4; overflow-wrap: anywhere; }
.item-location { display: flex; align-items: center; gap: 9rpx; color: $color-text-sub; font-size: 23rpx; line-height: 1.5; margin-top: 12rpx; .ui-symbol { width: 24rpx; height: 24rpx; } text { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } }
.item-values { display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; column-gap: 14rpx; row-gap: 8rpx; margin-top: 12rpx; line-height: 1.5; }
.item-quantity { color: $color-text-sub; font-size: 23rpx; text { color: $color-text; font-weight: 600; margin-left: 6rpx; overflow-wrap: anywhere; } }
.item-price { font-size: 27rpx; color: $color-primary-dark; font-weight: 650; overflow-wrap: anywhere; &.price-empty { font-size: 22rpx; color: $color-text-hint; font-weight: 400; } }
.item-footer { display: flex; align-items: center; justify-content: space-between; gap: 12rpx; min-height: 74rpx; padding: 14rpx 0; border-top: 1rpx solid $color-line; color: $color-text-sub; box-sizing: border-box; font-size: 22rpx; &.is-soon { color: $color-warn; .expiry-badge { background: $color-warn-bg; } } &.is-expired { color: $color-danger; .expiry-badge { background: $color-danger-bg; } } &.is-normal { .expiry-badge { color: $color-primary; background: $color-primary-bg; } } }
.expiry-date { display: flex; align-items: center; gap: 10rpx; min-width: 0; .ui-symbol { width: 24rpx; height: 24rpx; } text { overflow-wrap: anywhere; } }
.expiry-badge { padding: 6rpx 14rpx; border-radius: $radius-full; flex-shrink: 0; font-weight: 500; }
.expiry-hint { color: $color-text-hint; flex-shrink: 0; }
.empty-panel { margin: 0 $pad; padding: 26rpx 12rpx 34rpx; background: $color-card; border-radius: 44rpx; box-shadow: $shadow-card-pale; }
.items-page .empty-action { margin: 0 auto; padding: 20rpx 36rpx; color: $color-primary-dark; background: $color-primary-bg; border-radius: $radius-full; font-size: 25rpx; width: fit-content; }
.list-error { margin: 0 $pad 24rpx; padding: 24rpx; display: flex; align-items: center; gap: 16rpx; border-radius: 28rpx; background: $color-danger-bg; color: $color-danger; font-size: 24rpx; text { flex: 1; line-height: 1.5; } button { flex-shrink: 0; padding: 18rpx; font-size: 23rpx; color: $color-danger; background: $color-card; border-radius: 20rpx; } }
.items-page .load-more { width: calc(100% - 64rpx); margin: 8rpx $pad 0; background: $color-primary-bg; padding: 24rpx; border-radius: $radius-full; color: $color-primary-dark; font-size: 25rpx; &[disabled] { opacity: 0.65; } }
.list-end { padding-top: 16rpx; text-align: center; color: $color-text-hint; font-size: 23rpx; }
.expiry-explanation { text-align: center; color: $color-text-hint; font-size: 21rpx; margin: 16rpx $pad 0; }
.items-page .items-fab { width: 108rpx; height: 108rpx; padding: 0; right: 36rpx; bottom: calc(166rpx + env(safe-area-inset-bottom, 0px)); background: $color-primary; color: $color-card; box-shadow: $shadow-float; .ui-symbol { width: 46rpx; height: 46rpx; } }
.header-trash, .clear-search, .trash-toggle button, .search-btn, .chip, .item-action, .empty-action, .load-more { transition: transform 0.15s ease, opacity 0.15s ease; &:active { transform: scale(0.97); } &:focus-visible { outline: 4rpx solid $color-primary-light; outline-offset: 4rpx; } }

/* 页面局部实心圆润符号，继承语义色；不替换或改动公共图标 / TabBar。 */
.ui-symbol { position: relative; display: inline-block; width: 28rpx; height: 28rpx; flex-shrink: 0; color: inherit; box-sizing: border-box; }
.symbol-search { color: $color-text-sub; &::before { content: ""; position: absolute; width: 20rpx; height: 20rpx; border: 5rpx solid currentColor; border-radius: 50%; top: 0; left: 0; box-sizing: border-box; } &::after { content: ""; position: absolute; width: 14rpx; height: 6rpx; border-radius: 4rpx; background: currentColor; right: -1rpx; bottom: 3rpx; transform: rotate(45deg); } }
.symbol-trash { &::before { content: ""; position: absolute; left: 18%; right: 18%; top: 30%; bottom: 0; background: currentColor; border-radius: 0 0 5rpx 5rpx; } &::after { content: ""; position: absolute; left: 8%; right: 8%; top: 13%; height: 15%; border-radius: 4rpx; background: currentColor; box-shadow: 0 -4rpx 0 -1rpx currentColor; } }
.symbol-pin { &::before { content: ""; position: absolute; width: 74%; height: 74%; background: currentColor; left: 13%; top: 0; border-radius: 50% 50% 50% 3rpx; transform: rotate(-45deg); } &::after { content: ""; position: absolute; width: 23%; height: 23%; background: $color-card; border-radius: 50%; top: 24%; left: 39%; } }
.symbol-clock { background: currentColor; border-radius: 50%; &::before { content: ""; position: absolute; left: 46%; top: 21%; width: 9%; height: 36%; background: $color-card; border-radius: 3rpx; } &::after { content: ""; position: absolute; left: 46%; top: 48%; width: 27%; height: 9%; background: $color-card; border-radius: 3rpx; transform: rotate(28deg); transform-origin: left center; } }
.symbol-plus, .symbol-close { &::before, &::after { content: ""; position: absolute; top: 44%; left: 8%; right: 8%; height: 12%; border-radius: 5rpx; background: currentColor; } &::after { transform: rotate(90deg); } }
.symbol-close { color: $color-text-sub; transform: rotate(45deg); width: 22rpx; height: 22rpx; }
.symbol-restore { border: 5rpx solid currentColor; border-left-color: transparent; border-radius: 50%; &::after { content: ""; position: absolute; left: -7rpx; top: -4rpx; width: 12rpx; height: 12rpx; background: currentColor; border-radius: 3rpx; clip-path: polygon(0 0, 100% 100%, 0 100%); } }
.skeleton-card { display: flex; align-items: center; gap: 24rpx; margin: 0 $pad 24rpx; padding: 28rpx; border-radius: 44rpx; background: $color-card; }
.skeleton-cover { width: 148rpx; height: 160rpx; border-radius: 28rpx; background: $color-primary-bg; }
.skeleton-copy { flex: 1; view { height: 24rpx; margin-bottom: 20rpx; border-radius: 12rpx; background: $color-primary-bg; &:first-child { width: 75%; height: 32rpx; } &:last-child { width: 60%; margin-bottom: 0; } } }
@media (prefers-reduced-motion: reduce) { .search-btn, .chip, .item-action, .empty-action, .load-more { transition: none; } }
/* 第二次效果图：暖白背景、紧凑三列概览、照片左置的管理卡片。 */
.items-page { background:#f7f5ef; color:#27312b; padding-top:30rpx; }
.items-header { margin:0 28rpx 28rpx; }.page-title { font-size:36rpx; }.page-summary { font-size:23rpx; margin-top:16rpx; }.header-trash { display:none; }
.overview-strip { display:flex; margin:0 28rpx 30rpx; background:#fffefa; border-radius:30rpx; padding:26rpx 18rpx; box-shadow:0 8rpx 20rpx rgba(60,76,48,.07); }
.overview-cell { flex:1; display:flex; align-items:center; gap:10rpx; font-size:18rpx; color:#454b45; border-right:1rpx solid #efefe8; &:last-child { border:0; } }.stat-value { font-size:43rpx; font-weight:700; line-height:1.1; }.stat-mark { width:58rpx; height:66rpx; border-radius:22rpx; flex-shrink:0; background:#edf3e8; position:relative; }.cube-mark:before { content:''; position:absolute; inset:15rpx; background:#6c8d6d; border-radius:4rpx; transform:rotate(-15deg); }.clock-mark { background:#fff0db; &:before { content:''; position:absolute; inset:12rpx; border-radius:50%; background:#ffb54e; } &:after { content:''; position:absolute; width:5rpx; height:17rpx; background:white; left:28rpx; top:22rpx; border-radius:3rpx; } }.alert-mark { background:#ffedef; color:#ff616a; font-size:48rpx; font-weight:bold; text-align:center; }
.search-bar { padding:0 28rpx; display:flex; gap:14rpx; margin-bottom:22rpx; }.search-box { height:78rpx; box-shadow:none; }.search-input { font-size:22rpx; }.search-btn { height:78rpx; min-width:120rpx; background:#879a80; font-size:23rpx; box-shadow:none; }.cat-track { gap:10rpx; padding:4rpx 28rpx; }.items-page .chip { min-height:68rpx; padding:0 22rpx; font-size:22rpx; box-shadow:none; &.active { background:#879a80; box-shadow:none; } }.category-wrap { margin-bottom:24rpx; }.list-toolbar { margin:0 28rpx 24rpx; }.trash-toggle { background:transparent; padding:0; gap:8rpx; button { height:66rpx; padding:0 24rpx; font-size:22rpx; &.active { background:#879a80; color:white; box-shadow:none; } } }.result-count { color:#333; font-size:23rpx; }
.item-card { position:relative; margin:0 28rpx 16rpx; border-radius:32rpx; padding:26rpx 24rpx 0; box-shadow:none; }.item-body { align-items:flex-start; gap:24rpx; padding-bottom:14rpx; }.item-cover { width:150rpx; height:150rpx; border-radius:24rpx; }.item-main { position:relative; padding-right:104rpx; }.item-heading { min-height:40rpx; }.item-name { font-size:29rpx; font-weight:650; padding-right:4rpx; }.item-action { position:absolute; top:0; right:0; width:74rpx; min-height:80rpx; background:#fff2f2; font-size:19rpx; border-radius:22rpx; }.item-category { display:inline-block; padding:3rpx 9rpx; font-size:18rpx; background:#f0f2ed; color:#58605a; }.item-location { display:inline-flex; font-size:18rpx; margin:8rpx 0 0 8rpx; gap:4rpx; .ui-symbol { width:18rpx; height:18rpx; } }.item-values { justify-content:flex-start; gap:18rpx; margin-top:10rpx; }.item-quantity { font-size:19rpx; }.item-price { color:#303530; font-size:21rpx; }.item-footer { margin-left:174rpx; min-height:48rpx; padding:6rpx 0 16rpx; font-size:18rpx; }.expiry-badge,.expiry-hint { display:none; }.card-status { display:inline-block; padding:5rpx 10rpx; background:#edf4ea; color:#658a65; border-radius:24rpx; font-size:18rpx; margin-bottom:6rpx; &.is-soon { background:#fff3e3; color:#f1a247; } &.is-expired { background:#fff0f0; color:#ed5d62; } }.items-page .items-fab { width:100rpx; height:100rpx; right:28rpx; background:#75896d; bottom:calc(154rpx + env(safe-area-inset-bottom,0px)); }
/* 参考图布局：标题/概览/检索/双态列表；卡片内容与动作双列分离。 */
.items-page { padding-top: calc(var(--status-bar-height, 0px) + 32rpx); padding-bottom: calc(260rpx + env(safe-area-inset-bottom, 0px)); }
.items-header { margin: 0 28rpx 28rpx; }
.page-title { display:flex; align-items:center; gap:14rpx; font-size:34rpx; font-weight:700; }
.page-summary { font-size:24rpx; color:#333b34; gap:10rpx; margin-top:18rpx; }
.summary-number { color:inherit; }.summary-expiry { color:#ed7750; }
.overview-strip { padding:24rpx 22rpx; min-height:128rpx; box-sizing:border-box; margin-bottom:32rpx; }
.overview-cell { gap:10rpx; font-size:18rpx; padding:0 8rpx; }.stat-value { font-size:44rpx; color:#232a25; }.stat-mark { width:70rpx; height:76rpx; border-radius:24rpx; display:flex; align-items:center; justify-content:center; &::before,&::after { display:none; } }
.search-bar { padding-bottom:0; margin-bottom:24rpx; }.search-box { height:82rpx; padding:0 22rpx; gap:12rpx; border-radius:44rpx; }.search-input { font-size:23rpx; }.search-submit { background:transparent; padding:0; width:38rpx; height:60rpx; display:flex; align-items:center; justify-content:center; flex-shrink:0; }
.search-btn { gap:8rpx; height:82rpx; min-width:140rpx; padding:0 18rpx; font-size:20rpx; background:#879a80; .ui-symbol { width:29rpx; height:29rpx; } }
.category-wrap { margin-bottom:24rpx; }.cat-track { gap:12rpx; }.items-page .chip { min-height:68rpx; padding:0 22rpx; font-size:22rpx; }
.list-toolbar { margin-bottom:26rpx; }.trash-toggle button { height:68rpx; gap:8rpx; font-size:23rpx; padding:0 24rpx; }.result-count { font-size:24rpx; }
.item-card { padding:26rpx 22rpx; margin-bottom:18rpx; border-radius:32rpx; background:#fff; }
.item-body { padding:0; align-items:flex-start; gap:24rpx; }.item-cover { width:150rpx; height:150rpx; border-radius:24rpx; }
.item-main { padding:0; flex:1; min-width:0; }.item-heading { align-items:center; gap:8rpx; min-height:40rpx; }.item-name { font-size:28rpx; line-height:1.35; padding:0; }.card-status { margin:0; flex-shrink:0; max-width:114rpx; font-size:17rpx; line-height:1.35; padding:7rpx 12rpx; }
.item-tags { display:flex; gap:8rpx; margin-top:12rpx; flex-wrap:wrap; }.item-category,.item-location { display:inline-flex; align-items:center; margin:0; padding:4rpx 7rpx; gap:4rpx; font-size:18rpx; border-radius:12rpx; background:#f2f4ef; color:#697268; }.item-location { max-width:100%; }
.item-values { margin-top:12rpx; gap:12rpx; flex-wrap:wrap; }.item-quantity { font-size:19rpx; }.item-price { font-size:20rpx; color:#303530; }.item-footer { margin:14rpx 0 0; min-height:46rpx; padding:12rpx 0 0; font-size:18rpx; color:#80857e; }.expiry-date { gap:6rpx; .ui-symbol { width:20rpx; height:20rpx; } }
.item-actions { width:80rpx; align-self:stretch; display:flex; flex-direction:column; align-items:center; justify-content:space-between; gap:22rpx; padding-left:12rpx; border-left:1rpx solid #f1f2ee; flex-shrink:0; }
.item-action { position:static; width:76rpx; min-height:88rpx; padding:12rpx 0; border-radius:20rpx; font-size:18rpx; color:#ed5a60; background:#fcf1f0; .ui-symbol { width:30rpx; height:30rpx; } }
.manage-action { display:flex; align-items:center; justify-content:center; gap:4rpx; width:86rpx; padding:7rpx 3rpx; font-size:17rpx; background:transparent; color:#5e8068; border:1rpx solid #8aa48b !important; border-radius:20rpx; }
.items-page .items-fab { width:100rpx; height:100rpx; right:28rpx; bottom:calc(160rpx + env(safe-area-inset-bottom,0px)); }
/* 页面图标与容器使用同一 rpx 尺度，覆盖 H5 AppIcon 的全窗口 px 内联值。
   仅作用于物品页，保护首页和公共底栏。 */
/* 效果图右上角绿植与柜子装饰：位于标题与概览卡之下，不拦截交互。 */
.items-page { position: relative; }
.items-decor { position: absolute; top: calc(var(--status-bar-height, 0px) + 44rpx); right: -6rpx; width: 300rpx; height: 136rpx; z-index: 2; pointer-events: none; }
.items-header, .overview-strip { position: relative; z-index: 3; }
.page-title :deep(.app-icon) { width:38rpx !important; height:38rpx !important; }
.stat-mark :deep(.app-icon) { width:50rpx !important; height:50rpx !important; }
.item-category :deep(.app-icon) { width:18rpx !important; height:18rpx !important; }
.manage-action :deep(.app-icon) { width:20rpx !important; height:20rpx !important; }
/* 第二次效果图：分类胶囊小图标、右侧排序入口与底部安全留白。 */
.items-page .chip { gap: 8rpx; }
.items-page .chip :deep(.app-icon) { width: 24rpx !important; height: 24rpx !important; }
.toolbar-right { display: flex; align-items: center; gap: 12rpx; flex-shrink: 0; }
.sort-btn { display: inline-flex; align-items: center; justify-content: center; gap: 6rpx; margin: 0; height: 56rpx; padding: 0 16rpx; border-radius: 28rpx; background: #fffdfa; border: 1rpx solid #e7eae1; color: #5b6b5a; font-size: 21rpx; box-shadow: none; }
.sort-btn.active { background: #879a80; border-color: #879a80; color: #fff; }
.sort-btn :deep(.app-icon) { width: 24rpx !important; height: 24rpx !important; }
.items-page { padding-bottom: calc(340rpx + env(safe-area-inset-bottom, 0px)); }
.items-page .items-fab { z-index: 5; }
.items-page .load-more, .items-page .list-end, .items-page .expiry-explanation { margin-bottom: 24rpx; }
.stat-mark.cube-mark { background: #e8f0e4; }
.stat-mark.clock-mark { background: #fff1dc; }
.stat-mark.alert-mark { background: #fde9ea; }
@media screen and (max-width:360px) { .item-body { gap:14rpx; }.item-cover { width:126rpx; height:142rpx; }.item-name { font-size:27rpx; }.card-status { font-size:16rpx; padding:6rpx 8rpx; }.item-actions { width:70rpx; padding-left:8rpx; }.item-action { width:68rpx; }.manage-action { width:76rpx; } }
</style>
