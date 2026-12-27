<script>
import api from '@/service/api'
export default {
  name: 'InvoicePreviewModal',
  props: {
    show: Boolean,
    invoice: Object,
  },
  computed: {
    pdfUrl() {
      if (!this.invoice?.path) return null
      const baseStorage = api.defaults.storageURL
      return `${baseStorage}/${this.invoice.path}`
    },
  },
  watch: {
    show(val) {
      document.body.style.overflow = val ? 'hidden' : 'auto'
    },
  },
}
</script>

<template>
  <div v-if="show" class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-content">
      <div class="modal-header">
        <h3 class="text-primary">Document Preview: {{ invoice?.file_name }}</h3>
        <button class="close-btn" @click="$emit('close')">&times;</button>
      </div>
      <div class="modal-body">
        <iframe v-if="pdfUrl" :src="pdfUrl" width="100%" height="100%" frameborder="0"></iframe>
        <div v-else class="loading-pdf">
          <div class="spinner"></div>
          <p>Loading document...</p>
        </div>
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
  background: rgba(0, 51, 102, 0.6);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}
.modal-content {
  background: white;
  width: 90%;
  max-width: 1000px;
  height: 90vh;
  border-radius: 16px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.modal-header {
  padding: 20px 24px;
  border-bottom: 1px solid #e2e8f0;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.modal-body {
  flex: 1;
  position: relative;
}
.close-btn {
  background: none;
  border: none;
  font-size: 2rem;
  cursor: pointer;
  color: #64748b;
}
.text-primary {
  color: #003366;
  margin: 0;
}
</style>
