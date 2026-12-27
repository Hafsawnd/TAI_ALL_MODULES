<script>
import { mapActions, mapGetters } from 'vuex'
import * as XLSX from 'xlsx'

export default {
  name: 'ChatPreviewModal',
  props: {
    id_conv: { type: Number, required: true },
    convName: { type: String, default: 'Conversation Detail' },
  },
  data() {
    return {
      loading: true,
    }
  },
  computed: {
    ...mapGetters('message', { messages: 'getMessages' }),
    messageCount() {
      return this.messages?.length || 0
    },
  },
  methods: {
    ...mapActions('message', ['fetchMessages']),

    loadChatContent() {
      this.loading = true
      this.fetchMessages(this.id_conv)
        .then(() => {
          this.loading = false
          this.scrollToBottom()
        })
        .catch((err) => {
          console.error('Error loading chat:', err)
          this.loading = false
        })
    },
    scrollToBottom() {
      this.$nextTick(() => {
        const c = this.$el.querySelector('.preview-body')
        if (c) c.scrollTop = c.scrollHeight
      })
    },
    formatTime(iso) {
      if (!iso) return ''
      const d = new Date(iso)
      if (Number.isNaN(d.getTime())) return ''
      return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    },
    formatDate(iso) {
      if (!iso) return ''
      const d = new Date(iso)
      if (Number.isNaN(d.getTime())) return ''
      return d.toLocaleDateString([], { year: 'numeric', month: 'short', day: '2-digit' })
    },
    columnsFor(table) {
      if (!table?.rows?.length) return []
      return Object.keys(table.rows[0])
    },
    formatCell(value) {
      if (value === null || value === undefined) return ''
      if (typeof value === 'number') {
        return value.toLocaleString(undefined, { maximumFractionDigits: 2 })
      }
      if (typeof value === 'boolean') return value ? 'Yes' : 'No'
      return value
    },
    prettifyColumn(col) {
      return String(col).replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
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
      XLSX.writeFile(wb, `conv_${this.id_conv}_${stamp}.xlsx`)
    },
  },
  mounted() {
    this.loadChatContent()
  },
}
</script>

<template>
  <div class="preview-overlay" @click.self="$emit('close')">
    <div class="preview-modal">
      <div class="preview-glow"></div>

      <header class="preview-head">
        <div class="head-left">
          <div class="head-icon">
            <svg viewBox="0 0 24 24">
              <path d="M3 6h18M3 12h18M3 18h12" stroke="currentColor" stroke-width="2" stroke-linecap="round" fill="none"/>
            </svg>
          </div>
          <div class="head-info">
            <h3 class="head-title">{{ convName }}</h3>
            <span class="head-sub">
              <span class="dot-live"></span>
              Read-only preview · {{ messageCount }} message{{ messageCount === 1 ? '' : 's' }}
            </span>
          </div>
        </div>
        <div class="head-right">
          <span class="conv-id">#{{ id_conv }}</span>
          <button class="close-btn" @click="$emit('close')" aria-label="Close">×</button>
        </div>
      </header>

      <div class="preview-body" v-if="!loading">
        <div v-if="messages.length === 0" class="empty-state">
          <div class="empty-orb"></div>
          <h4>Empty conversation</h4>
          <p>This user hasn't sent any messages here yet.</p>
        </div>

        <div v-for="msg in messages" :key="msg.id_msg" class="message-group">
          <!-- USER -->
          <div class="row user-row">
            <div class="bubble user-bubble">
              <div class="bubble-body">{{ msg.content }}</div>
              <div class="bubble-meta">
                <span class="time">{{ formatTime(msg.sent_at || msg.created_at) }}</span>
              </div>
            </div>
            <div class="avatar user-avatar">U</div>
          </div>

          <!-- AI -->
          <div v-if="msg.response || (msg.tables && msg.tables.length) || msg.error" class="row ai-row">
            <div class="avatar ai-avatar">
              <span class="avatar-ring"></span>
              AI
            </div>
            <div class="bubble ai-bubble">
              <details
                v-if="Array.isArray(msg.tables) && msg.tables.length"
                class="tables-section"
              >
                <summary class="tables-toolbar">
                  <span class="tables-toggle-label">
                    <span class="chev">▸</span>
                    <span class="tables-count">
                      Show data details · {{ msg.tables.length }} table{{ msg.tables.length > 1 ? 's' : '' }}
                    </span>
                  </span>
                  <button
                    type="button"
                    class="dl-all-btn"
                    title="Download all tables as one Excel workbook"
                    @click.stop.prevent="downloadAllTables(msg)"
                  >
                    <svg viewBox="0 0 24 24">
                      <path d="M12 3v12m0 0l-4-4m4 4l4-4M5 21h14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                    Download all
                  </button>
                </summary>

                <div class="tables-wrap">
                  <details
                    v-for="(table, ti) in msg.tables"
                    :key="ti"
                    class="data-table"
                  >
                    <summary>
                      <span class="table-title">{{ table.title }}</span>
                      <span class="table-meta">
                        <span class="table-rowcount">{{ table.rows?.length || 0 }} rows</span>
                        <button
                          type="button"
                          class="dl-btn"
                          title="Download this table"
                          @click.stop.prevent="downloadTable(table)"
                        >
                          <svg viewBox="0 0 24 24">
                            <path d="M12 3v12m0 0l-4-4m4 4l4-4M5 21h14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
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
            </div>
          </div>
        </div>
      </div>

      <div class="preview-body loading-state" v-else>
        <div class="spinner"></div>
        <p>Loading conversation…</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.preview-overlay {
  position: fixed;
  inset: 0;
  background: rgba(5, 13, 28, 0.78);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000001;
  padding: 24px;
  animation: cp-fade 0.2s ease-out;
}
@keyframes cp-fade { from { opacity: 0; } to { opacity: 1; } }

.preview-modal {
  position: relative;
  width: 100%;
  max-width: 980px;
  height: 88vh;
  background:
    radial-gradient(circle at 20% 0%, rgba(66, 165, 245, 0.12), transparent 45%),
    radial-gradient(circle at 80% 100%, rgba(21, 101, 192, 0.12), transparent 50%),
    linear-gradient(180deg, #f3f8ff 0%, #e3eeff 100%);
  border: 1px solid rgba(66, 165, 245, 0.3);
  border-radius: 22px;
  box-shadow: 0 30px 80px rgba(0, 0, 0, 0.45), 0 0 0 1px rgba(0, 176, 255, 0.06);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  animation: cp-pop 0.25s cubic-bezier(0.16, 1, 0.3, 1);
}
@keyframes cp-pop {
  from { opacity: 0; transform: scale(0.97) translateY(8px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}
.preview-glow {
  position: absolute;
  top: -1px; left: 10%; right: 10%;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(0, 176, 255, 0.7), transparent);
}

/* Header */
.preview-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 16px 24px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.85), rgba(255, 255, 255, 0.4));
  backdrop-filter: blur(14px);
  border-bottom: 1px solid rgba(66, 165, 245, 0.2);
}
.head-left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
  flex: 1;
}
.head-icon {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  background: linear-gradient(135deg, #1565c0, #2196f3);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: 0 6px 16px rgba(21, 101, 192, 0.3);
  flex-shrink: 0;
}
.head-icon svg { width: 18px; height: 18px; }
.head-info {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.head-title {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
  background: linear-gradient(90deg, #0a1929, #1565c0, #2196f3);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.head-sub {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 0.75rem;
  color: #607d8b;
  margin-top: 2px;
}
.dot-live {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #2196f3;
  box-shadow: 0 0 8px #42a5f5;
  animation: cp-dot 1.8s ease-in-out infinite;
}
@keyframes cp-dot {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(1.4); }
}
.head-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}
.conv-id {
  font-family: 'Consolas', 'Menlo', monospace;
  font-size: 0.78rem;
  font-weight: 600;
  color: #1565c0;
  background: rgba(66, 165, 245, 0.12);
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid rgba(66, 165, 245, 0.25);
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
.preview-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 24px 6%;
  display: flex;
  flex-direction: column;
  gap: 28px;
}
.preview-body.loading-state {
  align-items: center;
  justify-content: center;
  color: #607d8b;
}

/* Messages — match live chat */
.message-group {
  display: flex;
  flex-direction: column;
  gap: 14px;
  animation: cp-fade-up 0.35s ease-out;
}
@keyframes cp-fade-up {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}
.row { display: flex; align-items: flex-end; gap: 10px; }
.user-row { justify-content: flex-end; }
.ai-row { justify-content: flex-start; }

.avatar {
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
.user-avatar { background: linear-gradient(135deg, #455a64, #263238); }
.ai-avatar {
  background: linear-gradient(135deg, #1565c0, #2196f3);
  box-shadow: 0 0 24px rgba(66, 165, 245, 0.35);
}
.avatar-ring {
  position: absolute;
  inset: -3px;
  border-radius: 50%;
  border: 1.5px solid rgba(66, 165, 245, 0.5);
  animation: cp-ring 2.4s ease-out infinite;
}
@keyframes cp-ring {
  0% { transform: scale(1); opacity: 0.8; }
  100% { transform: scale(1.4); opacity: 0; }
}

.bubble {
  max-width: 78%;
  padding: 14px 18px;
  border-radius: 18px;
  font-size: 0.95rem;
  line-height: 1.5;
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}
.user-bubble {
  background: linear-gradient(135deg, #1565c0 0%, #2196f3 100%);
  color: #fff;
  border-bottom-right-radius: 4px;
  box-shadow: 0 6px 20px rgba(21, 101, 192, 0.25);
}
.ai-bubble {
  background: rgba(255, 255, 255, 0.85);
  color: #1c2b2a;
  border: 1px solid rgba(66, 165, 245, 0.2);
  border-bottom-left-radius: 4px;
  box-shadow: 0 8px 24px rgba(21, 101, 192, 0.08);
}
.bubble-body {
  white-space: pre-wrap;
  word-break: break-word;
}
.bubble-meta {
  margin-top: 8px;
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  font-size: 0.7rem;
  opacity: 0.65;
}
.user-bubble .bubble-meta { color: rgba(255, 255, 255, 0.85); }

.response-body {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid rgba(66, 165, 245, 0.2);
  font-weight: 500;
  color: #1c2b2a;
}

/* Tables */
.tables-section {
  border: 1px solid rgba(66, 165, 245, 0.25);
  border-radius: 14px;
  background: rgba(243, 248, 255, 0.5);
  overflow: hidden;
}
.tables-section[open] { background: rgba(243, 248, 255, 0.75); }
.tables-toolbar {
  list-style: none;
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  user-select: none;
  transition: background 0.15s ease;
}
.tables-toolbar::-webkit-details-marker { display: none; }
.tables-toolbar:hover { background: rgba(66, 165, 245, 0.08); }
.tables-toggle-label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.chev {
  display: inline-block;
  color: #1565c0;
  font-size: 0.85rem;
  transition: transform 0.2s ease;
}
.tables-section[open] .chev { transform: rotate(90deg); }
.tables-count {
  font-size: 0.82rem;
  color: #1565c0;
  font-weight: 600;
}
.dl-all-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 0.78rem;
  font-weight: 600;
  color: #fff;
  background: linear-gradient(135deg, #1565c0, #2196f3);
  border: none;
  border-radius: 16px;
  cursor: pointer;
  box-shadow: 0 3px 10px rgba(21, 101, 192, 0.25);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.dl-all-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 5px 14px rgba(21, 101, 192, 0.35);
}
.dl-all-btn svg { width: 14px; height: 14px; }

.tables-wrap {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 10px 12px 12px;
  border-top: 1px solid rgba(66, 165, 245, 0.2);
}
.data-table {
  background: rgba(243, 248, 255, 0.6);
  border: 1px solid rgba(66, 165, 245, 0.25);
  border-radius: 12px;
  overflow: hidden;
}
.data-table summary {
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
.data-table summary::-webkit-details-marker { display: none; }
.data-table summary::before {
  content: '▸';
  margin-right: 8px;
  transition: transform 0.2s;
  display: inline-block;
}
.data-table[open] summary::before { transform: rotate(90deg); }
.table-meta {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.table-rowcount {
  font-size: 0.75rem;
  font-weight: 500;
  color: #607d8b;
  background: rgba(21, 101, 192, 0.08);
  padding: 2px 8px;
  border-radius: 10px;
}
.dl-btn {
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
  transition: background 0.15s ease, color 0.15s ease, transform 0.15s ease;
}
.dl-btn:hover { background: #1565c0; color: #fff; transform: scale(1.08); }
.dl-btn svg { width: 14px; height: 14px; }
.table-scroll {
  overflow-x: auto;
  max-height: 360px;
  overflow-y: auto;
}
.data-table table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
}
.data-table th {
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
.data-table td {
  padding: 7px 12px;
  border-top: 1px solid rgba(66, 165, 245, 0.15);
  color: #2c3e3d;
}
.data-table tbody tr:hover { background: rgba(66, 165, 245, 0.08); }

/* Error */
.error-block {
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
.error-icon { font-size: 1rem; line-height: 1; }

/* Loader / empty */
.spinner {
  width: 36px;
  height: 36px;
  border: 3px solid rgba(21, 101, 192, 0.15);
  border-top-color: #1565c0;
  border-radius: 50%;
  margin: 0 auto 12px;
  animation: cp-spin 0.9s linear infinite;
}
@keyframes cp-spin { to { transform: rotate(360deg); } }
.empty-state {
  margin: auto;
  text-align: center;
  padding: 40px 20px;
  color: #607d8b;
}
.empty-state h4 {
  margin: 12px 0 6px;
  font-size: 1.1rem;
  color: #0a1929;
}
.empty-state p { margin: 0; font-size: 0.88rem; }
.empty-orb {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(66, 165, 245, 0.25), transparent 70%);
  margin: 0 auto;
  animation: cp-pulse 2.5s ease-in-out infinite;
}
@keyframes cp-pulse {
  0%, 100% { transform: scale(1); opacity: 0.6; }
  50% { transform: scale(1.15); opacity: 1; }
}
</style>
