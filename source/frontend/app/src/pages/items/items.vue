<template>
  <view class="page items-page">
    <!-- 搜索 -->
    <view class="search-bar">
      <input class="input search-input" v-model="keyword" placeholder="搜索名称/型号/备注/位置"
             confirm-type="search" @confirm="reload" />
      <view class="search-btn" @click="reload">搜索</view>
    </view>

    <!-- 分类筛选栏（只读使用 F11） -->
    <scroll-view scroll-x class="cat-bar">
      <view class="cat" :class="{ active: categoryId === null }" @click="filterCat(null)">全部</view>
      <view class="cat" :class="{ active: categoryId === c.id }"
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
      <view v-else class="item-img placeholder">{{ (it.name || "?").slice(0, 1) }}</view>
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

    <view v-if="!list.length" class="empty">
      {{ showTrash ? "回收站是空的" : "还没有物品，点击右下角 + 添加" }}
    </view>

    <!-- 新增悬浮按钮 -->
    <view v-if="!showTrash" class="fab" @click="goForm()">+</view>

    <!-- 加载更多 -->
    <view v-if="hasMore" class="load-more" @click="loadMore">加载更多</view>
  </view>
</template>

<script>
import { apiItems, apiCategories, apiDeleteItem, apiRestoreItem } from "../../api";
import { formatMoney } from "../../utils/format";
import config from "../../config";

export default {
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
    this.loadCategories();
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

.items-page { padding: 24rpx 0 120rpx; }
.search-bar { display: flex; gap: 16rpx; padding: 0 $pad 20rpx; }
.search-input { flex: 1; }
.search-btn {
  padding: 0 36rpx; line-height: 72rpx; background: $color-primary;
  color: #fff; border-radius: $radius; font-size: 26rpx;
}
.cat-bar { white-space: nowrap; padding: 0 $pad 20rpx; }
.cat {
  display: inline-block; padding: 10rpx 28rpx; margin-right: 16rpx;
  background: #fff; border-radius: 999rpx; font-size: 26rpx; color: $color-text-sub;
  &.active { background: $color-primary; color: #fff; }
}
.trash-toggle {
  padding: 0 $pad 20rpx; font-size: 24rpx; color: $color-text-sub;
  text { margin-right: 24rpx; &.active { color: $color-primary; font-weight: 600; } }
}
.item-card {
  display: flex; gap: 20rpx; margin: 0 $pad 20rpx; padding: 24rpx;
  background: #fff; border-radius: $radius-lg; align-items: center;
  box-shadow: 0 2rpx 12rpx rgba(94, 128, 104, 0.06);
}
.item-img {
  width: 110rpx; height: 110rpx; border-radius: $radius; flex-shrink: 0;
  background: rgba(94, 128, 104, 0.1);
}
.placeholder {
  display: flex; align-items: center; justify-content: center;
  color: $color-primary; font-size: 44rpx;
}
.item-main { flex: 1; min-width: 0; }
.item-name { font-size: 30rpx; font-weight: 500; }
.item-meta { margin-top: 8rpx; display: flex; gap: 10rpx; flex-wrap: wrap; }
.item-sub { margin-top: 8rpx; font-size: 24rpx; color: $color-text-sub;
  .danger { color: $color-danger; } }
.item-actions { display: flex; flex-direction: column; gap: 10rpx; }
.mini-btn {
  font-size: 22rpx; color: $color-primary; border: 1rpx solid $color-primary;
  padding: 6rpx 20rpx; border-radius: 999rpx;
  &.danger { color: $color-danger; border-color: $color-danger; }
}
.fab {
  position: fixed; right: 40rpx;
  bottom: calc(60rpx + var(--window-bottom, 0px));
  width: 108rpx; height: 108rpx;
  line-height: 100rpx; text-align: center; background: $color-primary; color: #fff;
  border-radius: 50%; font-size: 56rpx; box-shadow: 0 8rpx 24rpx rgba(94, 128, 104, 0.35);
}
.load-more { text-align: center; color: $color-primary; padding: 24rpx; font-size: 26rpx; }
</style>
