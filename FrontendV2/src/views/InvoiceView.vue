<script>
import { mapActions, mapState } from 'vuex'
import api from '@/service/api'
import InvoicePreviewModal from '@/components/invoice/InvoicePreviewModal.vue'
import InvoiceEditModal from '@/components/invoice/InvoiceEditModal.vue'

export default {
  name: 'InvoiceView',
  components: {
    InvoicePreviewModal,
    InvoiceEditModal,
  },

  data() {
    return {
      isDragging: false,
      searchQuery: '',
      isPreviewOpen: false,
      selectedInvoice: null,
      isEditOpen: false,
    }
  },
  computed: {
    ...mapState('invoice', ['invoices', 'isExtracting']),
    filteredInvoices() {
      if (!this.searchQuery) return this.invoices

      const q = this.searchQuery.toLowerCase()

      return this.invoices.filter((i) => {
        const supplier = i.supplier_name?.toLowerCase() || ''
        const invoiceNum = i.numero_invoice?.toLowerCase() || ''
        const fileName = i.file_name?.toLowerCase() || ''

        return supplier.includes(q) || invoiceNum.includes(q) || fileName.includes(q)
      })
    },
  },
  methods: {
    ...mapActions('invoice', ['uploadAndExtract', 'fetchUserInvoices']),
    ...mapActions('user', ['LogoutAction']),

    handleLogout() {
      this.LogoutAction()
        .then(() => {
          localStorage.clear()
          this.$router.push('/login')
        })
        .catch((err) => console.error('Logout failed', err))
    },

    openEdit(invoice) {
      this.selectedInvoice = invoice
      this.isEditOpen = true
    },

    async updateInvoiceData(updatedData) {
      try {
        const id = updatedData.id_invoice
        const response = await api.put(`/invoices/${id}`, updatedData)

        this.$store.dispatch('invoice/fetchUserInvoices')

        this.isEditOpen = false
        alert('Invoice updated successfully!')
      } catch (err) {
        console.error(err)
        alert('Failed to update: ' + (err.response?.data?.error || 'Server error'))
      }
    },

    handleFileSelect(e) {
      const file = e.target.files[0]
      if (file) this.processFile(file)
    },
    handleDrop(e) {
      this.isDragging = false
      const file = e.dataTransfer.files[0]
      if (file && file.type === 'application/pdf') {
        this.processFile(file)
      } else {
        alert('Please upload a PDF file.')
      }
    },
    async processFile(file) {
      try {
        const newInvoice = await this.uploadAndExtract(file)

        if (this.$refs.fileInput) this.$refs.fileInput.value = ''

        if (newInvoice) {
          this.openEdit(newInvoice)
        }
      } catch (err) {
        console.error(err)
        alert('Failed to process invoice. Check console for details.')
      }
    },
    openPreview(invoice) {
      this.selectedInvoice = invoice
      this.isPreviewOpen = true
    },
  },
  mounted() {
    this.fetchUserInvoices()
  },
}
</script>

<template>
  <div class="invoice-container">
    <div class="navigation-wrapper">
      <button @click="$router.go(-1)" class="btn-back">
        <svg
          xmlns="http://www.w3.org/2000/svg"
          width="20"
          height="20"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <line x1="19" y1="12" x2="5" y2="12"></line>
          <polyline points="12 19 5 12 12 5"></polyline>
        </svg>
        <span>Back to Dashboard</span>
      </button>
      <div class="logout-wrapper">
        <button class="logout-btn" @click="handleLogout">Logout</button>
      </div>
    </div>
    <header class="page-header">
      <h1 class="text-primary">Invoice Insertion</h1>
      <p class="text-secondary">Upload your Invoices and let the AI extract the data for you.</p>
    </header>

    <section
      class="upload-section"
      :class="{ 'is-dragging': isDragging, 'is-loading': isExtracting }"
      @dragover.prevent="isDragging = true"
      @dragleave.prevent="isDragging = false"
      @drop.prevent="handleDrop"
    >
      <div v-if="!isExtracting" class="upload-content" @click="$refs.fileInput.click()">
        <div class="upload-icon">
          <svg
            xmlns="http://www.w3.org/2000/svg"
            width="48"
            height="48"
            viewBox="0 0 24 24"
            fill="none"
            stroke="#003366"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <polyline points="17 8 12 3 7 8" />
            <line x1="12" y1="3" x2="12" y2="15" />
          </svg>
        </div>
        <p><strong>Click to upload</strong> or drag and drop</p>
        <span class="file-hint">PDF (MAX. 10MB)</span>
        <input type="file" ref="fileInput" hidden accept=".pdf" @change="handleFileSelect" />
      </div>

      <div v-else class="loading-content">
        <div class="spinner"></div>
        <p class="loading-text">AI is analyzing your invoice...</p>
        <span class="pulse">Extracting financial data...</span>
      </div>
    </section>

    <section class="table-section">
      <div class="table-header">
        <h2 class="text-primary">Recent Invoices</h2>
        <div class="search-box">
          <input
            v-model="searchQuery"
            type="text"
            placeholder="Search by supplier, file name or invoice number..."
            class="search-input"
          />
        </div>
      </div>

      <div class="table-responsive">
        <table class="invoice-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Status</th>
              <th>File Name</th>
              <th>Date</th>
              <th>Supplier</th>
              <th>Invoice Num</th>
              <th>ICE</th>
              <th>Amount</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="invoice in filteredInvoices" :key="invoice.id_invoice">
              <td class="id-cell">#{{ invoice.id_invoice }}</td>
              <td>
                <span :class="['badge', invoice.status.toLowerCase()]">
                  {{ invoice.status }}
                </span>
              </td>
              <td>{{ invoice.file_name }}</td>
              <td>{{ invoice.date_invoice }}</td>
              <td>
                <span class="supplier-name">{{ invoice.supplier_name }}</span>
              </td>
              <td>{{ invoice.numero_invoice }}</td>
              <td>
                <code class="ice-code">{{ invoice.ICE || 'N/A' }}</code>
              </td>
              <td class="amount-cell">{{ invoice.amount }} {{ invoice.currency }}</td>
              <td class="actions-cell">
                <button class="btn-icon" title="View PDF" @click="openPreview(invoice)">
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  >
                    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                    <circle cx="12" cy="12" r="3" />
                  </svg>
                </button>
                <button class="btn-icon edit" title="Edit Data" @click="openEdit(invoice)">
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  >
                    <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
                    <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
                  </svg>
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
    <InvoicePreviewModal
      :show="isPreviewOpen"
      :invoice="selectedInvoice"
      @close="isPreviewOpen = false"
    />
    <InvoiceEditModal
      :show="isEditOpen"
      :invoice="selectedInvoice"
      @close="isEditOpen = false"
      @save="updateInvoiceData"
    />
  </div>
</template>

<style scoped>
:root {
  --primary-blue: #003366;
  --action-blue: #0056b3;
  --bg-light: #f4f7f9;
  --text-main: #1e293b;
  --text-muted: #64748b;
  --border-color: #e2e8f0;
}

.invoice-container {
  padding: 40px 20px;
  max-width: 1200px;
  margin: 0 auto;
  font-family: 'Inter', sans-serif;
}

.text-primary {
  color: #003366;
  font-weight: 700;
  margin-bottom: 8px;
}

.text-secondary {
  color: #64748b;
  font-size: 1rem;
}

.upload-section {
  border: 2px dashed #00336644;
  border-radius: 16px;
  background: #ffffff;
  padding: 50px;
  text-align: center;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  cursor: pointer;
  margin-bottom: 40px;
  box-shadow: 0 4px 12px rgba(0, 51, 102, 0.05);
}

.upload-section:hover {
  border-color: #003366;
  background: #f0f7ff;
  transform: translateY(-2px);
}

.upload-section.is-dragging {
  border-color: #0056b3;
  background: #e6f0ff;
  transform: scale(1.01);
}

.upload-icon {
  margin-bottom: 15px;
  opacity: 0.8;
}

.file-hint {
  display: block;
  margin-top: 10px;
  font-size: 0.8rem;
  color: #94a3b8;
}

.spinner {
  width: 45px;
  height: 45px;
  border: 4px solid #e2e8f0;
  border-top: 4px solid #003366;
  border-radius: 50%;
  margin: 0 auto 20px;
  animation: spin 1s linear infinite;
}

.loading-text {
  font-weight: 600;
  color: #003366;
}

.table-section {
  background: white;
  border-radius: 16px;
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.05);
  border: 1px solid #e2e8f0;
  overflow: hidden;
}

.table-header {
  padding: 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #ffffff;
  border-bottom: 1px solid #f1f5f9;
}

.search-input {
  padding: 10px 16px;
  border-radius: 8px;
  border: 1px solid #cbd5e1;
  width: 340px;
  font-size: 0.9rem;
  transition: border 0.2s;
}

.search-input:focus {
  outline: none;
  border-color: #003366;
  box-shadow: 0 0 0 3px rgba(0, 51, 102, 0.1);
}

.invoice-table {
  width: 100%;
  border-collapse: collapse;
}

.invoice-table th {
  background: #f8fafc;
  padding: 16px;
  text-align: left;
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #475569;
  border-bottom: 2px solid #f1f5f9;
}

.invoice-table td {
  padding: 18px 16px;
  border-bottom: 1px solid #f1f5f9;
  vertical-align: middle;
  color: #334155;
}

.id-cell {
  font-family: 'JetBrains Mono', monospace;
  color: #64748b;
  font-weight: 500;
}

.supplier-name {
  font-weight: 600;
  color: #003366;
}

.amount-cell {
  font-weight: 700;
  color: #0f172a;
}

.badge {
  padding: 5px 10px;
  border-radius: 20px;
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.badge.pending {
  background: #fff7ed;
  color: #c2410c;
  border: 1px solid #ffedd5;
}

.badge.validated {
  background: #f0fdf4;
  color: #15803d;
  border: 1px solid #dcfce7;
}

.actions-cell {
  display: flex;
  gap: 8px;
}

.btn-icon {
  background: #fff;
  border: 1px solid #e2e8f0;
  color: #64748b;
  padding: 8px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
}

.btn-icon:hover {
  background: #f1f5f9;
  color: #003366;
  border-color: #003366;
}

.btn-icon.edit:hover {
  background: #003366;
  color: #fff;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.4;
  }
}

.pulse {
  animation: pulse 2s infinite;
  color: #0056b3;
  font-weight: 500;
}
.navigation-wrapper {
  margin-bottom: 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 1rem 2rem;
  background-color: #fff;
  box-sizing: border-box;
}
.logout-wrapper {
  display: flex;
  align-items: center;
}
.logout-btn {
  display: block;
  width: 150px;
  border: 1px solid var(--border);
  background: #f0f7ff;
  color: rgb(128, 25, 25);
  padding: 10px;
  border-radius: 15px;
  cursor: pointer;
  transition: background 0.2s;
  margin: 0;
  white-space: nowrap;
}

.separator {
  display: none;
}
.btn-back {
  display: flex;
  align-items: center;
  gap: 8px;
  background: transparent;
  border: 1px solid transparent;
  color: #64748b;
  font-size: 0.9rem;
  font-weight: 500;
  padding: 8px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  margin-left: -12px;
}

.btn-back svg {
  transition: transform 0.2s ease;
}

.btn-back:hover {
  background-color: #f1f5f9;
  color: #003366;
}

.btn-back:hover svg {
  transform: translateX(-4px);
}

.btn-back:active {
  transform: scale(0.98);
}
</style>
