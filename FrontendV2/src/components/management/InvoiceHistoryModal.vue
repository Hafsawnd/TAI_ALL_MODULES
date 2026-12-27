<script>
import { mapActions } from 'vuex'
import InvoicePreviewModal from '../invoice/InvoicePreviewModal.vue'
import InvoiceEditModal from '@/components/invoice/InvoiceEditModal.vue'
import DeleteInvoice from '@/components/DeleteInvoice.vue'

export default {
  name: 'InvoiceHistoryModal',
  components: {
    InvoicePreviewModal,
    InvoiceEditModal,
    DeleteInvoice,
  },
  props: {
    user: Object,
  },
  data() {
    return {
      searchQuery: '',
      history: [],
      loading: true,
      isPreviewOpen: false,
      isEditOpen: false,
      selectedInvoice: null,
      showDeleteModal: false,
      selectedIdForDelete: null,
    }
  },
  computed: {
    filteredInvoices() {
      if (!this.searchQuery) return this.history
      const q = this.searchQuery.toLowerCase()
      return this.history.filter(
        (i) =>
          i.id_invoice.toString().includes(q) ||
          (i.supplier_name || '').toLowerCase().includes(q) ||
          (i.file_name || '').toLowerCase().includes(q),
      )
    },
  },
  methods: {
    ...mapActions('invoice', ['fetchUserInvoicesByUserID', 'updateInvoice']),

    fetchData() {
      this.loading = true
      this.fetchUserInvoicesByUserID(this.user.id_user)
        .then((res) => {
          this.history = res || []
          this.loading = false
        })
        .catch(() => {
          this.loading = false
        })
    },

    deleteInvoiceAction(invoice) {
      this.selectedIdForDelete = invoice.id_invoice
      this.showDeleteModal = true
    },

    handlePostDelete() {
      if (this.selectedIdForDelete) {
        this.history = this.history.filter((item) => item.id_invoice != this.selectedIdForDelete)
      }
      this.showDeleteModal = false
      this.selectedIdForDelete = null
    },

    openPreview(invoice) {
      this.selectedInvoice = invoice
      this.isPreviewOpen = true
    },

    openEdit(invoice) {
      this.selectedInvoice = invoice
      this.isEditOpen = true
    },

    async handleSaveUpdate(updatedData) {
      try {
        await this.updateInvoice({ id: updatedData.id_invoice, ...updatedData })
        this.isEditOpen = false
        this.fetchData()
      } catch (err) {
        console.error('Failed to update invoice', err)
      }
    },
  },
  mounted() {
    this.fetchData()
  },
}
</script>

<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-content history-modal">
      <header class="modal-header">
        <div class="header-info">
          <h3 class="text-primary">Invoice History</h3>
          <p class="subtitle">
            Records for: {{ user.firstname }} {{ user.lastname }} (#{{ user.id_user }})
          </p>
        </div>
        <div class="search-container">
          <input
            v-model="searchQuery"
            type="text"
            placeholder="Search by ID, File, or Supplier..."
            class="search-input"
          />
        </div>
        <button class="close-btn" @click="$emit('close')">&times;</button>
      </header>

      <div class="modal-body">
        <div v-if="loading" class="loader-container">
          <div class="spinner"></div>
          <p>Fetching invoice records...</p>
        </div>

        <table v-else-if="filteredInvoices.length > 0" class="history-table">
          <thead>
            <tr>
              <th>Invoice ID</th>
              <th>Date Uploaded</th>
              <th>Supplier</th>
              <th>Amount</th>
              <th>Status</th>
              <th class="text-center">Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="invoice in filteredInvoices" :key="invoice.id_invoice">
              <td>#{{ invoice.id_invoice }}</td>
              <td>{{ new Date(invoice.created_at).toLocaleDateString() }}</td>
              <td>
                <div class="doc-detail">
                  <strong>{{ invoice.supplier_name || 'Processing...' }}</strong>
                  <small>{{ invoice.file_name }}</small>
                </div>
              </td>
              <td>{{ invoice.amount }} {{ invoice.currency }}</td>
              <td>
                <span :class="['status-badge', invoice.status]">
                  {{ invoice.status }}
                </span>
              </td>
              <td class="text-center">
                <button class="btn-view" @click="openPreview(invoice)">View PDF</button>
                <button class="btn-edit" @click="openEdit(invoice)">Edit</button>
                <button class="btn-del" @click="deleteInvoiceAction(invoice)">Delete</button>
              </td>
            </tr>
          </tbody>
        </table>

        <div v-else class="empty-state">
          <p>No invoice history found for this user.</p>
        </div>
      </div>
    </div>

    <teleport to="body">
      <InvoicePreviewModal
        v-if="isPreviewOpen"
        :show="isPreviewOpen"
        :invoice="selectedInvoice"
        @close="isPreviewOpen = false"
      />
      <InvoiceEditModal
        v-if="isEditOpen"
        :show="isEditOpen"
        :invoice="selectedInvoice"
        @close="isEditOpen = false"
        @save="handleSaveUpdate"
      />
      <!-- Added DeleteInvoice to teleport -->
      <DeleteInvoice v-if="showDeleteModal" :id="selectedIdForDelete" @close="handlePostDelete" />
    </teleport>
  </div>
</template>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0, 0, 0, 0.5);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}

.modal-content {
  background: white;
  padding: 2rem;
  border-radius: 12px;
  max-width: 90%;
  max-height: 90%;
  overflow-y: auto;
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.2);
}
.history-modal {
  max-width: 1000px;
  width: 100%;
  max-height: 80vh;
}

.history-table {
  width: 100%;
  border-collapse: collapse;
  background: white;
}

.history-table th {
  background: #f1f5f9;
  color: #475569;
  padding: 12px;
  text-align: left;
  font-size: 0.8rem;
}

.history-table td {
  padding: 12px;
  border-bottom: 1px solid #f1f5f9;
  font-size: 0.9rem;
}
.search-input {
  padding: 8px 15px;
  border: 1px solid #cbd5e1;
  border-radius: 20px;
  width: 300px;
  outline: none;
  margin-bottom: 20px;
}

.doc-detail {
  display: flex;
  flex-direction: column;
}
.doc-detail small {
  color: #64748b;
  font-size: 0.75rem;
}

.status-badge {
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 0.75rem;
  text-transform: uppercase;
  font-weight: bold;
}
.status-badge.pending {
  background: #fef3c7;
  color: #92400e;
}
.status-badge.validated {
  background: #dcfce7;
  color: #166534;
}

.btn-view {
  background: #003366;
  color: white;
  border: none;
  padding: 6px 12px;
  border-radius: 4px;
  cursor: pointer;
  margin-left: 10px;
}
.btn-del {
  background: transparent;
  color: rgb(255, 0, 0);
  border: none;
  padding: 6px 12px;
  border-radius: 4px;
  cursor: pointer;
  margin-left: 15px;
}
.btn-edit {
  background: #f8fafc;
  color: #003366;
  border: 1px solid #003366;
  padding: 6px 12px;
  border-radius: 4px;
  cursor: pointer;
  margin-left: 8px;
  transition: all 0.2s;
}

.btn-edit:hover {
  background: #003366;
  color: white;
}

:deep(.modal-overlay) {
  z-index: 10000 !important;
}
.close-btn {
  background: none;
  border: none;
  font-size: 1.5rem;
  cursor: pointer;
  color: #94a3b8;
  padding: 0;
  display: flex;
  align-items: center;
  align-self: flex-end;
}
</style>
