<template>
  <view class="page ai-page">
    <view class="landscape" aria-hidden="true"><view class="landscape-wave wave-one" /><view class="landscape-wave wave-two" /></view>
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
        <view class="hint-sub">例如：“我家还有几罐牛奶？” “最近买了什么？”</view>
        <view class="chips">
          <view class="chip" v-for="(q, i) in suggestions" :key="q" @click="ask(q)"><view class="suggestion-icon"><app-icon :name="['box', 'wallet', 'clock', 'check'][i]" :size="30" color="primary" /></view><text>{{ q }}</text><app-icon name="chevron-right" :size="22" color="grey" /></view>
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

    <view v-if="chatError" class="chat-error">{{ chatError }}</view>
    <!-- 输入区 -->
    <view class="input-bar">
      <view class="chat-input-wrap">
        <input class="chat-input" v-model="input" confirm-type="send"
               placeholder="输入问题，如：我家有几箱牛奶？" @confirm="send" />
      </view>
      <button class="send-btn" @click="send" :disabled="sending || opening || deleteBusy || !input.trim()" aria-label="发送问题">
        <app-icon name="send" :size="36" color="white" />
      </button>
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
        <view v-if="historyLoading" class="history-state">正在加载历史会话…</view>
        <view v-else-if="historyError" class="history-state" @click="showHistory">{{ historyError }} · 点击重试</view>
        <scroll-view v-else scroll-y class="sheet-body">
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
      historyLoading: false, historyError: '', chatError: '', opening: false,
      deleteBusy: false, deleteRelease: null, disposed: false,
      historySeq: 0, messageSeq: 0, chatSeq: 0, deleteSeq: 0,
      suggestions: ["我家有几箱牛奶？", "最近一个月买了什么？", "有什么快过期的物品？", "未完成的待办有哪些？"],
    };
  },
  onShow() {
    if (!ensureUser()) return;
    // 通知自定义 TabBar：本页显示，重放滑动胶囊/图标动效（参数为本 tab 序号）
    uni.$emit("tabbar-show", 3);
  },
  onUnload() {
    this.disposed = true;
    this.historySeq++; this.messageSeq++; this.chatSeq++; this.deleteSeq++;
    const release = this.deleteRelease; this.deleteRelease = null;
    if (typeof release === 'function') release();
    this.deleteBusy = false; this.historyLoading = false; this.opening = false; this.sending = false;
  },
  methods: {
    formatDate,
    validId(value) {
      return ['number', 'string'].includes(typeof value) && String(value).trim() !== ''
        && Number.isSafeInteger(Number(value)) && Number(value) > 0;
    },
    validMessages(list) {
      return Array.isArray(list) && list.every(m => m && ['USER', 'ASSISTANT'].includes(m.role)
        && typeof m.content === 'string' && (m.sources === undefined || m.sources === null || (Array.isArray(m.sources)
          && m.sources.every(s => s && typeof s.snippet === 'string'))));
    },
    newConversation() {
      if (this.disposed || this.deleteBusy || this.sending || this.opening) return;
      this.messageSeq++; this.chatSeq++;
      this.conversationId = null;
      this.messages = []; this.chatError = ''; this.input = '';
    },
    async showHistory() {
      if (this.disposed || this.deleteBusy) return;
      const seq = ++this.historySeq;
      this.historyVisible = true;
      this.historyLoading = true; this.historyError = '';
      try {
        const data = await apiAiConversations({ page: 1, page_size: 20 });
        if (this.disposed || seq !== this.historySeq) return;
        if (!data || !Array.isArray(data.list) || !data.list.every(c => c && this.validId(c.id) && typeof c.title === 'string')) throw new Error('Invalid conversation list');
        this.conversations = data.list;
      } catch (e) {
        if (!this.disposed && seq === this.historySeq) this.historyError = '历史会话加载失败，请重试';
      } finally {
        if (!this.disposed && seq === this.historySeq) this.historyLoading = false;
      }
    },
    async openConversation(c) {
      if (this.disposed || this.deleteBusy || this.sending) return;
      if (!c || !this.validId(c.id)) { this.historyError = '会话信息无效，请刷新列表'; return; }
      const id = Number(c.id), seq = ++this.messageSeq;
      this.opening = true; this.historyError = '';
      try {
        const data = await apiAiMessages(id, { page_size: 50 });
        if (this.disposed || seq !== this.messageSeq) return;
        if (!data || !this.validMessages(data.list)) throw new Error('Invalid message list');
        this.conversationId = id;
        this.messages = data.list;
        this.chatError = ''; this.historyVisible = false;
        this.scrollBottom();
      } catch (e) {
        if (!this.disposed && seq === this.messageSeq) this.historyError = '会话消息加载失败，请重试';
      } finally {
        if (!this.disposed && seq === this.messageSeq) this.opening = false;
      }
    },
    deleteConversation(c) {
      if (this.disposed || this.deleteBusy || this.sending || this.opening) return;
      if (!c || !this.validId(c.id)) { this.historyError = '会话信息无效，请刷新列表'; return; }
      // 确认框出现之前即持有共享锁；只删除当时快照的 id，绝不读取后续变更的 c。
      const id = Number(c.id), title = String(c.title || '未命名会话'), seq = ++this.deleteSeq;
      this.deleteBusy = true; this.historyError = '';
      this.historySeq++; this.historyLoading = false;
      return new Promise(resolve => {
        let decisionHandled = false;
        const active = () => !this.disposed && seq === this.deleteSeq;
        const finish = (result) => {
          if (active()) { this.deleteBusy = false; this.deleteRelease = null; }
          resolve(result);
        };
        this.deleteRelease = () => { decisionHandled = true; finish(false); };
        const fail = () => {
          if (decisionHandled) return;
          decisionHandled = true;
          if (active()) this.historyError = '删除确认失败，请重试';
          finish(false);
        };
        try {
          uni.showModal({
            title: '删除会话',
            content: `确定删除「${title}」吗？仅影响您本人的会话。`,
            success: async (res) => {
              if (decisionHandled) return;
              decisionHandled = true;
              if (!active() || !res || res.confirm !== true) { finish(false); return; }
              // 确认期间若外部改变状态，也不允许与发送/打开会话并发删除。
              if (this.sending || this.opening) { finish(false); return; }
              let deleted = false;
              try {
                await apiAiDeleteConversation(id);
                if (!active()) return;
                deleted = true;
                this.messageSeq++; this.chatSeq++;
                if (Number(this.conversationId) === id) {
                  this.conversationId = null; this.messages = []; this.input = ''; this.chatError = '';
                }
              } catch (e) {
                if (active()) this.historyError = '删除失败，请重试';
              } finally {
                const refresh = active() && deleted;
                finish(deleted);
                if (refresh) this.showHistory();
              }
            },
            fail,
          });
        } catch (e) { fail(); }
      });
    },
    ask(q) {
      if (this.disposed || this.deleteBusy || this.sending || this.opening) return;
      this.input = q;
      return this.send();
    },
    async send() {
      const q = this.input.trim();
      if (!q || this.disposed || this.deleteBusy || this.sending || this.opening) return;
      const seq = ++this.chatSeq, conversationId = this.conversationId;
      const userMessage = { role: 'USER', content: q };
      this.chatError = ''; this.input = '';
      this.messages.push(userMessage);
      this.sending = true;
      this.scrollBottom();
      try {
        const data = await apiAiChat({ question: q, conversation_id: conversationId });
        if (this.disposed || seq !== this.chatSeq) return;
        if (!data || !this.validId(data.conversation_id) || typeof data.answer !== 'string' || !data.answer.trim()
          || (conversationId !== null && Number(data.conversation_id) !== Number(conversationId))
          || (data.sources !== undefined && data.sources !== null && (!Array.isArray(data.sources)
            || !data.sources.every(s => s && typeof s.snippet === 'string')))) throw new Error('Invalid chat response');
        this.conversationId = Number(data.conversation_id);
        this.messages.push({ role: 'ASSISTANT', content: data.answer, sources: data.sources || [] });
        if (data.fallback) uni.showToast({ title: 'AI 暂不可用，已返回提示', icon: 'none' });
      } catch (e) {
        if (this.disposed || seq !== this.chatSeq) return;
        const index = this.messages.indexOf(userMessage);
        if (index >= 0) this.messages.splice(index, 1);
        if (!this.input.trim()) this.input = q;
        this.chatError = '发送失败，问题已保留，请重新发送';
      } finally {
        if (!this.disposed && seq === this.chatSeq) { this.sending = false; this.scrollBottom(); }
      }
    },
    scrollBottom() {
      if (this.disposed) return;
      this.$nextTick(() => {
        if (!this.disposed) this.scrollTop = this.messages.length * 1000 + 1000;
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
/* 第二次效果图：浅色聊天工作区，入口胶囊与低对比提问卡。 */
.ai-page { background:#f7f5ef; padding-top:26rpx; padding-bottom:156rpx; }.ai-heading { padding:0 30rpx 24rpx; font-size:36rpx; font-weight:700; color:#2d352e; flex-shrink:0; }.top-bar { background:transparent; padding:0 30rpx 24rpx; gap:20rpx; }.top-link { background:#fffefa; border-radius:34rpx; padding:16rpx 26rpx; font-size:23rpx; color:#71856b; }.msg-list { padding:0 30rpx; min-height:0; }.chat-empty { padding-top:28rpx; }.ai-empty-img { width:240rpx; height:240rpx; animation:none; margin-bottom:18rpx; }.hint-title { font-size:29rpx; color:#344233; font-weight:650; }.hint-sub { font-size:21rpx; margin-top:18rpx; line-height:1.7; color:#92968b; }.chips { width:100%; gap:14rpx; margin-top:36rpx; }.chip { width:100%; box-sizing:border-box; border:0; border-radius:26rpx; padding:24rpx 26rpx; font-size:24rpx; color:#596a52; box-shadow:0 6rpx 16rpx rgba(80,97,67,.04); }.bubble { border-radius:28rpx; font-size:25rpx; padding:24rpx; &.mine { background:#829779; } &.theirs { background:#fffefa; box-shadow:none; } }.avatar-ai-img { box-shadow:none; width:64rpx; height:64rpx; }.input-bar { border:0; background:transparent; gap:14rpx; padding:20rpx 28rpx; }.chat-input-wrap { height:84rpx; padding:0 26rpx; background:#fffefa; box-shadow:none; .chat-input { font-size:23rpx; } }.send-btn { width:84rpx; height:84rpx; background:#7c9273; box-shadow:none; }.sources { line-height:1.5; color:#8c9485; }

.ai-heading { text-align:center; font-size:26rpx; padding-bottom:24rpx; }.top-link { background:transparent; padding:4rpx 0; font-size:25rpx; }.chat-empty { padding-top:16rpx; }.ai-empty-img { width:100%; height:340rpx; margin-bottom:12rpx; }.hint-title { font-size:42rpx; color:#2b3b2c; }.hint-sub { font-size:22rpx; }.chips { gap:12rpx; margin-top:34rpx; }.chip { width:calc(50% - 6rpx); display:flex; align-items:center; gap:7rpx; padding:16rpx 12rpx; border-radius:26rpx; font-size:19rpx; min-height:84rpx; text { flex:1; min-width:0; line-height:1.5; } }.suggestion-icon { width:54rpx; height:54rpx; border-radius:50%; display:flex; align-items:center; justify-content:center; background:#edf5e8; flex-shrink:0; }
/* 移动端构图：原生导航下的工具栏、插画提问区与贴底输入区。 */
.ai-page { position:relative; isolation:isolate; padding-top:12rpx; padding-bottom:140rpx; background:#f8f6f0; }
.landscape { position:absolute; left:0; right:0; top:55%; height:270rpx; overflow:hidden; z-index:-1; pointer-events:none; }
.landscape-wave { position:absolute; width:115%; height:190rpx; border-radius:50%; background:#e9efdf; opacity:.62; }
.wave-one { right:-28%; top:4rpx; transform:rotate(-20deg); }
.wave-two { left:-40%; top:66rpx; background:#eff1e7; transform:rotate(17deg); }
.top-bar { padding:8rpx 30rpx 18rpx; align-items:center; }
.top-link { min-height:48rpx; gap:8rpx; color:#628269; }
.msg-list { padding:0 30rpx; position:relative; }
.chat-empty { padding-top:12rpx; }
.ai-empty-img { width:100%; height:350rpx; margin-bottom:0; }
.hint-title { margin-top:8rpx; font-size:42rpx; font-weight:700; letter-spacing:-1rpx; }
.hint-sub { margin-top:14rpx; font-size:23rpx; line-height:1.6; color:#8e9189; }
.chips { margin-top:30rpx; gap:12rpx; }
.chip { width:calc(50% - 6rpx); min-height:92rpx; padding:14rpx 16rpx; background:#fff; gap:10rpx; border-radius:28rpx; box-shadow:0 10rpx 18rpx rgba(71,82,62,.06); }
.chip text { color:#38473d; font-size:20rpx; line-height:1.4; }
.suggestion-icon { width:58rpx; height:58rpx; background:#f0f6ee; }
.input-bar { padding:18rpx 30rpx 16rpx; gap:14rpx; }
.chat-input-wrap { height:82rpx; background:#fff; box-shadow:0 10rpx 20rpx rgba(71,82,62,.07); padding:0 28rpx; }
.send-btn { margin:0; padding:0; border-radius:50%; width:82rpx; height:82rpx; background:#61866a; }
.send-btn::after { border:0; }
.send-btn[disabled] { background:#9daf9c; opacity:.85; }
.chat-error { margin:4rpx 30rpx; padding:14rpx 20rpx; border-radius:18rpx; background:#fff1e9; color:#96654b; font-size:23rpx; flex-shrink:0; }
.history-state { padding:40rpx 0; color:#8b9185; font-size:26rpx; text-align:center; }
.msg-body { min-width:0; }
.sources { font-size:22rpx; word-break:break-all; }
</style>
