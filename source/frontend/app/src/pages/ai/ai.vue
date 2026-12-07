<template>
  <view class="page ai-page">
    <!-- 会话历史入口 -->
    <view class="top-bar">
      <text class="hist-link" @click="showHistory">历史会话</text>
      <text class="new-link" @click="newConversation">+ 新对话</text>
    </view>

    <!-- 消息区 -->
    <scroll-view scroll-y class="msg-list" :scroll-top="scrollTop" scroll-with-animation>
      <view v-if="!messages.length" class="empty chat-empty">
        <view class="ai-logo">AI</view>
        <view class="hint-title">问问家里的情况</view>
        <view class="hint-sub">例如："我家还有几箱牛奶？" "最近买了什么？"</view>
        <view class="chips">
          <view class="chip" v-for="q in suggestions" :key="q" @click="ask(q)">{{ q }}</view>
        </view>
      </view>

      <view v-for="(m, i) in messages" :key="i" class="msg" :class="m.role === 'USER' ? 'mine' : 'theirs'">
        <view class="bubble" :class="m.role === 'USER' ? 'mine' : 'theirs'">{{ m.content }}</view>
        <view v-if="m.role === 'ASSISTANT' && m.sources && m.sources.length" class="sources">
          依据：{{ m.sources.map(s => s.snippet).join("、") }}
        </view>
      </view>
      <view v-if="sending" class="msg theirs"><view class="bubble theirs typing">AI 思考中…</view></view>
    </scroll-view>

    <!-- 输入区 -->
    <view class="input-bar">
      <input class="input chat-input" v-model="input" confirm-type="send"
             placeholder="输入问题，如：我家有几箱牛奶？" @confirm="send" />
      <view class="send-btn" @click="send">发送</view>
    </view>

    <!-- 历史会话弹层 -->
    <view v-if="historyVisible" class="mask" @click="historyVisible = false">
      <view class="sheet" @click.stop>
        <view class="sheet-head">
          <text>历史会话</text>
          <text class="close" @click="historyVisible = false">×</text>
        </view>
        <scroll-view scroll-y class="sheet-body">
          <view class="conv" v-for="c in conversations" :key="c.id" @click="openConversation(c)">
            <view class="conv-main">
              <view class="conv-title">{{ c.title }}</view>
              <view class="conv-time">{{ formatDate(c.last_message_at, true) }}</view>
            </view>
            <view class="conv-del" @click.stop="deleteConversation(c)">删除</view>
          </view>
          <view v-if="!conversations.length" class="empty">暂无历史会话</view>
        </scroll-view>
      </view>
    </view>
  </view>
</template>

<script>
import { apiAiChat, apiAiConversations, apiAiMessages, apiAiDeleteConversation } from "../../api";
import { formatDate } from "../../utils/format";

export default {
  data() {
    return {
      conversationId: null,
      messages: [],
      input: "", sending: false, scrollTop: 0,
      historyVisible: false, conversations: [],
      suggestions: ["我家有几箱牛奶？", "最近一个月买了什么？", "有什么快过期的物品？", "未完成的待办有哪些？"],
    };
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
  min-height: 0; /* 覆盖 .page 的 min-height:100vh，否则高度被撑回全屏导致输入栏被 TabBar 遮挡 */
  display: flex; flex-direction: column; background: $color-bg;
}
.top-bar {
  display: flex; justify-content: space-between; padding: 20rpx $pad;
  font-size: 26rpx;
}
.hist-link, .new-link { color: $color-primary; }
.msg-list { flex: 1; padding: 0 $pad; box-sizing: border-box; }
.chat-empty { padding-top: 120rpx; }
.ai-logo {
  width: 110rpx; height: 110rpx; line-height: 110rpx; text-align: center; margin: 0 auto 24rpx;
  background: $color-primary; color: #fff; border-radius: 50%; font-size: 44rpx;
}
.hint-title { font-size: 32rpx; font-weight: 600; text-align: center; }
.hint-sub { margin-top: 12rpx; font-size: 24rpx; color: $color-text-sub; text-align: center; }
.chips { margin-top: 40rpx; display: flex; flex-wrap: wrap; gap: 16rpx; justify-content: center; }
.chip {
  padding: 14rpx 28rpx; background: #fff; border-radius: 999rpx; font-size: 24rpx;
  color: $color-primary; border: 1rpx solid rgba(94, 128, 104, 0.3);
}
.msg { margin: 20rpx 0; display: flex; flex-direction: column; }
.msg.mine { align-items: flex-end; }
.bubble {
  max-width: 80%; padding: 22rpx 28rpx; border-radius: 20rpx; font-size: 28rpx;
  line-height: 1.6; word-break: break-all;
  &.mine { background: $color-primary; color: #fff; border-bottom-right-radius: 6rpx; }
  &.theirs { background: #fff; color: $color-text; border-bottom-left-radius: 6rpx; }
}
.typing { color: $color-text-sub; }
.sources {
  margin-top: 10rpx; font-size: 20rpx; color: $color-text-sub; max-width: 80%;
}
.input-bar {
  display: flex; gap: 16rpx; padding: 20rpx $pad 24rpx;
  background: $color-bg; border-top: 1rpx solid $color-line;
  flex-shrink: 0;
}
.chat-input { flex: 1; }
.send-btn {
  padding: 0 40rpx; line-height: 72rpx; background: $color-primary; color: #fff;
  border-radius: $radius; font-size: 28rpx; flex-shrink: 0;
}
.mask {
  position: fixed; inset: 0; background: rgba(0, 0, 0, 0.4); z-index: 100;
  display: flex; align-items: flex-end;
}
.sheet {
  width: 100%; background: #fff; border-radius: 32rpx 32rpx 0 0; padding: 32rpx;
  box-sizing: border-box;
}
.sheet-head {
  display: flex; justify-content: space-between; font-size: 30rpx; font-weight: 600;
  margin-bottom: 20rpx;
  .close { font-size: 40rpx; color: $color-text-sub; }
}
.sheet-body { max-height: 50vh; }
.conv {
  display: flex; align-items: center; padding: 20rpx 0;
  border-bottom: 1rpx solid $color-line;
}
.conv-main { flex: 1; }
.conv-title { font-size: 28rpx; }
.conv-time { margin-top: 6rpx; font-size: 22rpx; color: $color-text-sub; }
.conv-del { color: $color-danger; font-size: 24rpx; padding: 8rpx 16rpx; }
</style>
