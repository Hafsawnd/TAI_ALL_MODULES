<script>
import logoTA from '@/assets/TAI_logo.svg'
import { mapActions, mapGetters, mapMutations } from 'vuex'

import NewChatModal from '@/components/NewChatModal.vue'
import EditChatModal from '@/components/EditChatModal.vue'

export default {
  name: 'Cb_Budget',

  components: {
    NewChatModal,
    EditChatModal,
  },

  data() {
    return {
      userInput: '',
      currentType: 'budget',
      logoPath: logoTA,
      showNewModal: false,
      openMenuId: null,
      showEditModal: false,
      selectedChatForEdit: null,
    }
  },

  methods: {
    ...mapActions('conversation', [
      'fetchConversations',
      'selectConversation',
      'editConversationName',
    ]),
    ...mapActions('user', ['LogoutAction']),
    ...mapActions('message', ['fetchMessages', 'addMessage']),

    ...mapMutations('conversation', ['SET_ACTIVE_ID', 'EMPTY_CONV_LIST']),

    handleSelectConversation(id) {
      this.selectConversation(id).then(() => {
        this.scrollToBottom()
      })
    },

    sendMessage() {
      if (!this.userInput.trim() || !this.activeId) return

      const content = this.userInput
      this.userInput = ''
      this.addMessage({
        id_conv: this.activeId,
        sender: 'user',
        content: content,
      })
        .then(() => {
          this.scrollToBottom()
        })
        .catch((error) => {
          console.error('Failed to send message:', error)
        })

      this.scrollToBottom()
    },

    scrollToBottom() {
      this.$nextTick().then(() => {
        const chatWin = this.$refs.chatWindow
        if (chatWin) {
          chatWin.scrollTo({ top: chatWin.scrollHeight, behavior: 'smooth' })
        }
      })
    },

    openCreateModal() {
      this.showNewModal = true
    },
    toggleMenu(id) {
      this.openMenuId = this.openMenuId === id ? null : id
    },
    closeMenu() {
      this.openMenuId = null
    },
    openEditModal(chat) {
      this.selectedChatForEdit = chat
      this.showEditModal = true
      this.openMenuId = null
    },

    formatTime(iso) {
      if (!iso) return ''
      const d = new Date(iso)
      if (Number.isNaN(d.getTime())) return ''
      return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    },
  },

  mounted() {
    this.SET_ACTIVE_ID(null)
    this.$store.commit('message/SET_MESSAGES', [], { root: true })
    this.fetchConversations(this.currentType)
    window.addEventListener('click', this.closeMenu)
  },

  beforeUnmount() {
    this.EMPTY_CONV_LIST()
    this.$store.commit('message/SET_MESSAGES', [], { root: true })
    window.removeEventListener('click', this.closeMenu)
  },

  updated() {
    this.scrollToBottom()
  },

  computed: {
    ...mapGetters('conversation', {
      conversations: 'getConversations',
      activeId: 'getActiveConvId',
    }),
    ...mapGetters('message', {
      messages: 'getMessages',
    }),
    ...mapGetters('user', {
      activeUser: 'getUserActive',
    }),
    activeConversation() {
      if (!this.activeId) return null
      return this.conversations.find((c) => c.id_conv === this.activeId) || null
    },
    activeConvTitle() {
      return this.activeConversation?.name || ''
    },
    messageCount() {
      return this.messages?.length || 0
    },
  },
}
</script>

<template>
  <div class="container budget-theme">
    <aside class="sidebar">
      <div class="sidebar-head">
        <div class="sidebar-eyebrow">Module</div>
        <h3 class="sidebar-title">Budget</h3>
      </div>

      <button class="new-chat-btn" @click="openCreateModal">
        <span class="plus">+</span> New Chat
      </button>

      <div class="history-list">
        <h4 class="history-label">Chat history</h4>
        <div v-for="chat in conversations" :key="chat.id_conv" class="history-item"
          :class="{ active: chat.id_conv === activeId }" @click="handleSelectConversation(chat.id_conv)">
          <span class="chat-title">{{ chat.name }}</span>
          <div class="menu-container">
            <button class="menu-btn" @click.stop="toggleMenu(chat.id_conv)">⋮</button>
            <div v-if="openMenuId === chat.id_conv" class="dropdown-menu">
              <button @click.stop="openEditModal(chat)">✎ Rename</button>
            </div>
          </div>
        </div>
      </div>
    </aside>

    <main class="main-content">
      <header v-if="activeId" class="conv-header">
        <div class="conv-header-left">
          <div class="conv-icon">
            <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
              <path d="M12 2v20M4 8h16M4 16h16" stroke="currentColor" stroke-width="2" stroke-linecap="round"
                fill="none" />
            </svg>
          </div>
          <div class="conv-info">
            <h2 class="conv-title">{{ activeConvTitle || 'Untitled budget chat' }}</h2>
            <span class="conv-sub">
              <span class="dot-live"></span>
              Budget conversation · {{ messageCount }} message{{ messageCount === 1 ? '' : 's' }}
            </span>
          </div>
        </div>
        <div class="conv-header-right">
          <span class="conv-id">#{{ activeId }}</span>
        </div>
      </header>

      <div class="chat-window" ref="chatWindow">
        <div v-if="messages.length === 0 && !activeId" class="empty-state">
          <div class="empty-glow"></div>
          <h2>Budget Assistant</h2>
          <p>Pick a chat or start a new one to begin.</p>
        </div>
        <div v-if="messages.length === 0 && activeId" class="empty-state">
          <div class="empty-glow"></div>
          <h2>Empty conversation</h2>
          <p>Ask me anything about the budget.</p>
        </div>

        <div v-for="(msg, index) in messages" :key="msg.id_msg || index" class="message-group">
          <div class="row user-row">
            <div class="bubble user-bubble">
              <div class="bubble-body">{{ msg.content }}</div>
              <div class="bubble-meta">
                <span class="time">{{ formatTime(msg.sent_at || msg.created_at) }}</span>
              </div>
            </div>
            <div class="avatar user-avatar">YOU</div>
          </div>

          <div v-if="msg.response || msg.error" class="row ai-row">
            <div class="avatar ai-avatar">
              <span class="avatar-ring"></span>
              TAI
            </div>
            <div class="bubble ai-bubble">
              <div v-if="msg.response" class="bubble-body">{{ msg.response }}</div>
              <div v-if="msg.error" class="error-block">
                <span class="error-icon">⚠</span>
                <span>{{ msg.error }}</span>
              </div>
              <div class="bubble-meta">
                <span class="time">{{ formatTime(msg.created_at) }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <footer class="input-area">
        <form class="input-container" @submit.prevent="sendMessage">
          <input v-model="userInput" type="text" placeholder="Message AI about budget..." :disabled="!activeId" />
          <button type="submit" class="send-btn" :disabled="!userInput.trim()">
            <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
              <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"></path>
            </svg>
          </button>
        </form>
      </footer>
    </main>

    <NewChatModal v-if="showNewModal" @close="showNewModal = false" />
    <EditChatModal v-if="showEditModal" :chat="selectedChatForEdit" @close="showEditModal = false" />
  </div>
</template>

<style>
.budget-theme {
  --b-primary: #0d47a1;
  --b-accent: #1e88e5;
  --b-accent-2: #42a5f5;
  --b-grad-user: linear-gradient(135deg, #0d47a1 0%, #1e88e5 100%);
  --b-glow: 0 0 30px rgba(30, 136, 229, 0.25);
}

.budget-theme.container {
  display: flex;
  height: calc(100vh - var(--ta-topbar-h));
  width: 100%;
  background:
    radial-gradient(circle at 18% 0%, rgba(30, 136, 229, 0.2), transparent 45%),
    radial-gradient(circle at 85% 100%, rgba(13, 71, 161, 0.25), transparent 50%),
    linear-gradient(180deg, #eef3ff 0%, #d8e6f8 100%);
  position: relative;
  overflow: hidden;
}

.budget-theme .sidebar {
  width: 270px;
  background: rgba(255, 255, 255, 0.6);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  border-right: 1px solid rgba(30, 136, 229, 0.2);
  display: flex;
  flex-direction: column;
  padding: 18px;
  box-sizing: border-box;
  position: relative;
  z-index: 10;
}

.budget-theme .sidebar-head {
  margin-bottom: 18px;
}

.budget-theme .sidebar-eyebrow {
  font-size: 0.65rem;
  letter-spacing: 1.5px;
  color: #607d8b;
  text-transform: uppercase;
  margin-bottom: 4px;
}

.budget-theme .sidebar-title {
  margin: 0;
  font-size: 1.6rem;
  font-weight: 800;
  background: linear-gradient(90deg, #0d47a1, #1e88e5);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.budget-theme .new-chat-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: var(--b-grad-user);
  color: #fff;
  border: none;
  padding: 11px 14px;
  border-radius: 14px;
  cursor: pointer;
  font-weight: 600;
  font-size: 0.9rem;
  box-shadow: 0 6px 18px rgba(13, 71, 161, 0.25);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.budget-theme .new-chat-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 8px 22px rgba(13, 71, 161, 0.35), var(--b-glow);
}

.budget-theme .new-chat-btn .plus {
  font-size: 1.1rem;
  line-height: 1;
}

.budget-theme .history-label {
  font-size: 0.7rem;
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: #607d8b;
  margin: 22px 0 10px;
}

.budget-theme .history-list {
  flex: 1;
  overflow-y: auto;
}

.budget-theme .history-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  border-radius: 10px;
  font-size: 0.88rem;
  cursor: pointer;
  margin-bottom: 4px;
  color: #1c2b2a;
  transition: background 0.15s ease, color 0.15s ease;
  position: relative;
}

.budget-theme .history-item:hover {
  background: rgba(30, 136, 229, 0.08);
}

.budget-theme .history-item.active {
  background: var(--b-grad-user);
  color: #fff;
  box-shadow: 0 6px 16px rgba(13, 71, 161, 0.25);
}

.budget-theme .chat-title {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-right: 8px;
}

.budget-theme .menu-btn {
  background: transparent;
  border: none;
  color: inherit;
  opacity: 0.5;
  cursor: pointer;
  padding: 3px 6px;
  border-radius: 6px;
}

.budget-theme .history-item:hover .menu-btn,
.budget-theme .history-item.active .menu-btn {
  opacity: 1;
}

.budget-theme .menu-container {
  position: relative;
}

.budget-theme .dropdown-menu {
  position: absolute;
  right: 0;
  top: 100%;
  background: #fff;
  border: 1px solid rgba(30, 136, 229, 0.3);
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
  z-index: 99;
  min-width: 130px;
  padding: 4px;
}

.budget-theme .dropdown-menu button {
  width: 100%;
  text-align: left;
  background: transparent;
  border: none;
  padding: 8px 10px;
  cursor: pointer;
  border-radius: 6px;
  font-size: 0.85rem;
  color: #1c2b2a;
}

.budget-theme .dropdown-menu button:hover {
  background: rgba(30, 136, 229, 0.1);
  color: #1565c0;
}

.budget-theme .main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  position: relative;
}

.budget-theme .conv-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 6%;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.75), rgba(255, 255, 255, 0.35));
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border-bottom: 1px solid rgba(30, 136, 229, 0.18);
  box-shadow: 0 4px 20px rgba(13, 71, 161, 0.05);
  z-index: 2;
}

.budget-theme .conv-header-left {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
}

.budget-theme .conv-icon {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: var(--b-grad-user);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: 0 6px 16px rgba(13, 71, 161, 0.3);
}

.budget-theme .conv-icon svg {
  width: 20px;
  height: 20px;
}

.budget-theme .conv-title {
  margin: 0;
  font-size: 1.15rem;
  font-weight: 700;
  background: linear-gradient(90deg, #050d1c, #0d47a1, #1e88e5);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  max-width: 60vw;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.budget-theme .conv-sub {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 0.78rem;
  color: #607d8b;
  margin-top: 2px;
}

.budget-theme .dot-live {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #1e88e5;
  box-shadow: 0 0 8px #42a5f5;
  animation: b-pulse 1.8s ease-in-out infinite;
}

@keyframes b-pulse {

  0%,
  100% {
    opacity: 1;
    transform: scale(1);
  }

  50% {
    opacity: 0.5;
    transform: scale(1.4);
  }
}

.budget-theme .conv-id {
  font-size: 0.75rem;
  font-weight: 600;
  color: #0d47a1;
  background: rgba(30, 136, 229, 0.12);
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid rgba(30, 136, 229, 0.25);
}

.budget-theme .chat-window {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 24px 6%;
  display: flex;
  flex-direction: column;
  gap: 24px;
  scroll-behavior: smooth;
}

.budget-theme .empty-state {
  text-align: center;
  margin: auto;
  padding: 60px 20px;
  position: relative;
}

.budget-theme .empty-state h2 {
  font-size: 1.6rem;
  background: linear-gradient(90deg, #0d47a1, #1e88e5);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  margin-bottom: 6px;
}

.budget-theme .empty-state p {
  color: #607d8b;
}

.budget-theme .empty-glow {
  position: absolute;
  inset: -20px;
  background: radial-gradient(circle, rgba(30, 136, 229, 0.25), transparent 60%);
  filter: blur(40px);
  z-index: -1;
  animation: b-glow 4s ease-in-out infinite;
}

@keyframes b-glow {

  0%,
  100% {
    opacity: 0.5;
    transform: scale(1);
  }

  50% {
    opacity: 0.8;
    transform: scale(1.05);
  }
}

.budget-theme .message-group {
  display: flex;
  flex-direction: column;
  gap: 12px;
  animation: b-fade-up 0.35s ease-out;
}

@keyframes b-fade-up {
  from {
    opacity: 0;
    transform: translateY(8px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.budget-theme .row {
  display: flex;
  align-items: flex-end;
  gap: 10px;
}

.budget-theme .user-row {
  justify-content: flex-end;
}

.budget-theme .ai-row {
  justify-content: flex-start;
}

.budget-theme .avatar {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
  color: #fff;
  flex-shrink: 0;
  position: relative;
}

.budget-theme .user-avatar {
  background: linear-gradient(135deg, #455a64, #263238);
}

.budget-theme .ai-avatar {
  background: linear-gradient(135deg, #0d47a1, #1e88e5);
  box-shadow: var(--b-glow);
}

.budget-theme .avatar-ring {
  position: absolute;
  inset: -3px;
  border-radius: 50%;
  border: 1.5px solid rgba(66, 165, 245, 0.5);
  animation: b-ring 2.4s ease-out infinite;
}

@keyframes b-ring {
  0% {
    transform: scale(1);
    opacity: 0.8;
  }

  100% {
    transform: scale(1.4);
    opacity: 0;
  }
}

.budget-theme .bubble {
  max-width: 78%;
  padding: 14px 18px;
  border-radius: 18px;
  font-size: 0.95rem;
  line-height: 1.5;
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}

.budget-theme .user-bubble {
  background: var(--b-grad-user);
  color: #fff;
  border-bottom-right-radius: 4px;
  box-shadow: 0 6px 20px rgba(13, 71, 161, 0.25);
}

.budget-theme .ai-bubble {
  background: rgba(255, 255, 255, 0.85);
  color: #1c2b2a;
  border: 1px solid rgba(30, 136, 229, 0.2);
  border-bottom-left-radius: 4px;
  box-shadow: 0 8px 24px rgba(13, 71, 161, 0.08);
}

.budget-theme .bubble-body {
  white-space: pre-wrap;
  word-break: break-word;
}

.budget-theme .bubble-meta {
  margin-top: 8px;
  display: flex;
  justify-content: flex-end;
  font-size: 0.7rem;
  opacity: 0.65;
}

.budget-theme .user-bubble .bubble-meta {
  color: rgba(255, 255, 255, 0.85);
}

.budget-theme .error-block {
  margin-top: 8px;
  padding: 10px 14px;
  background: rgba(244, 67, 54, 0.08);
  border: 1px solid rgba(244, 67, 54, 0.25);
  border-radius: 10px;
  color: #c62828;
  font-size: 0.85rem;
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.budget-theme .input-area {
  padding: 16px 6% 22px;
  background: linear-gradient(180deg, transparent 0%, rgba(238, 247, 246, 0.9) 30%);
  backdrop-filter: blur(8px);
  z-index: 2;
}

.budget-theme .input-container {
  display: flex;
  gap: 10px;
  background: rgba(255, 255, 255, 0.9);
  padding: 8px;
  border-radius: 28px;
  border: 1px solid rgba(30, 136, 229, 0.25);
  box-shadow: 0 8px 32px rgba(13, 71, 161, 0.1);
}

.budget-theme .input-container input {
  flex: 1;
  border: none;
  outline: none;
  padding: 10px 16px;
  background: transparent;
  font-size: 0.95rem;
  color: #1c2b2a;
}

.budget-theme .input-container input::placeholder {
  color: #90a4ae;
}

.budget-theme .send-btn {
  background: var(--b-grad-user);
  border: none;
  width: 44px;
  height: 44px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 14px rgba(13, 71, 161, 0.3);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.budget-theme .send-btn:hover:not(:disabled) {
  transform: translateY(-1px) scale(1.04);
  box-shadow: 0 6px 20px rgba(13, 71, 161, 0.4);
}

.budget-theme .send-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.budget-theme .send-btn svg {
  width: 18px;
  height: 18px;
  fill: #fff;
}
</style>
