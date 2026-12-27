<script>
export default {
  name: 'InvoiceEditModal',
  props: {
    show: Boolean,
    invoice: Object,
  },
  data() {
    return {
      formData: {},
    }
  },
  watch: {
    show(val) {
      if (val && this.invoice) {
        this.formData = JSON.parse(JSON.stringify(this.invoice))
      }
      document.body.style.overflow = val ? 'hidden' : 'auto'
    },
  },
  created() {
    if (this.show && this.invoice) {
      this.formData = JSON.parse(JSON.stringify(this.invoice))
    }
  },
  methods: {
    handleSave() {
      this.$emit('save', this.formData)
    },
  },
}
</script>

<template>
  <div v-if="show" class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-content edit-modal">
      <div class="modal-header">
        <h3 class="text-primary">Edit Invoice Data #{{ invoice?.id_invoice }}</h3>
        <button class="close-btn" @click="$emit('close')">&times;</button>
      </div>

      <div class="modal-body">
        <form @submit.prevent="handleSave" class="edit-form">
          <div class="form-grid-ro readonly-grid">
            <div class="form-group">
              <label>User ID</label>
              <input type="text" :value="invoice?.id_user" disabled />
            </div>
            <div class="form-group">
              <label>File Name</label>
              <input type="text" :value="invoice?.file_name" disabled />
            </div>
            <div class="form-group">
              <label>Internal Path</label>
              <input type="text" :value="invoice?.path" disabled />
            </div>
          </div>

          <hr class="divider" />

          <div class="form-grid-edit">
            <div class="form-group">
              <label>Supplier Name</label>
              <input v-model="formData.supplier_name" type="text" placeholder="e.g. OCP Group" />
            </div>
            <div class="form-group">
              <label>Invoice Number</label>
              <input v-model="formData.numero_invoice" type="text" />
            </div>
            <div class="form-group">
              <label>ICE (Identifiant Commun de l’Entreprise)</label>
              <input v-model="formData.ICE" type="text" />
            </div>
            <div class="form-group">
              <label>Amount</label>
              <input v-model.number="formData.amount" type="number" step="0.01" />
            </div>
            <div class="form-group">
              <label>Currency</label>
              <select v-model="formData.currency">
                <option value="MAD">MAD</option>
                <option value="USD">USD</option>
                <option value="EUR">EUR</option>
              </select>
            </div>
            <div class="form-group">
              <label>Invoice Date</label>
              <input v-model="formData.date_invoice" type="date" />
            </div>
            <div class="form-group full-width">
              <label>Designation / Description</label>
              <textarea v-model="formData.designation" rows="2"></textarea>
            </div>
            <div class="form-group">
              <label>Status</label>
              <select v-model="formData.status">
                <option value="pending">Pending</option>
                <option value="validated">Validated</option>
              </select>
            </div>
          </div>

          <div class="meta-info">
            <span><strong>Created:</strong> {{ invoice?.created_at }}</span>
            <span><strong>Last Update:</strong> {{ invoice?.updated_at }}</span>
          </div>
        </form>
      </div>

      <div class="modal-footer">
        <button class="btn-secondary" @click="$emit('close')">Cancel</button>
        <button class="btn-primary" @click="handleSave">Save Changes</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0, 51, 102, 0.7);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1100;
}

.edit-modal {
  width: 100%;
  max-width: 1000px;
  max-height: 90vh;
  overflow-y: auto;
  background: white;
  border-radius: 16px;
}

.edit-form {
  padding: 24px;
}

.form-grid-edit {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}
.form-grid-ro {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 30px;
}

.full-width {
  grid-column: span 2;
}

.form-group label {
  display: block;
  font-size: 0.85rem;
  font-weight: 600;
  color: #64748b;
  margin-bottom: 6px;
}

.form-group input,
.form-group select,
.form-group textarea {
  width: 100%;
  padding: 10px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-size: 0.95rem;
}

.form-group input:disabled {
  background: #f8fafc;
  color: #94a3b8;
  cursor: not-allowed;
}

.divider {
  border: 0;
  border-top: 1px solid #f1f5f9;
  margin: 20px 0;
}

.meta-info {
  margin-top: 20px;
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
  color: #94a3b8;
}

.modal-footer {
  padding: 20px 24px;
  background: #f8fafc;
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  border-bottom-left-radius: 16px;
  border-bottom-right-radius: 16px;
}

.btn-primary {
  background: #003366;
  color: white;
  border: none;
  padding: 10px 20px;
  border-radius: 8px;
  cursor: pointer;
}

.btn-secondary {
  background: white;
  color: #64748b;
  border: 1px solid #e2e8f0;
  padding: 10px 20px;
  border-radius: 8px;
  cursor: pointer;
}
.close-btn {
  background: none;
  border: none;
  font-size: 2rem;
  padding: 10px 20px;
  border-radius: 8px;
  cursor: pointer;
  color: #64748b;
}
</style>
