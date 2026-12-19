<template>
  <view class="page ai-page">
    <!-- 会话历史入口 -->
    <view class="top-bar">
      <view class="top-link" @click="showHistory">
        <app-icon name="history" :size="30" color="primary" />
        <text>历史会话</text>
      </view>
      <view class="top-link" @click="newConversation">
        <app-icon name="plus" :size="30" color="primary" />
        <text>新对话</text>
      </view>
    </view>

    <!-- 消息区 -->
    <scroll-view scroll-y class="msg-list" :scroll-top="scrollTop" scroll-with-animation>
      <view v-if="!messages.length" class="chat-empty">
        <image class="ai-empty-img" src="/static/illustrations/ai-empty-chat.png" mode="aspectFit" />
        <view class="hint-title">问问家里的情况</view>
        <view class="hint-sub">例如："我家还有几箱牛奶？" "最近买了什么？"</view>
        <view class="chips">
          <view class="chip" v-for="q in suggestions" :key="q" @click="ask(q)">{{ q }}</view>
        </view>
      </view>

      <view v-for="(m, i) in messages" :key="i" class="msg" :class="m.role === 'USER' ? 'mine' : 'theirs'">
        <image v-if="m.role === 'ASSISTANT'" class="avatar-ai-img" src="/static/illustrations/ai-assistant-avatar.png" mode="aspectFill" />
        <view class="msg-body">
          <view class="bubble" :class="m.role === 'USER' ? 'mine' : 'theirs'">{{ m.content }}</view>
          <view v-if="m.role === 'ASSISTANT' && m.sources && m.sources.length" class="sources">
            依据：{{ m.sources.map(s => s.snippet).join("、") }}
          </view>
        </view>
      </view>
      <view v-if="sending" class="msg theirs">
        <image class="avatar-ai-img" src="/static/illustrations/ai-assistant-avatar.png" mode="aspectFill" />
        <view class="bubble theirs typing">AI 思考中…</view>
      </view>
    </scroll-view>

    <!-- 输入区 -->
    <view class="input-bar">
      <view class="chat-input-wrap">
        <input class="chat-input" v-model="input" confirm-type="send"
               placeholder="输入问题，如：我家有几箱牛奶？" @confirm="send" />
      </view>
      <view class="send-btn" @click="send">
        <app-icon name="send" :size="36" color="white" />
      </view>
    </view>

    <!-- 历史会话弹层 -->
    <view v-if="historyVisible" class="mask" @click="historyVisible = false">
      <view class="sheet" @click.stop>
        <view class="sheet-head">
          <text>历史会话</text>
          <view class="close" @click="historyVisible = false">
            <app-icon name="x" :size="36" color="grey" />
          </view>
        </view>
        <scroll-view scroll-y class="sheet-body">
          <view class="conv" v-for="c in conversations" :key="c.id" @click="openConversation(c)">
            <view class="conv-icon">
              <app-icon name="chat" :size="32" color="primary" />
            </view>
            <view class="conv-main">
              <view class="conv-title">{{ c.title }}</view>
              <view class="conv-time">{{ formatDate(c.last_message_at, true) }}</view>
            </view>
            <view class="conv-del" @click.stop="deleteConversation(c)">
              <app-icon name="trash" :size="32" color="danger" />
            </view>
          </view>
          <empty-state v-if="!conversations.length" image="/static/illustrations/ai-history-empty.png" icon="inbox" title="暂无历史会话" />
        </scroll-view>
      </view>
    </view>

    <custom-tabbar :tab-index="3" />
  </view>
</template>

<script>
import { apiAiChat, apiAiConversations, apiAiMessages, apiAiDeleteConversation } from "../../api";
import { formatDate } from "../../utils/format";
import AppIcon from "../../components/app-icon/app-icon.vue";
import EmptyState from "../../components/empty-state/empty-state.vue";
import CustomTabbar from "../../components/custom-tabbar/custom-tabbar.vue";
import { ensureUser } from "../../utils/auth";

export default {
  components: { AppIcon, EmptyState, CustomTabbar },
  data() {
    return {
      conversationId: null,
      messages: [],
      input: "", sending: false, scrollTop: 0,
      historyVisible: false, conversations: [],
      suggestions: ["我家有几箱牛奶？", "最近一个月买了什么？", "有什么快过期的物品？", "未完成的待办有哪些？"],
    };
  },
  onShow() {
    if (!ensureUser()) return;
    // 通知自定义 TabBar：本页显示，重放滑动胶囊/图标动效（参数为本 tab 序号）
    uni.$emit("tabbar-show", 3);
  },
  methods: {
    formatDate,
    newConversation() {
      this.conversationId = null;
      this.messages = [];
    },
    async showHistory() {
      const data = await apiAiConversations({ page: 1, page_size: 20 });
      this.conversations = data.list;
      this.historyVisible = true;
    },
    async openConversation(c) {
      this.historyVisible = false;
      const data = await apiAiMessages(c.id, { page_size: 50 });
      this.conversationId = c.id;
      this.messages = data.list;
      this.scrollBottom();
    },
    deleteConversation(c) {
      uni.showModal({
        title: "删除会话",
        content: `确定删除「${c.title}」吗？仅影响您本人的会话。`,
        success: async (res) => {
          if (res.confirm) {
            await apiAiDeleteConversation(c.id);
            if (this.conversationId === c.id) this.newConversation();
            this.showHistory();
          }
        },
      });
    },
    ask(q) {
      this.input = q;
      this.send();
    },
    async send() {
      const q = this.input.trim();
      if (!q || this.sending) return;
      this.input = "";
      this.messages.push({ role: "USER", content: q });
      this.sending = true;
      this.scrollBottom();
      try {
        const data = await apiAiChat({ question: q, conversation_id: this.conversationId });
        this.conversationId = data.conversation_id;
        this.messages.push({ role: "ASSISTANT", content: data.answer, sources: data.sources });
        if (data.fallback) {
          uni.showToast({ title: "AI 暂不可用，已返回提示", icon: "none" });
        }
      } catch (e) {
        this.messages.pop();
      } finally {
        this.sending = false;
        this.scrollBottom();
      }
    },
    scrollBottom() {
      this.$nextTick(() => {
        this.scrollTop = this.messages.length * 1000 + 1000;
      });
    },
  },
};
</script>

<style lang="scss" scoped>
@import "../../styles/theme.scss";

/* H5 下 100vh 含导航栏与 TabBar，需扣除 --window-top/--window-bottom，
   否则底部输入栏会被 TabBar 遮挡（小程序无这两个变量，回退 0 即为正确值） */
.ai-page {
  height: calc(100vh - var(--window-top, 0px) - var(--window-bottom, 0px));
  min-height: 0;
  display: flex; flex-direction: column; background: $color-bg;
  padding-bottom: 146rpx; box-sizing: border-box;
}

/* 顶栏 */
.top-bar {
  display: flex; justify-content: space-between; padding: 16rpx $pad;
  flex-shrink: 0;
  background: $color-bg;
}
.top-link {
  display: flex; align-items: center; gap: 8rpx;
  color: $color-primary; font-size: $fs-sub; font-weight: 500;
}

/* 消息区 */
.msg-list { flex: 1; padding: 0 $pad; box-sizing: border-box; }
.chat-empty { padding-top: 100rpx; display: flex; flex-direction: column; align-items: center; }
.ai-empty-img { width: 280rpx; height: 280rpx; margin-bottom: 16rpx; animation: clayFloat 3.6s ease-in-out infinite; }
.avatar-ai-img { width: 60rpx; height: 60rpx; border-radius: 50%; flex-shrink: 0; box-shadow: $shadow-clay-tile; }
.ai-logo {
  width: 128rpx; height: 128rpx;
  display: flex; align-items: center; justify-content: center;
  margin-bottom: 28rpx;
  background: linear-gradient(160deg, $color-primary 0%, $color-primary-dark 100%);
  border-radius: 50%;
  box-shadow: $shadow-primary;
}
.hint-title { font-size: $fs-title; font-weight: 600; text-align: center; }
.hint-sub { margin-top: 14rpx; font-size: $fs-sub; color: $color-text-sub; text-align: center; }
.chips { margin-top: 44rpx; display: flex; flex-wrap: wrap; gap: 16rpx; justify-content: center; }
.chip {
  padding: 16rpx 30rpx; background: $color-card; border-radius: $radius-full;
  font-size: $fs-sub; color: $color-primary;
  border: 1rpx solid rgba(94, 128, 104, 0.35);
  box-shadow: $shadow-card;
}

/* 消息气泡 */
.msg { margin: 24rpx 0; display: flex; gap: 14rpx; }
.msg.mine { align-items: flex-start; justify-content: flex-end; }
.avatar-ai {
  width: 56rpx; height: 56rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  background: $color-primary; border-radius: 50%;
}
.msg-body { max-width: 78%; display: flex; flex-direction: column; }
.bubble {
  padding: 24rpx 30rpx; border-radius: 24rpx; font-size: $fs-body;
  line-height: 1.6; word-break: break-all;
  &.mine {
    background: $color-primary; color: #fff; border-bottom-right-radius: 8rpx;
  }
  &.theirs {
    background: $color-card; color: $color-text; border-bottom-left-radius: 8rpx;
    box-shadow: $shadow-card;
  }
}
.typing { color: $color-text-sub; }
.sources {
  margin-top: 10rpx; font-size: 20rpx; color: $color-text-hint;
}

/* 输入区 */
.input-bar {
  display: flex; align-items: center; gap: 16rpx;
  padding: 18rpx $pad calc(20rpx + env(safe-area-inset-bottom, 0px));
  background: $color-bg; border-top: 1rpx solid $color-line;
  flex-shrink: 0;
}
.chat-input-wrap {
  flex: 1; background: $color-card; border-radius: $radius-full;
  padding: 0 30rpx; height: 80rpx; display: flex; align-items: center;
  box-shadow: $shadow-card;
  .chat-input { flex: 1; font-size: $fs-sub; }
}
.send-btn {
  width: 80rpx; height: 80rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  background: $color-primary; border-radius: 50%;
  box-shadow: $shadow-primary;
}

/* 历史弹层 */
.mask {
  position: fixed; inset: 0; background: rgba(0, 0, 0, 0.4); z-index: 100;
  display: flex; align-items: flex-end;
}
.sheet {
  width: 100%; background: $color-bg;
  border-radius: 36rpx 36rpx 0 0; padding: 36rpx 32rpx;
  box-sizing: border-box;
  padding-bottom: calc(32rpx + env(safe-area-inset-bottom, 0px));
}
.sheet-head {
  display: flex; justify-content: space-between; align-items: center;
  font-size: $fs-subtitle; font-weight: 600;
  margin-bottom: 20rpx;
}
.sheet-body { max-height: 50vh; }
.conv {
  display: flex; align-items: center; gap: 16rpx; padding: 22rpx 0;
  border-bottom: 1rpx solid $color-line;
}
.conv-icon {
  width: 68rpx; height: 68rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
  background: $color-primary-bg; border-radius: $radius;
}
.conv-main { flex: 1; min-width: 0; }
.conv-title { font-size: $fs-body; font-weight: 500; }
.conv-time { margin-top: 6rpx; font-size: $fs-caption; color: $color-text-sub; }
.conv-del {
  width: 64rpx; height: 64rpx; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
}
</style>
