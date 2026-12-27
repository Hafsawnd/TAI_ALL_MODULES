<script>
import { mapActions } from 'vuex'
import ChatPreviewModal from './ChatPreviewModal.vue'
import DeleteModal from '@/components/DeleteModal.vue'
import EditChatModal from '@/components/EditChatModal.vue'

export default {
  name: 'HistoryModal',
  components: { ChatPreviewModal, DeleteModal, EditChatModal },
  props: {
    user: Object,
    type: String,
  },
  data() {
    return {
      searchQuery: '',
      historyData: [],
      loading: true,
      showPreview: false,
      selectedConvId: null,
      selectedConvName: '',
      showDeleteModal: false,
      selectedIdForDelete: null,
      showRenameModal: false,
      chatToRename: null,
    }
  },
  computed: {
    title() {
      const titles = {
        budget: 'Budget Conversations',
        revenue: 'Revenue Conversations',
      }
      return titles[this.type] || 'Conversation History'
    },
    accent() {
      return this.type === 'budget' ? 'navy' : 'teal'
    },
    filteredLogs() {
      if (!this.searchQuery) return this.historyData
      const q = this.searchQuery.toLowerCase()
      return this.historyData.filter((item) => {
        const id = item.id_conv ? item.id_conv.toString() : ''
        const name = item.name || ''
        const date = item.created_at || ''
        return `${id} ${name} ${date}`.toLowerCase().includes(q)
      })
    },
  },
  methods: {
    ...mapActions('conversation', ['fetchConversationsById', 'deleteChat']),

    inspectChat(item) {
      this.selectedConvId = item.id_conv
      this.selectedConvName = item.name || 'Untitled Conversation'
      this.showPreview = true
    },

    deleteConversation(item) {
      this.selectedIdForDelete = item.id_conv
      this.showDeleteModal = true
    },

    openRename(item) {
      this.chatToRename = { id_conv: item.id_conv, name: item.name }
      this.showRenameModal = true
    },
    handleRenameClose() {
      this.showRenameModal = false
      const id = this.chatToRename?.id_conv
      this.chatToRename = null
      if (id) this.fetchHistory()
    },

    handlePostDelete() {
      if (this.selectedIdForDelete) {
        this.historyData = this.historyData.filter(
          (item) => item.id_conv != this.selectedIdForDelete,
        )
      }
      this.showDeleteModal = false
      this.selectedIdForDelete = null
    },

    fetchHistory() {
      this.loading = true
      const payload = { id_user: this.user.id_user, type: this.type }
      this.fetchConversationsById(payload)
        .then((res) => {
          this.historyData = res.conversations || res.data || (Array.isArray(res) ? res : [])
          this.loading = false
        })
        .catch((err) => {
          console.error('Failed to fetch history:', err)
          this.loading = false
        })
    },

    formatDate(iso) {
      if (!iso) return ''
      const d = new Date(iso)
      if (Number.isNaN(d.getTime())) return ''
      return d.toLocaleString([], {
        year: 'numeric', month: 'short', day: '2-digit',
        hour: '2-digit', minute: '2-digit',
      })
    },
  },
  mounted() {
    this.fetchHistory()
  },
}
</script>

<template>
  <div class="hist-overlay" @click.self="$emit('close')">
    <div class="hist-modal" :class="'accent-' + accent">
      <div class="hist-glow"></div>

      <header class="hist-head">
        <div class="head-left">
          <div class="head-icon">
            <svg v-if="type === 'budget'" viewBox="0 0 24 24">
              <path d="M12 2v20M4 8h16M4 16h16" stroke="currentColor" stroke-width="2" stroke-linecap="round" fill="none"/>
            </svg>
            <svg v-else viewBox="0 0 24 24">
              <path d="M3 6h18M3 12h18M3 18h12" stroke="currentColor" stroke-width="2" stroke-linecap="round" fill="none"/>
            </svg>
          </div>
          <div>
            <h3>{{ title }}</h3>
            <p class="subtitle">
              {{ user.firstname }} {{ user.lastname }}
              <span class="uhandle">@{{ user.username }}</span>
              <span class="uid">#{{ user.id_user }}</span>
            </p>
          </div>
        </div>
        <div class="head-right">
          <div class="search-field">
            <svg viewBox="0 0 24 24" class="search-icon">
              <circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="2"/>
              <path d="M21 21l-4.3-4.3" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
            <input
              v-model="searchQuery"
              type="text"
              placeholder="Search by ID, name or date…"
            />
          </div>
          <button class="close-btn" @click="$emit('close')" aria-label="Close">×</button>
        </div>
      </header>

      <div class="hist-body">
        <div v-if="loading" class="loader">
          <div class="spinner"></div>
          <p>Loading conversations…</p>
        </div>

        <ul v-else-if="filteredLogs.length > 0" class="conv-list">
          <li
            v-for="item in filteredLogs"
            :key="item.id_conv"
            class="conv-item"
            @click="inspectChat(item)"
          >
            <div class="conv-tag">#{{ item.id_conv }}</div>
            <div class="conv-info">
              <span class="conv-name">{{ item.name || 'Untitled conversation' }}</span>
              <span class="conv-date">{{ formatDate(item.created_at) }}</span>
            </div>
            <div class="conv-actions">
              <button class="view-btn" @click.stop="inspectChat(item)">
                <svg viewBox="0 0 24 24">
                  <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" fill="none" stroke="currentColor" stroke-width="2"/>
                  <circle cx="12" cy="12" r="3" fill="none" stroke="currentColor" stroke-width="2"/>
                </svg>
                View
              </button>
              <button class="icon-action" @click.stop="openRename(item)" aria-label="Rename" title="Rename">
                <svg viewBox="0 0 24 24">
                  <path d="M12 20h9M16.5 3.5a2.121 2.121 0 113 3L7 19l-4 1 1-4 12.5-12.5z" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
              </button>
              <button class="del-btn" @click.stop="deleteConversation(item)" aria-label="Delete" title="Delete">
                <svg viewBox="0 0 24 24">
                  <path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2M6 6l1 14a2 2 0 002 2h6a2 2 0 002-2l1-14" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
              </button>
            </div>
          </li>
        </ul>

        <div v-else class="no-data">
          <div class="empty-orb"></div>
          <p>No conversations found{{ searchQuery ? ' matching your search' : '' }}.</p>
        </div>
      </div>
    </div>

    <teleport to="body">
      <ChatPreviewModal
        v-if="showPreview"
        :id_conv="selectedConvId"
        :convName="selectedConvName"
        @close="showPreview = false"
      />
      <DeleteModal
        v-if="showDeleteModal"
        :chatId="selectedIdForDelete"
        @close="handlePostDelete"
      />
      <EditChatModal
        v-if="showRenameModal && chatToRename"
        :chat="chatToRename"
        @close="handleRenameClose"
      />
    </teleport>
  </div>
</template>

<style scoped>
.hist-overlay {
  position: fixed;
  inset: 0;
  background: rgba(5, 13, 28, 0.7);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 24px;
  animation: hist-fade 0.2s ease-out;
}
@keyframes hist-fade { from { opacity: 0; } to { opacity: 1; } }

.hist-modal {
  position: relative;
  width: 100%;
  max-width: 900px;
  max-height: 85vh;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.96), rgba(243, 248, 255, 0.96));
  border: 1px solid rgba(66, 165, 245, 0.3);
  border-radius: 22px;
  box-shadow: 0 30px 80px rgba(0, 0, 0, 0.4), 0 0 0 1px rgba(0, 176, 255, 0.06);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  animation: hist-pop 0.25s cubic-bezier(0.16, 1, 0.3, 1);
}
@keyframes hist-pop {
  from { opacity: 0; transform: scale(0.97) translateY(8px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}
.hist-glow {
  position: absolute;
  top: -1px; left: 10%; right: 10%;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(0, 176, 255, 0.7), transparent);
}

/* Header */
.hist-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 18px;
  padding: 20px 26px;
  border-bottom: 1px solid rgba(66, 165, 245, 0.18);
  background: linear-gradient(180deg, rgba(227, 238, 255, 0.5), transparent);
}
.head-left {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
}
.head-icon {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  flex-shrink: 0;
}
.accent-teal .head-icon { background: linear-gradient(135deg, #1565c0, #2196f3); box-shadow: 0 6px 16px rgba(21, 101, 192, 0.3); }
.accent-navy .head-icon { background: linear-gradient(135deg, #0d47a1, #1565c0); box-shadow: 0 6px 16px rgba(13, 71, 161, 0.3); }
.head-icon svg { width: 20px; height: 20px; }
.hist-head h3 {
  margin: 0;
  font-size: 1.15rem;
  font-weight: 700;
  background: linear-gradient(90deg, #0a1929, #1565c0);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.subtitle {
  margin: 2px 0 0;
  font-size: 0.82rem;
  color: #607d8b;
  display: flex;
  gap: 8px;
  align-items: center;
}
.uhandle { color: #90a4ae; }
.uid {
  font-family: 'Consolas', 'Menlo', monospace;
  font-size: 0.75rem;
  background: rgba(66, 165, 245, 0.12);
  color: #1565c0;
  padding: 1px 8px;
  border-radius: 999px;
}
.head-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

.search-field {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 12px;
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid rgba(66, 165, 245, 0.25);
  border-radius: 999px;
  width: 260px;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
.search-field:focus-within {
  border-color: rgba(0, 176, 255, 0.6);
  box-shadow: 0 0 0 4px rgba(0, 176, 255, 0.1);
}
.search-icon { width: 14px; height: 14px; color: #1565c0; }
.search-field input {
  flex: 1;
  border: none;
  outline: none;
  padding: 8px 0;
  background: transparent;
  font-size: 0.85rem;
  color: #1c2b2a;
}
.close-btn {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  border: 1px solid rgba(66, 165, 245, 0.25);
  background: rgba(255, 255, 255, 0.7);
  color: #607d8b;
  font-size: 1.4rem;
  line-height: 1;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease, transform 0.15s ease;
}
.close-btn:hover {
  background: #1565c0;
  color: #fff;
  transform: rotate(90deg);
}

/* Body */
.hist-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 14px 22px 22px;
}

.conv-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.conv-item {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 12px 14px;
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid rgba(66, 165, 245, 0.18);
  border-radius: 14px;
  cursor: pointer;
  transition: transform 0.15s ease, border-color 0.15s ease, background 0.15s ease, box-shadow 0.15s ease;
}
.conv-item:hover {
  transform: translateX(2px);
  border-color: rgba(0, 176, 255, 0.5);
  background: rgba(255, 255, 255, 0.95);
  box-shadow: 0 8px 22px rgba(21, 101, 192, 0.1);
}
.conv-tag {
  font-family: 'Consolas', 'Menlo', monospace;
  font-size: 0.78rem;
  font-weight: 600;
  color: #1565c0;
  background: rgba(66, 165, 245, 0.12);
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid rgba(66, 165, 245, 0.2);
  flex-shrink: 0;
}
.conv-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.conv-name {
  font-weight: 600;
  color: #0a1929;
  font-size: 0.95rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.conv-date {
  font-size: 0.75rem;
  color: #90a4ae;
  margin-top: 2px;
}
.conv-actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}
.view-btn, .del-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border: none;
  border-radius: 999px;
  cursor: pointer;
  font-size: 0.78rem;
  font-weight: 600;
  padding: 7px 12px;
  transition: transform 0.12s ease, filter 0.12s ease;
}
.view-btn {
  background: linear-gradient(135deg, #1565c0, #2196f3);
  color: #fff;
  box-shadow: 0 4px 12px rgba(21, 101, 192, 0.3);
}
.view-btn:hover { transform: translateY(-1px); filter: brightness(1.08); }
.view-btn svg { width: 14px; height: 14px; }
.del-btn {
  background: rgba(244, 67, 54, 0.1);
  color: #c62828;
  width: 32px;
  padding: 7px;
  justify-content: center;
}
.del-btn:hover { background: rgba(244, 67, 54, 0.2); }
.del-btn svg { width: 14px; height: 14px; }

.icon-action {
  background: rgba(66, 165, 245, 0.1);
  color: #1565c0;
  width: 32px;
  padding: 7px;
  border: none;
  border-radius: 999px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: background 0.12s ease, transform 0.12s ease;
}
.icon-action:hover { background: rgba(66, 165, 245, 0.22); transform: scale(1.05); }
.icon-action svg { width: 14px; height: 14px; }

/* Loader / empty */
.loader, .no-data {
  text-align: center;
  padding: 50px 20px;
  color: #90a4ae;
}
.spinner {
  width: 32px;
  height: 32px;
  border: 3px solid rgba(21, 101, 192, 0.15);
  border-top-color: #1565c0;
  border-radius: 50%;
  margin: 0 auto 12px;
  animation: hist-spin 0.9s linear infinite;
}
@keyframes hist-spin { to { transform: rotate(360deg); } }
.empty-orb {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(66, 165, 245, 0.25), transparent 70%);
  margin: 0 auto 12px;
  animation: hist-pulse 2.5s ease-in-out infinite;
}
@keyframes hist-pulse {
  0%, 100% { transform: scale(1); opacity: 0.6; }
  50% { transform: scale(1.15); opacity: 1; }
}
</style>
