<script>
import logoTA from '@/assets/TAI_logo.svg'
import { mapActions, mapGetters, mapMutations } from 'vuex'
import * as XLSX from 'xlsx'

import NewChatModal from '@/components/NewChatModal.vue'
import EditChatModal from '@/components/EditChatModal.vue'

export default {
  name: 'CA_Component',

  components: {
    NewChatModal,
    EditChatModal,
  },

  data() {
    return {
      userInput: '',
      currentType: 'revenue',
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

    handleBack() {
      this.EMPTY_CONV_LIST()
      this.$router.go(-1)
    },

    handleLogout() {
      this.LogoutAction()
        .then(() => {
          localStorage.clear()
          this.$router.push('/login')
        })
        .catch((err) => console.error('Logout failed', err))
    },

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

    columnsFor(table) {
      if (!table?.rows?.length) return []
      return Object.keys(table.rows[0])
    },

    formatCell(value) {
      if (value === null || value === undefined) return ''
      if (typeof value === 'number') {
        return value.toLocaleString(undefined, {
          maximumFractionDigits: 2,
        })
      }
      if (typeof value === 'boolean') return value ? 'Yes' : 'No'
      return value
    },

    prettifyColumn(col) {
      return String(col)
        .replace(/_/g, ' ')
        .replace(/\b\w/g, (c) => c.toUpperCase())
    },

    safeSheetName(title, used) {
      let name = String(title || 'Sheet').replace(/[\\\/\?\*\[\]:]/g, '_').slice(0, 31)
      if (!name) name = 'Sheet'
      let candidate = name
      let i = 2
      while (used.has(candidate.toLowerCase())) {
        const suffix = ` (${i++})`
        candidate = name.slice(0, 31 - suffix.length) + suffix
      }
      used.add(candidate.toLowerCase())
      return candidate
    },

    tableToSheet(table) {
      const rows = Array.isArray(table?.rows) ? table.rows : []
      return XLSX.utils.json_to_sheet(rows)
    },

    downloadTable(table) {
      const wb = XLSX.utils.book_new()
      const ws = this.tableToSheet(table)
      const used = new Set()
      XLSX.utils.book_append_sheet(wb, ws, this.safeSheetName(table.title, used))
      const fname = (table.title || 'table').replace(/[^\w\-]+/g, '_') + '.xlsx'
      XLSX.writeFile(wb, fname)
    },

    downloadAllTables(msg) {
      if (!Array.isArray(msg?.tables) || !msg.tables.length) return
      const wb = XLSX.utils.book_new()
      const used = new Set()
      msg.tables.forEach((t) => {
        const ws = this.tableToSheet(t)
        XLSX.utils.book_append_sheet(wb, ws, this.safeSheetName(t.title, used))
      })
      const stamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19)
      XLSX.writeFile(wb, `analysis_${stamp}.xlsx`)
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
  <div class="container ca-theme">
    <aside class="sidebar">
      <div class="sidebar-head">
        <div class="sidebar-eyebrow">Module</div>
        <h3 class="sidebar-title">Chiffre d'Affaires</h3>
      </div>

      <button class="new-chat-btn" @click="openCreateModal">
        <span class="plus">+</span> New Analysis
      </button>

      <div class="history-list">
        <h4 class="history-label">Analysis history</h4>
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
              <path d="M3 6h18M3 12h18M3 18h12" stroke="currentColor" stroke-width="2" stroke-linecap="round"
                fill="none" />
            </svg>
          </div>
          <div class="conv-info">
            <h2 class="conv-title">{{ activeConvTitle || 'Untitled analysis' }}</h2>
            <span class="conv-sub">
              <span class="dot-live"></span>
              Revenue analysis · {{ messageCount }} message{{ messageCount === 1 ? '' : 's' }}
            </span>
          </div>
        </div>
        <div class="conv-header-right">
          <span class="conv-id">#{{ activeId }}</span>
        </div>
      </header>

      <div class="chat-window" ref="chatWindow">
        <div v-if="messages.length === 0" class="empty-state">
          <div class="empty-glow"></div>
          <h2>Revenue Analysis Assistant</h2>
          <p>Ask about revenue, trends, customers, activities, or forecasts.</p>
        </div>

        <div v-for="msg in messages" :key="msg.id_msg" class="message-group">
          <!-- USER BUBBLE -->
          <div class="row user-row">
            <div class="bubble user-bubble">
              <div class="bubble-body">{{ msg.content }}</div>
              <div class="bubble-meta">
                <span class="time">{{ formatTime(msg.sent_at) }}</span>
              </div>
            </div>
            <div class="avatar user-avatar">YOU</div>
          </div>

          <!-- ASSISTANT BUBBLE -->
          <div class="row ai-row">
            <div class="avatar ai-avatar">
              <span class="avatar-ring"></span>
              TAI
            </div>
            <div class="bubble ai-bubble" :class="{ pending: msg.pending }">
              <template v-if="msg.pending">
                <div class="thinking">
                  <span class="dot"></span>
                  <span class="dot"></span>
                  <span class="dot"></span>
                  <span class="thinking-label">Analyzing your data…</span>
                </div>
              </template>
              <template v-else>
                <details v-if="Array.isArray(msg.tables) && msg.tables.length" class="tables-section">
                  <summary class="tables-toolbar">
                    <span class="tables-toggle-label">
                      <span class="chev">▸</span>
                      <span class="tables-count">
                        Show data details · {{ msg.tables.length }} table{{ msg.tables.length > 1 ? 's' : '' }}
                      </span>
                    </span>
                    <button type="button" class="dl-all-btn" title="Download all tables as one Excel workbook"
                      @click.stop.prevent="downloadAllTables(msg)">
                      <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                        <path d="M12 3v12m0 0l-4-4m4 4l4-4M5 21h14" fill="none" stroke="currentColor" stroke-width="2"
                          stroke-linecap="round" stroke-linejoin="round" />
                      </svg>
                      Download all
                    </button>
                  </summary>

                  <div class="tables-wrap">
                    <details v-for="(table, ti) in msg.tables" :key="ti" class="data-table">
                      <summary>
                        <span class="table-title">{{ table.title }}</span>
                        <span class="table-meta">
                          <span class="table-count">{{ table.rows?.length || 0 }} rows</span>
                          <button type="button" class="dl-btn" title="Download this table"
                            @click.stop.prevent="downloadTable(table)">
                            <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                              <path d="M12 3v12m0 0l-4-4m4 4l4-4M5 21h14" fill="none" stroke="currentColor"
                                stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
                            </svg>
                          </button>
                        </span>
                      </summary>
                      <div class="table-scroll">
                        <table>
                          <thead>
                            <tr>
                              <th v-for="col in columnsFor(table)" :key="col">
                                {{ prettifyColumn(col) }}
                              </th>
                            </tr>
                          </thead>
                          <tbody>
                            <tr v-for="(row, ri) in table.rows" :key="ri">
                              <td v-for="col in columnsFor(table)" :key="col">
                                {{ formatCell(row[col]) }}
                              </td>
                            </tr>
                          </tbody>
                        </table>
                      </div>
                    </details>
                  </div>
                </details>

                <div v-if="msg.response" class="bubble-body response-body">{{ msg.response }}</div>

                <div v-if="msg.error" class="error-block">
                  <span class="error-icon">⚠</span>
                  <span>{{ msg.error }}</span>
                </div>

                <div class="bubble-meta">
                  <span class="time">{{ formatTime(msg.created_at) }}</span>
                </div>
              </template>
            </div>
          </div>
        </div>
      </div>

      <footer class="input-area">
        <form class="input-container" @submit.prevent="sendMessage">
          <input v-model="userInput" type="text" placeholder="Ask about revenue, trends, or forecasts..."
            :disabled="!activeId" />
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
.ca-theme.container {
  display: flex;
  height: calc(100vh - var(--ta-topbar-h));
  width: 100%;
}

.ca-theme .sidebar {
  width: 270px;
  background: rgba(255, 255, 255, 0.6);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  border-right: 1px solid rgba(66, 165, 245, 0.2);
  display: flex;
  flex-direction: column;
  padding: 18px;
  box-sizing: border-box;
  position: relative;
  z-index: 10;
}

.ca-theme .sidebar-head {
  margin-bottom: 18px;
}

.ca-theme .sidebar-eyebrow {
  font-size: 0.65rem;
  letter-spacing: 1.5px;
  color: #607d8b;
  text-transform: uppercase;
  margin-bottom: 4px;
}

.ca-theme .sidebar-title {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 800;
  background: linear-gradient(90deg, #0a1929, #1565c0, #2196f3);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.ca-theme .new-chat-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: linear-gradient(135deg, #1565c0, #2196f3);
  color: #fff;
  border: none;
  padding: 11px 14px;
  border-radius: 14px;
  cursor: pointer;
  font-weight: 600;
  font-size: 0.9rem;
  box-shadow: 0 6px 18px rgba(21, 101, 192, 0.25);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.ca-theme .new-chat-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 8px 22px rgba(21, 101, 192, 0.35), 0 0 24px rgba(66, 165, 245, 0.35);
}

.ca-theme .new-chat-btn .plus {
  font-size: 1.1rem;
  line-height: 1;
}

.ca-theme .history-label {
  font-size: 0.7rem;
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: #607d8b;
  margin: 22px 0 10px;
}

.ca-theme .history-list {
  flex: 1;
  overflow-y: auto;
}

.ca-theme .history-item {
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

.ca-theme .history-item:hover {
  background: rgba(66, 165, 245, 0.1);
}

.ca-theme .history-item.active {
  background: linear-gradient(135deg, #1565c0, #2196f3);
  color: #fff;
  box-shadow: 0 6px 16px rgba(21, 101, 192, 0.25);
}

.ca-theme .chat-title {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-right: 8px;
}

.ca-theme .menu-btn {
  background: transparent;
  border: none;
  color: inherit;
  opacity: 0.5;
  cursor: pointer;
  padding: 3px 6px;
  border-radius: 6px;
}

.ca-theme .history-item:hover .menu-btn,
.ca-theme .history-item.active .menu-btn {
  opacity: 1;
}

.ca-theme .menu-container {
  position: relative;
}

.ca-theme .dropdown-menu {
  position: absolute;
  right: 0;
  top: 100%;
  background: #fff;
  border: 1px solid rgba(66, 165, 245, 0.3);
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
  z-index: 99;
  min-width: 130px;
  padding: 4px;
}

.ca-theme .dropdown-menu button {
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

.ca-theme .dropdown-menu button:hover {
  background: rgba(66, 165, 245, 0.1);
  color: #1565c0;
}

.ca-theme {
  --btn_1: #1565c0;
  --accent: #42a5f5;
  --accent-2: #2196f3;
  --bubble-user: linear-gradient(135deg, #1565c0 0%, #2196f3 100%);
  --bubble-ai: rgba(255, 255, 255, 0.85);
  --link-color: #1976d2;
  --ai-glow: 0 0 30px rgba(66, 165, 245, 0.25);
  --bg-grad: radial-gradient(circle at 20% 0%, rgba(66, 165, 245, 0.18), transparent 45%),
    radial-gradient(circle at 80% 100%, rgba(21, 101, 192, 0.22), transparent 50%),
    linear-gradient(180deg, #f3f8ff 0%, #e3eeff 100%);
}

.ca-theme .main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
}

.ca-theme .conv-header {
  position: relative;
  z-index: 2;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 16px 6%;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.75), rgba(255, 255, 255, 0.35));
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border-bottom: 1px solid rgba(66, 165, 245, 0.2);
  box-shadow: 0 4px 20px rgba(21, 101, 192, 0.05);
}

.ca-theme .conv-header-left {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
}

.ca-theme .conv-icon {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: linear-gradient(135deg, #1565c0, #42a5f5);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: 0 6px 16px rgba(21, 101, 192, 0.3);
  flex-shrink: 0;
}

.ca-theme .conv-icon svg {
  width: 20px;
  height: 20px;
}

.ca-theme .conv-info {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.ca-theme .conv-title {
  margin: 0;
  font-size: 1.15rem;
  font-weight: 700;
  background: linear-gradient(90deg, #0a1929, #1565c0, #2196f3);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 60vw;
}

.ca-theme .conv-sub {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 0.78rem;
  color: #607d8b;
  margin-top: 2px;
}

.ca-theme .dot-live {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #2196f3;
  box-shadow: 0 0 8px #42a5f5;
  animation: dot-pulse 1.8s ease-in-out infinite;
}

@keyframes dot-pulse {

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

.ca-theme .conv-id {
  font-size: 0.75rem;
  font-weight: 600;
  color: #1565c0;
  background: rgba(66, 165, 245, 0.12);
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid rgba(66, 165, 245, 0.25);
}

.ca-theme .main-content {
  background: var(--bg-grad);
  position: relative;
  overflow: hidden;
}

.ca-theme .main-content::before {
  content: '';
  position: absolute;
  inset: -50%;
  background:
    radial-gradient(circle at 30% 40%, rgba(66, 165, 245, 0.08), transparent 30%),
    radial-gradient(circle at 70% 60%, rgba(21, 101, 192, 0.06), transparent 30%);
  animation: drift 24s ease-in-out infinite;
  pointer-events: none;
  z-index: 0;
}

@keyframes drift {

  0%,
  100% {
    transform: translate(0, 0) rotate(0deg);
  }

  50% {
    transform: translate(2%, -2%) rotate(3deg);
  }
}

.ca-theme .chat-window {
  position: relative;
  z-index: 1;
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 24px 6%;
  display: flex;
  flex-direction: column;
  gap: 28px;
  scroll-behavior: smooth;
}

.ca-theme .empty-state {
  text-align: center;
  margin: auto;
  padding: 60px 20px;
  position: relative;
}

.ca-theme .empty-state h2 {
  font-size: 1.8rem;
  background: linear-gradient(90deg, #1565c0, #42a5f5);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  margin-bottom: 8px;
}

.ca-theme .empty-state p {
  color: #607d8b;
}

.ca-theme .empty-glow {
  position: absolute;
  inset: -20px;
  background: radial-gradient(circle, rgba(66, 165, 245, 0.25), transparent 60%);
  filter: blur(40px);
  z-index: -1;
  animation: pulse-glow 4s ease-in-out infinite;
}

@keyframes pulse-glow {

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

.ca-theme .message-group {
  display: flex;
  flex-direction: column;
  gap: 14px;
  animation: fade-up 0.35s ease-out;
}

@keyframes fade-up {
  from {
    opacity: 0;
    transform: translateY(8px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.ca-theme .row {
  display: flex;
  align-items: flex-end;
  gap: 10px;
}

.ca-theme .user-row {
  justify-content: flex-end;
}

.ca-theme .ai-row {
  justify-content: flex-start;
}

.ca-theme .avatar {
  flex-shrink: 0;
  width: 38px;
  height: 38px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.5px;
  color: #fff;
  position: relative;
}

.ca-theme .user-avatar {
  background: linear-gradient(135deg, #455a64, #263238);
}

.ca-theme .ai-avatar {
  background: linear-gradient(135deg, #1565c0, #42a5f5);
  box-shadow: var(--ai-glow);
}

.ca-theme .avatar-ring {
  position: absolute;
  inset: -3px;
  border-radius: 50%;
  border: 1.5px solid rgba(66, 165, 245, 0.5);
  animation: ring-pulse 2.4s ease-out infinite;
}

@keyframes ring-pulse {
  0% {
    transform: scale(1);
    opacity: 0.8;
  }

  100% {
    transform: scale(1.4);
    opacity: 0;
  }
}

.ca-theme .bubble {
  max-width: 78%;
  padding: 14px 18px;
  border-radius: 18px;
  font-size: 0.95rem;
  line-height: 1.5;
  position: relative;
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.ca-theme .user-bubble {
  background: var(--bubble-user);
  color: #fff;
  border-bottom-right-radius: 4px;
  box-shadow: 0 6px 20px rgba(21, 101, 192, 0.25);
}

.ca-theme .ai-bubble {
  background: var(--bubble-ai);
  color: #1c2b2a;
  border: 1px solid rgba(66, 165, 245, 0.2);
  border-bottom-left-radius: 4px;
  box-shadow: 0 8px 24px rgba(21, 101, 192, 0.08);
}

.ca-theme .ai-bubble.pending {
  background: linear-gradient(120deg,
      rgba(255, 255, 255, 0.85) 0%,
      rgba(224, 247, 244, 0.85) 50%,
      rgba(255, 255, 255, 0.85) 100%);
  background-size: 200% 100%;
  animation: shimmer 2.2s linear infinite;
}

@keyframes shimmer {
  0% {
    background-position: 200% 0;
  }

  100% {
    background-position: -200% 0;
  }
}

.ca-theme .bubble-body {
  white-space: pre-wrap;
  word-break: break-word;
}

.ca-theme .bubble-meta {
  margin-top: 8px;
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  font-size: 0.7rem;
  opacity: 0.65;
}

.ca-theme .user-bubble .bubble-meta {
  color: rgba(255, 255, 255, 0.85);
}

.ca-theme .thinking {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 0;
}

.ca-theme .thinking .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: linear-gradient(135deg, #1565c0, #42a5f5);
  animation: thinking-bounce 1.2s ease-in-out infinite;
  box-shadow: 0 0 8px rgba(66, 165, 245, 0.6);
}

.ca-theme .thinking .dot:nth-child(2) {
  animation-delay: 0.15s;
}

.ca-theme .thinking .dot:nth-child(3) {
  animation-delay: 0.3s;
}

.ca-theme .thinking-label {
  margin-left: 6px;
  font-size: 0.85rem;
  color: #1565c0;
  font-weight: 500;
  background: linear-gradient(90deg, #1565c0, #42a5f5, #1565c0);
  background-size: 200% auto;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: text-shine 2.5s linear infinite;
}

@keyframes thinking-bounce {

  0%,
  80%,
  100% {
    transform: translateY(0);
    opacity: 0.4;
  }

  40% {
    transform: translateY(-6px);
    opacity: 1;
  }
}

@keyframes text-shine {
  0% {
    background-position: 0% center;
  }

  100% {
    background-position: 200% center;
  }
}

.ca-theme .tables-section {
  border: 1px solid rgba(66, 165, 245, 0.25);
  border-radius: 14px;
  background: rgba(244, 252, 251, 0.5);
  overflow: hidden;
}

.ca-theme .tables-section[open] {
  background: rgba(244, 252, 251, 0.75);
}

.ca-theme .tables-wrap {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 10px 12px 12px;
  border-top: 1px solid rgba(66, 165, 245, 0.2);
}

.ca-theme .tables-toolbar {
  list-style: none;
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  user-select: none;
  transition: background 0.15s ease;
}

.ca-theme .tables-toolbar::-webkit-details-marker {
  display: none;
}

.ca-theme .tables-toolbar:hover {
  background: rgba(66, 165, 245, 0.08);
}

.ca-theme .tables-toggle-label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.ca-theme .chev {
  display: inline-block;
  color: #1565c0;
  font-size: 0.85rem;
  transition: transform 0.2s ease;
}

.ca-theme .tables-section[open] .chev {
  transform: rotate(90deg);
}

.ca-theme .tables-count {
  font-size: 0.82rem;
  color: #1565c0;
  font-weight: 600;
}

.ca-theme .dl-all-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 0.78rem;
  font-weight: 600;
  color: #fff;
  background: linear-gradient(135deg, #1565c0, #42a5f5);
  border: none;
  border-radius: 16px;
  cursor: pointer;
  box-shadow: 0 3px 10px rgba(21, 101, 192, 0.25);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.ca-theme .dl-all-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 5px 14px rgba(21, 101, 192, 0.35);
}

.ca-theme .dl-all-btn svg {
  width: 14px;
  height: 14px;
}

.ca-theme .table-meta {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.ca-theme .dl-btn {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  border: 1px solid rgba(66, 165, 245, 0.35);
  background: rgba(255, 255, 255, 0.6);
  color: #1565c0;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: background 0.15s ease, transform 0.15s ease;
}

.ca-theme .dl-btn:hover {
  background: #1565c0;
  color: #fff;
  transform: scale(1.08);
}

.ca-theme .dl-btn svg {
  width: 14px;
  height: 14px;
}

.ca-theme .response-body {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid rgba(66, 165, 245, 0.2);
  font-weight: 500;
  color: #1c2b2a;
}

.ca-theme .data-table {
  background: rgba(244, 252, 251, 0.6);
  border: 1px solid rgba(66, 165, 245, 0.25);
  border-radius: 12px;
  overflow: hidden;
}

.ca-theme .data-table summary {
  list-style: none;
  cursor: pointer;
  padding: 10px 14px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  color: #1565c0;
  user-select: none;
  background: linear-gradient(90deg, rgba(66, 165, 245, 0.1), transparent);
}

.ca-theme .data-table summary::-webkit-details-marker {
  display: none;
}

.ca-theme .data-table summary::before {
  content: '▸';
  margin-right: 8px;
  transition: transform 0.2s;
  display: inline-block;
}

.ca-theme .data-table[open] summary::before {
  transform: rotate(90deg);
}

.ca-theme .table-count {
  font-size: 0.75rem;
  font-weight: 500;
  color: #607d8b;
  background: rgba(21, 101, 192, 0.08);
  padding: 2px 8px;
  border-radius: 10px;
}

.ca-theme .table-scroll {
  overflow-x: auto;
  max-height: 360px;
  overflow-y: auto;
}

.ca-theme .data-table table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
}

.ca-theme .data-table th {
  position: sticky;
  top: 0;
  background: #1565c0;
  color: #fff;
  text-align: left;
  padding: 8px 12px;
  font-weight: 600;
  font-size: 0.78rem;
  letter-spacing: 0.3px;
}

.ca-theme .data-table td {
  padding: 7px 12px;
  border-top: 1px solid rgba(66, 165, 245, 0.15);
  color: #2c3e3d;
}

.ca-theme .data-table tbody tr:hover {
  background: rgba(66, 165, 245, 0.08);
}

.ca-theme .error-block {
  margin-top: 12px;
  padding: 10px 14px;
  background: rgba(244, 67, 54, 0.08);
  border: 1px solid rgba(244, 67, 54, 0.25);
  border-radius: 10px;
  color: #c62828;
  font-size: 0.85rem;
  display: flex;
  gap: 10px;
  align-items: flex-start;
  white-space: pre-wrap;
}

.ca-theme .error-icon {
  font-size: 1rem;
  line-height: 1;
}

.ca-theme .input-area {
  position: relative;
  z-index: 1;
  padding: 16px 6% 22px;
  background: linear-gradient(180deg, transparent 0%, rgba(243, 251, 250, 0.9) 30%);
  backdrop-filter: blur(8px);
}

.ca-theme .input-container {
  display: flex;
  gap: 10px;
  background: rgba(255, 255, 255, 0.85);
  padding: 8px;
  border-radius: 28px;
  border: 1px solid rgba(66, 165, 245, 0.25);
  box-shadow: 0 8px 32px rgba(21, 101, 192, 0.1);
}

.ca-theme .input-container input {
  flex: 1;
  border: none;
  outline: none;
  padding: 10px 16px;
  background: transparent;
  font-size: 0.95rem;
  color: #1c2b2a;
}

.ca-theme .input-container input::placeholder {
  color: #90a4ae;
}

.ca-theme .input-container input:disabled {
  opacity: 0.5;
}

.ca-theme .new-chat-btn {
  background: var(--btn_1);
}

.ca-theme .send-btn {
  background: linear-gradient(135deg, #1565c0, #42a5f5);
  border: none;
  width: 44px;
  height: 44px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 14px rgba(21, 101, 192, 0.3);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.ca-theme .send-btn:hover:not(:disabled) {
  transform: translateY(-1px) scale(1.04);
  box-shadow: 0 6px 20px rgba(21, 101, 192, 0.4);
}

.ca-theme .send-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.ca-theme .send-btn svg {
  width: 18px;
  height: 18px;
  fill: #fff;
}

.ca-theme .history-item.active {
  background: var(--btn_1);
  border-left: 3px solid var(--accent);
}

.ca-theme .history-item:hover .menu-btn {
  background: var(--btn_1);
}

.ca-theme .top_h_item p {
  color: var(--link-color);
  font-weight: bold;
}

.ca-theme .back-btn {
  color: var(--link-color);
}

.ca-theme .dropdown-menu {
  border-color: var(--btn_1);
}
</style>
