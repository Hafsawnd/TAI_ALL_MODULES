<script>
import { mapActions } from 'vuex'

export default {
  props: ['chatId'],
  methods: {
    ...mapActions('conversation', ['deleteInvoice']),

    handleDelete() {
      this.deleteInvoice(this.chatId)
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
      <p>Are you sure you want to delete this conversation? This cannot be undone.</p>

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
  background-color: rgba(0, 0, 0, 0.7);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 9999;
}

.modal-box {
  background-color: #ffffff;
  padding: 30px;
  border-radius: 15px;
  width: 400px;
  max-width: 90%;
  border: 2px solid var(--btn_1);
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5);
  animation: fadeIn 0.3s ease;
}

h3 {
  margin-top: 0;
  color: var(--btn_1);
  font-size: 1.5rem;
  margin-bottom: 20px;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(-20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.modal-input {
  width: 100%;
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  margin-bottom: 20px;
  font-size: 1rem;
  box-sizing: border-box;
}

.modal-input:focus {
  outline: none;
  border-color: var(--accent);
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.cancel-btn,
.confirm-btn,
.delete-btn {
  padding: 10px 20px;
  border-radius: 10px;
  cursor: pointer;
  font-weight: bold;
  border: none;
  transition: opacity 0.2s;
}

.cancel-btn {
  background: transparent;
  color: var(--text-main);
  border: 1px solid var(--border);
}

.confirm-btn {
  background-color: var(--btn_1);
  color: white;
}

.delete-btn {
  background-color: rgb(128, 25, 25);
  color: white;
}

button:hover {
  opacity: 0.8;
}

button:disabled {
  background-color: #ccc;
  cursor: not-allowed;
}
</style>
