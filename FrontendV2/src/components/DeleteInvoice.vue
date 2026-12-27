<script>
import { mapActions } from 'vuex'

export default {
  props: ['id'],
  methods: {
    ...mapActions('invoice', ['deleteInvoice']),

    handleDelete() {
      this.deleteInvoice(this.id)
        .then(() => {
          this.$emit('close')
        })
        .catch((err) => console.error('Delete failed', err))
    },
  },
}
</script>

<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-box danger-border">
      <h3>Confirm Deletion</h3>
      <p>Are you sure you want to delete this invoice? This cannot be undone.</p>

      <div class="modal-actions">
        <button class="cancel-btn" @click="$emit('close')">Cancel</button>
        <button class="delete-btn" @click="handleDelete">Delete Forever</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background: rgba(0, 0, 0, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 10002;
}

.modal-box {
  background: white;
  padding: 24px;
  border-radius: 12px;
  text-align: center;
  max-width: 400px;
}

.danger-border {
  border-top: 5px solid #dc3545;
}

.modal-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  margin-top: 20px;
}

.delete-btn {
  background: #dc3545;
  color: white;
  border: none;
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
}

.cancel-btn {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
}
</style>
