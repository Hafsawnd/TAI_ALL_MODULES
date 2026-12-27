<script>
import { mapActions, mapGetters, mapState } from 'vuex'
import HistoryModal from '@/components/management/HistoryModal.vue'
import InvoiceHistoryModal from '@/components/management/InvoiceHistoryModal.vue'
import UserModal from '@/components/management/UserModal.vue'

export default {
  name: 'Management_Component',
  components: {
    HistoryModal,
    InvoiceHistoryModal,
    UserModal,
  },

  data() {
    return {
      searchQuery: '',
      roles: ['admin', 'finance', 'invoice'],
      showHistoryModal: false,
      selectedUserForHistory: null,
      selectedHistoryType: '',
      showInvoiceHistory: false,
      selectedUser: null,
      showUserModal: false,
      userModalMode: 'create',
      userToEdit: null,
      showDeleteConfirm: false,
      userToDelete: null,
      deleting: false,
    }
  },

  methods: {
    ...mapActions('user', ['UsersList', 'UpdateUserRole', 'DeleteUser']),

    openHistory(user, type) {
      this.selectedUserForHistory = user
      this.selectedHistoryType = type
      this.showHistoryModal = true
    },

    changeRole(userId, newRole) {
      this.UpdateUserRole({ id: userId, role: newRole })
        .then(() => {
          console.log(`Role updated for user ${userId} to ${newRole}`)
        })
        .catch((err) => console.error('Role update failed', err))
    },
    openInvoiceHistory(user) {
      this.selectedUser = user
      this.showInvoiceHistory = true
    },

    openAddUser() {
      this.userModalMode = 'create'
      this.userToEdit = null
      this.showUserModal = true
    },
    openEditUser(user) {
      this.userModalMode = 'edit'
      this.userToEdit = user
      this.showUserModal = true
    },
    askDelete(user) {
      this.userToDelete = user
      this.showDeleteConfirm = true
    },
    confirmDelete() {
      if (!this.userToDelete) return
      this.deleting = true
      this.DeleteUser(this.userToDelete.id_user)
        .then(() => {
          this.deleting = false
          this.showDeleteConfirm = false
          this.userToDelete = null
        })
        .catch((err) => {
          console.error('Delete failed', err)
          this.deleting = false
        })
    },

    initials(user) {
      const f = user?.firstname?.charAt(0) || ''
      const l = user?.lastname?.charAt(0) || ''
      return (f + l).toUpperCase() || '?'
    },
  },

  mounted() {
    this.UsersList()
  },

  computed: {
    ...mapState('invoice', ['invoices', 'isExtracting']),
    ...mapGetters('user', {
      allUsers: 'getAllUsers',
      activeUser: 'getUserActive',
    }),

    filteredUsers() {
      const q = this.searchQuery.toLowerCase()
      const searched = this.allUsers.filter((user) => {
        const s = (
          (user.id_user || '') + ' ' +
          (user.firstname || '') + ' ' +
          (user.lastname || '') + ' ' +
          (user.email || '')
        ).toLowerCase()
        return s.includes(q)
      })

      return searched.sort((a, b) => {
        if (a.id_user === this.activeUser?.id_user) return -1
        if (b.id_user === this.activeUser?.id_user) return 1
        return 0
      })
    },

    totalsByRole() {
      return this.allUsers.reduce((acc, u) => {
        acc[u.role] = (acc[u.role] || 0) + 1
        return acc
      }, {})
    },
  },
}
</script>

<template>
  <section class="mgmt-page">
    <div class="mgmt-bg">
      <div class="orb a"></div>
      <div class="orb b"></div>
      <div class="grid-overlay"></div>
    </div>

    <div class="mgmt-shell">
      <header class="mgmt-hero">
        <div class="hero-left">
          <span class="eyebrow">
            <span class="pulse"></span>
            Admin · Control deck
          </span>
          <h1 class="hero-title">User Management</h1>
          <p class="hero-sub">
            Assign roles, inspect conversation history and audit user activity across modules.
          </p>
        </div>
        <div class="hero-stats">
          <div class="stat">
            <span class="stat-num">{{ allUsers.length }}</span>
            <span class="stat-label">Users</span>
          </div>
          <div class="stat">
            <span class="stat-num">{{ totalsByRole.admin || 0 }}</span>
            <span class="stat-label">Admins</span>
          </div>
          <div class="stat">
            <span class="stat-num">{{ totalsByRole.finance || 0 }}</span>
            <span class="stat-label">Finance</span>
          </div>
          <div class="stat">
            <span class="stat-num">{{ totalsByRole.invoice || 0 }}</span>
            <span class="stat-label">Invoice</span>
          </div>
        </div>
      </header>

      <div class="toolbar">
        <div class="search-field">
          <svg viewBox="0 0 24 24" class="search-icon">
            <circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="2"/>
            <path d="M21 21l-4.3-4.3" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
          </svg>
          <input
            v-model="searchQuery"
            type="text"
            placeholder="Search by ID, name or email…"
          />
          <button v-if="searchQuery" class="clear-btn" @click="searchQuery = ''">×</button>
        </div>
        <span class="result-count">
          {{ filteredUsers.length }} of {{ allUsers.length }}
        </span>
        <button class="add-user-btn" @click="openAddUser">
          <svg viewBox="0 0 24 24">
            <path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>
          </svg>
          Add user
        </button>
      </div>

      <div class="table-card">
        <table class="user-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>User</th>
              <th>Email</th>
              <th>Role</th>
              <th class="text-right">History</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="user in filteredUsers"
              :key="user.id_user"
              :class="{ 'is-me': user.id_user === activeUser?.id_user }"
            >
              <td class="id-cell">#{{ user.id_user }}</td>
              <td>
                <div class="user-cell">
                  <div class="avatar" :class="'role-' + user.role">
                    {{ initials(user) }}
                  </div>
                  <div class="user-meta">
                    <span class="user-name">
                      {{ user.firstname }} {{ user.lastname }}
                      <span v-if="user.id_user === activeUser?.id_user" class="me-badge">YOU</span>
                    </span>
                    <span class="user-handle">@{{ user.username }}</span>
                  </div>
                </div>
              </td>
              <td class="email-cell">{{ user.email }}</td>
              <td>
                <div class="role-wrap">
                  <span class="role-chip" :class="'role-' + user.role">{{ user.role }}</span>
                  <select
                    :value="user.role"
                    @change="changeRole(user.id_user, $event.target.value)"
                    class="role-select"
                  >
                    <option v-for="role in roles" :key="role" :value="role">{{ role }}</option>
                  </select>
                </div>
              </td>
              <td class="actions-cell">
                <button class="action-pill teal" @click="openHistory(user, 'revenue')">
                  Revenue
                </button>
                <button class="action-pill navy" @click="openHistory(user, 'budget')">
                  Budget
                </button>
                <button class="action-pill violet" @click="openInvoiceHistory(user)">
                  Invoices
                </button>
                <button class="icon-btn edit" title="Edit user" @click="openEditUser(user)">
                  <svg viewBox="0 0 24 24">
                    <path d="M12 20h9M16.5 3.5a2.121 2.121 0 113 3L7 19l-4 1 1-4 12.5-12.5z" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                </button>
                <button
                  v-if="user.id_user !== activeUser?.id_user"
                  class="icon-btn danger"
                  title="Delete user"
                  @click="askDelete(user)"
                >
                  <svg viewBox="0 0 24 24">
                    <path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2M6 6l1 14a2 2 0 002 2h6a2 2 0 002-2l1-14" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                </button>
              </td>
            </tr>
            <tr v-if="filteredUsers.length === 0">
              <td colspan="5" class="no-results">
                <div class="empty-msg">
                  <span class="empty-icon">⌕</span>
                  No users match "{{ searchQuery }}"
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <teleport to="body">
      <HistoryModal
        v-if="showHistoryModal"
        :user="selectedUserForHistory"
        :type="selectedHistoryType"
        @close="showHistoryModal = false"
      />
      <InvoiceHistoryModal
        v-if="showInvoiceHistory"
        :user="selectedUser"
        @close="showInvoiceHistory = false"
      />
      <UserModal
        v-if="showUserModal"
        :mode="userModalMode"
        :user="userToEdit"
        @close="showUserModal = false"
      />

      <div
        v-if="showDeleteConfirm && userToDelete"
        class="del-overlay"
        @click.self="showDeleteConfirm = false"
      >
        <div class="del-modal">
          <div class="del-icon">⚠</div>
          <h3>Delete user?</h3>
          <p>
            <strong>{{ userToDelete.firstname }} {{ userToDelete.lastname }}</strong>
            (@{{ userToDelete.username }}) will be permanently removed along with all their
            conversations.
          </p>
          <p class="warn">This action cannot be undone.</p>
          <div class="del-actions">
            <button class="btn-ghost" @click="showDeleteConfirm = false">Cancel</button>
            <button class="btn-danger" @click="confirmDelete" :disabled="deleting">
              <span v-if="!deleting">Delete user</span>
              <span v-else>Deleting…</span>
            </button>
          </div>
        </div>
      </div>
    </teleport>
  </section>
</template>

<style scoped>
.mgmt-page {
  position: relative;
  flex: 1;
  width: 100%;
  min-height: calc(100vh - var(--ta-topbar-h));
  padding: 48px 5% 80px;
  box-sizing: border-box;
  overflow-y: auto;
  background: var(--ta-grad-aurora);
  color: var(--ta-ink-900);
}
.mgmt-bg {
  position: absolute;
  inset: 0;
  z-index: 0;
  overflow: hidden;
  pointer-events: none;
}
.orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(90px);
  opacity: 0.5;
}
.orb.a {
  width: 480px; height: 480px;
  top: -100px; left: -80px;
  background: radial-gradient(circle, #42a5f5, transparent 60%);
  animation: m-float 22s ease-in-out infinite;
}
.orb.b {
  width: 380px; height: 380px;
  bottom: -80px; right: -60px;
  background: radial-gradient(circle, #7c4dff, transparent 60%);
  animation: m-float 26s ease-in-out infinite reverse;
  opacity: 0.32;
}
@keyframes m-float {
  0%, 100% { transform: translate(0, 0); }
  50% { transform: translate(30px, -25px); }
}
.grid-overlay {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(21, 101, 192, 0.05) 1px, transparent 1px),
    linear-gradient(90deg, rgba(21, 101, 192, 0.05) 1px, transparent 1px);
  background-size: 48px 48px;
  mask-image: radial-gradient(ellipse at center, black 35%, transparent 80%);
  -webkit-mask-image: radial-gradient(ellipse at center, black 35%, transparent 80%);
}

.mgmt-shell {
  position: relative;
  z-index: 1;
  max-width: 1300px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* Hero */
.mgmt-hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 30px;
  flex-wrap: wrap;
}
.hero-left {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}
.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 0.7rem;
  font-weight: 600;
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: #1565c0;
}
.pulse {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #2196f3;
  box-shadow: 0 0 10px #42a5f5;
  animation: m-dot 1.8s ease-in-out infinite;
}
@keyframes m-dot {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(1.4); }
}
.hero-title {
  margin: 0;
  font-size: 2.2rem;
  font-weight: 800;
  letter-spacing: -0.5px;
  background: linear-gradient(90deg, #0a1929, #1565c0, #2196f3);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.hero-sub {
  margin: 0;
  color: #455a64;
  font-size: 0.95rem;
  max-width: 540px;
}

/* Stats */
.hero-stats {
  display: flex;
  gap: 12px;
}
.stat {
  background: rgba(255, 255, 255, 0.75);
  backdrop-filter: blur(16px);
  border: 1px solid rgba(66, 165, 245, 0.22);
  border-radius: 14px;
  padding: 12px 18px;
  text-align: center;
  min-width: 86px;
  box-shadow: 0 6px 20px rgba(10, 25, 41, 0.06);
}
.stat-num {
  display: block;
  font-size: 1.5rem;
  font-weight: 800;
  color: #0d47a1;
  line-height: 1;
}
.stat-label {
  font-size: 0.7rem;
  letter-spacing: 0.8px;
  text-transform: uppercase;
  color: #607d8b;
  font-weight: 600;
}

/* Toolbar */
.toolbar {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}
.search-field {
  flex: 1;
  min-width: 260px;
  max-width: 520px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 14px;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(14px);
  border: 1px solid rgba(66, 165, 245, 0.25);
  border-radius: 999px;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
.search-field:focus-within {
  border-color: rgba(0, 176, 255, 0.6);
  box-shadow: 0 0 0 4px rgba(0, 176, 255, 0.12);
}
.search-icon {
  width: 16px; height: 16px;
  color: #1565c0;
  flex-shrink: 0;
}
.search-field input {
  flex: 1;
  border: none;
  outline: none;
  padding: 10px 0;
  background: transparent;
  font-size: 0.92rem;
  color: #1c2b2a;
}
.search-field input::placeholder { color: #90a4ae; }
.clear-btn {
  border: none;
  background: rgba(0, 0, 0, 0.06);
  color: #607d8b;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  cursor: pointer;
  font-size: 1rem;
  line-height: 1;
}
.clear-btn:hover { background: rgba(0, 0, 0, 0.12); color: #1565c0; }
.result-count {
  font-size: 0.78rem;
  color: #607d8b;
  font-weight: 500;
}
.add-user-btn {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 18px;
  border: none;
  border-radius: 999px;
  background: linear-gradient(135deg, #1565c0, #2196f3);
  color: #fff;
  font-weight: 600;
  font-size: 0.88rem;
  cursor: pointer;
  box-shadow: 0 8px 22px rgba(21, 101, 192, 0.35);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.add-user-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 12px 28px rgba(21, 101, 192, 0.45);
}
.add-user-btn svg { width: 16px; height: 16px; }

/* Table card */
.table-card {
  background: rgba(255, 255, 255, 0.82);
  backdrop-filter: blur(20px) saturate(140%);
  -webkit-backdrop-filter: blur(20px) saturate(140%);
  border: 1px solid rgba(66, 165, 245, 0.22);
  border-radius: 20px;
  overflow: hidden;
  box-shadow: 0 12px 36px rgba(10, 25, 41, 0.08);
}
.user-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.92rem;
}
.user-table th {
  text-align: left;
  padding: 14px 22px;
  background: linear-gradient(180deg, rgba(227, 238, 255, 0.7), rgba(227, 238, 255, 0.3));
  color: #1565c0;
  font-weight: 700;
  font-size: 0.78rem;
  letter-spacing: 0.6px;
  text-transform: uppercase;
  border-bottom: 1px solid rgba(66, 165, 245, 0.2);
}
.user-table th.text-right { text-align: right; }
.user-table td {
  padding: 14px 22px;
  border-bottom: 1px solid rgba(66, 165, 245, 0.1);
  color: #1c2b2a;
  vertical-align: middle;
}
.user-table tbody tr {
  transition: background 0.15s ease;
}
.user-table tbody tr:hover {
  background: rgba(66, 165, 245, 0.06);
}
.user-table tbody tr.is-me {
  background: linear-gradient(90deg, rgba(0, 176, 255, 0.08), transparent);
  box-shadow: inset 3px 0 0 #00b0ff;
}
.id-cell {
  font-family: 'Consolas', 'Menlo', monospace;
  color: #607d8b;
  font-size: 0.85rem;
}

/* User cell */
.user-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}
.avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.78rem;
  font-weight: 700;
  color: #fff;
  letter-spacing: 0.4px;
  flex-shrink: 0;
}
.avatar.role-admin { background: linear-gradient(135deg, #c2185b, #ff8a80); }
.avatar.role-finance { background: linear-gradient(135deg, #1565c0, #2196f3); }
.avatar.role-invoice { background: linear-gradient(135deg, #5e35b1, #7c4dff); }
.user-meta {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.user-name {
  font-weight: 600;
  color: #0a1929;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.user-handle {
  font-size: 0.75rem;
  color: #90a4ae;
}
.me-badge {
  display: inline-block;
  font-size: 0.6rem;
  font-weight: 700;
  letter-spacing: 0.8px;
  background: linear-gradient(135deg, #1565c0, #2196f3);
  color: #fff;
  padding: 2px 7px;
  border-radius: 999px;
  margin-left: 6px;
  vertical-align: middle;
}
.email-cell {
  font-size: 0.88rem;
  color: #455a64;
}

/* Role */
.role-wrap {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  position: relative;
}
.role-chip {
  display: inline-flex;
  align-items: center;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.5px;
  text-transform: uppercase;
  pointer-events: none;
}
.role-chip.role-admin { background: linear-gradient(135deg, #c2185b, #ff8a80); color: #fff; }
.role-chip.role-finance { background: linear-gradient(135deg, #1565c0, #2196f3); color: #fff; }
.role-chip.role-invoice { background: linear-gradient(135deg, #5e35b1, #7c4dff); color: #fff; }
.role-select {
  padding: 5px 8px;
  border-radius: 8px;
  border: 1px solid rgba(66, 165, 245, 0.3);
  background: rgba(255, 255, 255, 0.7);
  font-size: 0.78rem;
  cursor: pointer;
  outline: none;
  color: #1565c0;
  transition: border-color 0.15s ease;
}
.role-select:hover { border-color: #1565c0; }

/* Actions */
.actions-cell { text-align: right; white-space: nowrap; }
.action-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 12px;
  margin-left: 6px;
  border: none;
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 600;
  color: #fff;
  cursor: pointer;
  transition: transform 0.12s ease, box-shadow 0.12s ease, filter 0.12s ease;
}
.action-pill:hover { transform: translateY(-1px); filter: brightness(1.08); }
.action-pill.teal { background: linear-gradient(135deg, #1565c0, #2196f3); box-shadow: 0 4px 12px rgba(21, 101, 192, 0.3); }
.action-pill.navy { background: linear-gradient(135deg, #0d47a1, #1565c0); box-shadow: 0 4px 12px rgba(13, 71, 161, 0.3); }
.action-pill.violet { background: linear-gradient(135deg, #5e35b1, #7c4dff); box-shadow: 0 4px 12px rgba(94, 53, 177, 0.3); }

.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  margin-left: 6px;
  border-radius: 50%;
  border: 1px solid rgba(66, 165, 245, 0.3);
  background: rgba(255, 255, 255, 0.7);
  color: #1565c0;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease, transform 0.15s ease;
}
.icon-btn svg { width: 14px; height: 14px; }
.icon-btn.edit:hover {
  background: #1565c0;
  color: #fff;
  transform: scale(1.08);
}
.icon-btn.danger { color: #c62828; border-color: rgba(244, 67, 54, 0.3); }
.icon-btn.danger:hover {
  background: #c62828;
  color: #fff;
  transform: scale(1.08);
}

/* Delete confirm */
.del-overlay {
  position: fixed;
  inset: 0;
  background: rgba(5, 13, 28, 0.78);
  backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000010;
  padding: 24px;
  animation: del-fade 0.18s ease-out;
}
@keyframes del-fade { from { opacity: 0; } to { opacity: 1; } }
.del-modal {
  width: 100%;
  max-width: 440px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.97), rgba(243, 248, 255, 0.97));
  border: 1px solid rgba(244, 67, 54, 0.3);
  border-radius: 22px;
  padding: 28px;
  text-align: center;
  box-shadow: 0 30px 80px rgba(0, 0, 0, 0.45);
  animation: del-pop 0.22s cubic-bezier(0.16, 1, 0.3, 1);
}
@keyframes del-pop {
  from { opacity: 0; transform: scale(0.95) translateY(8px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}
.del-icon {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  background: linear-gradient(135deg, rgba(244, 67, 54, 0.12), rgba(244, 67, 54, 0.25));
  color: #c62828;
  font-size: 1.8rem;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 14px;
  border: 1px solid rgba(244, 67, 54, 0.3);
}
.del-modal h3 {
  margin: 0 0 8px;
  font-size: 1.2rem;
  color: #0a1929;
}
.del-modal p {
  margin: 0;
  color: #455a64;
  font-size: 0.9rem;
  line-height: 1.5;
}
.del-modal .warn {
  color: #c62828;
  font-weight: 600;
  margin-top: 8px;
  font-size: 0.82rem;
}
.del-actions {
  display: flex;
  justify-content: center;
  gap: 10px;
  margin-top: 18px;
}
.btn-ghost {
  padding: 10px 20px;
  border-radius: 999px;
  border: 1px solid rgba(66, 165, 245, 0.3);
  background: transparent;
  color: #1565c0;
  font-weight: 600;
  font-size: 0.88rem;
  cursor: pointer;
}
.btn-ghost:hover { background: rgba(66, 165, 245, 0.08); }
.btn-danger {
  padding: 10px 22px;
  border-radius: 999px;
  border: none;
  background: linear-gradient(135deg, #c62828, #ef5350);
  color: #fff;
  font-weight: 700;
  font-size: 0.88rem;
  cursor: pointer;
  box-shadow: 0 8px 22px rgba(198, 40, 40, 0.35);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.btn-danger:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 12px 28px rgba(198, 40, 40, 0.5);
}
.btn-danger:disabled { opacity: 0.7; cursor: wait; }

/* Empty */
.no-results { text-align: center; padding: 40px; }
.empty-msg { color: #90a4ae; font-size: 0.95rem; }
.empty-icon {
  display: inline-block;
  font-size: 2rem;
  margin-right: 10px;
  vertical-align: middle;
  color: #b0bec5;
}

@media (max-width: 900px) {
  .mgmt-hero { align-items: flex-start; }
  .hero-stats { width: 100%; overflow-x: auto; }
}
@media (max-width: 760px) {
  .email-cell { display: none; }
  .user-table th:nth-child(3), .user-table td.email-cell { display: none; }
}
</style>
