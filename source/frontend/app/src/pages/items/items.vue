<template>
  <view class="page items-page">
    <!-- 搜索 -->
    <view class="search-bar">
      <view class="search-box">
        <app-icon name="search" :size="32" color="grey" />
        <input class="search-input" v-model="keyword" placeholder="搜索名称/型号/备注/位置"
               confirm-type="search" @confirm="reload" />
      </view>
      <view class="search-btn" @click="reload">搜索</view>
    </view>

    <!-- 分类筛选栏（只读使用 F11） -->
    <scroll-view scroll-x class="cat-bar">
      <view class="chip" :class="{ active: categoryId === null }" @click="filterCat(null)">全部</view>
      <view class="chip" :class="{ active: categoryId === c.id }"
            v-for="c in categories" :key="c.id" @click="filterCat(c.id)">
        {{ c.name }}
      </view>
    </scroll-view>

    <!-- 回收站筛选态（P2-6） -->
    <view class="trash-toggle">
      <text :class="{ active: !showTrash }" @click="setTrash(false)">正常物品</text>
      <text :class="{ active: showTrash }" @click="setTrash(true)">回收站</text>
    </view>

    <!-- 物品卡片列表 -->
    <view class="item-card" v-for="it in list" :key="it.id" @click="goDetail(it)">
      <image v-if="it.image_url" class="item-img" :src="uploadPrefix + it.image_url" mode="aspectFill" />
      <image v-else class="item-img" src="/static/illustrations/default-item-cover.png" mode="aspectFill" />
      <view class="item-main">
        <view class="item-name">{{ it.name }}</view>
        <view class="item-meta">
          <text class="tag" v-if="it.category_name">{{ it.category_name }}</text>
          <text class="tag plain" v-if="it.location">{{ it.location }}</text>
        </view>
        <view class="item-sub">
          数量 {{ it.quantity }}{{ it.unit }}
          <text v-if="it.purchase_amount !== null"> · {{ formatMoney(it.purchase_amount) }}</text>
          <text v-if="it.expiry_date" :class="{ danger: isExpired(it.expiry_date) }">
            · 有效期至 {{ it.expiry_date }}
          </text>
        </view>
      </view>
      <view class="item-actions" @click.stop>
        <view v-if="!showTrash" class="mini-btn danger" @click="onDelete(it)">删除</view>
        <view v-else class="mini-btn" @click="onRestore(it)">恢复</view>
      </view>
    </view>

    <empty-state v-if="!list.length" :image="showTrash ? '/static/illustrations/items-trash-empty.png' : '/static/illustrations/items-empty.png'" icon="inbox"
      :title="showTrash ? '回收站是空的' : '还没有物品'"
      :desc="showTrash ? '' : '点击右下角 + 添加您的第一件物品'" />

    <!-- 新增悬浮按钮 -->
    <view v-if="!showTrash" class="fab" @click="goForm()">
      <app-icon name="plus" :size="52" color="white" />
    </view>

    <!-- 加载更多 -->
    <view v-if="hasMore" class="load-more" @click="loadMore">加载更多</view>

    <custom-tabbar :tab-index="1" />
  </view>
</template>

<script>
import { apiItems, apiCategories, apiDeleteItem, apiRestoreItem } from "../../api";
import { formatMoney } from "../../utils/format";
import config from "../../config";
import AppIcon from "../../components/app-icon/app-icon.vue";
import EmptyState from "../../components/empty-state/empty-state.vue";
import CustomTabbar from "../../components/custom-tabbar/custom-tabbar.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { AppIcon, EmptyState, CustomTabbar },
  data() {
    return {
      keyword: "", categoryId: null, showTrash: false,
      list: [], categories: [],
      page: 1, pageSize: 20, total: 0,
      uploadPrefix: config.UPLOAD_PREFIX,
    };
  },
  computed: {
    hasMore() {
      return this.list.length < this.total;
    },
  },
  onShow() {
    if (!ensureUser()) return;
    // 通知自定义 TabBar：本页显示，重放滑动胶囊/图标动效（参数为本 tab 序号）
    uni.$emit("tabbar-show", 1);
    this.loadCategories();
    // 首页搜索框 / 分类九宫格跳转携带的预填关键词
    const pre = uni.getStorageSync("homePreFillKeyword");
    if (pre) {
      this.keyword = pre;
      uni.removeStorageSync("homePreFillKeyword");
    }
    this.reload();
  },
  onPullDownRefresh() {
    this.reload().finally(() => uni.stopPullDownRefresh());
  },
  methods: {
    formatMoney,
    isExpired(dateStr) {
      return dateStr && new Date(dateStr) < new Date();
    },
    async loadCategories() {
      try {
        const data = await apiCategories();
        this.categories = data.list || [];
      } catch (e) {}
    },
    filterCat(id) {
      this.categoryId = id;
      this.reload();
    },
    setTrash(v) {
      this.showTrash = v;
      this.reload();
    },
    async reload() {
      this.page = 1;
      await this.fetchPage(true);
    },
    async loadMore() {
      this.page += 1;
      await this.fetchPage(false);
    },
    async fetchPage(reset) {
      try {
        const params = {
          page: this.page, page_size: this.pageSize,
          keyword: this.keyword, category_id: this.categoryId,
          include_deleted: this.showTrash ? "1" : undefined,
        };
        const data = await apiItems(params);
        this.total = data.total;
        this.list = reset ? data.list : this.list.concat(data.list);
      } catch (e) {}
    },
    goDetail(it) {
      uni.navigateTo({ url: `/pages/item-detail/item-detail?id=${it.id}` });
    },
    goForm(id) {
      uni.navigateTo({ url: id ? `/pages/item-form/item-form?id=${id}` : "/pages/item-form/item-form" });
    },
    onDelete(it) {
      uni.showModal({
        title: "删除确认",
        content: `确定删除「${it.name}」吗？历史记录将保留可追溯。`,
        success: async (res) => {
          if (res.confirm) {
            await apiDeleteItem(it.id);
            uni.showToast({ title: "已删除", icon: "success" });
            this.reload();
          }
        },
      });
    },
    async onRestore(it) {
      await apiRestoreItem(it.id);
      uni.showToast({ title: "已恢复", icon: "success" });
      this.reload();
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

.items-page { padding: 16rpx 0 160rpx; }

/* 搜索栏 */
.search-bar {
  display: flex; align-items: center; gap: 16rpx;
  padding: 8rpx $pad 24rpx;
}
.search-box {
  flex: 1; display: flex; align-items: center; gap: 12rpx;
  background: $color-card; border-radius: $radius-full;
  padding: 0 28rpx; height: 76rpx;
  box-shadow: $shadow-card;
  .search-input { flex: 1; font-size: $fs-sub; }
}
.search-btn {
  padding: 0 34rpx; height: 76rpx; line-height: 76rpx;
  background: $color-primary; color: #fff;
  border-radius: $radius-full; font-size: $fs-sub; font-weight: 500;
  flex-shrink: 0;
}

/* 分类胶囊 */
.cat-bar { white-space: nowrap; padding: 0 $pad 20rpx; }
.chip {
  display: inline-block; padding: 14rpx 30rpx; margin-right: 16rpx;
  background: $color-card; border-radius: $radius-full;
  font-size: $fs-sub; color: $color-text-sub;
  border: 1rpx solid $color-line;
  &.active { background: $color-primary; color: #fff; border-color: $color-primary; font-weight: 500; }
}

/* 回收站切换 */
.trash-toggle {
  padding: 0 $pad 20rpx; font-size: $fs-caption; color: $color-text-sub;
  text {
    margin-right: 28rpx; padding-bottom: 8rpx;
    &.active { color: $color-primary; font-weight: 600; border-bottom: 3rpx solid $color-primary; }
  }
}

/* 物品卡片 */
.item-card {
  display: flex; gap: 22rpx; margin: 0 $pad 20rpx; padding: 26rpx;
  background: $color-card; border-radius: $radius-lg; align-items: center;
  box-shadow: $shadow-card; box-sizing: border-box;
}
.item-img {
  width: 116rpx; height: 116rpx; border-radius: $radius; flex-shrink: 0;
  background: $color-primary-bg;
}
.placeholder {
  display: flex; align-items: center; justify-content: center;
}
.item-main { flex: 1; min-width: 0; }
.item-name { font-size: $fs-subtitle; font-weight: 600; }
.item-meta { margin-top: 10rpx; display: flex; gap: 10rpx; flex-wrap: wrap; }
.item-sub { margin-top: 10rpx; font-size: $fs-caption; color: $color-text-sub;
  .danger { color: $color-danger; font-weight: 500; } }
.item-actions { display: flex; flex-direction: column; gap: 12rpx; }

/* 悬浮按钮（plus 图标由组件渲染） */
.fab { line-height: 1; }
.load-more { text-align: center; color: $color-primary; padding: 28rpx; font-size: $fs-sub; }
</style>
