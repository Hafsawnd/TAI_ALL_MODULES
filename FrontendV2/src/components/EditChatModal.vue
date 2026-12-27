<script>
import { mapActions } from 'vuex'

export default {
  name: 'EditChatModal',
  props: {
    chat: {
      type: Object,
      required: true,
    },
  },
  data() {
    return {
      // Pre-fill the input with the current name
      localChatName: this.chat.name,
    }
  },
  methods: {
    ...mapActions('conversation', ['editConversationName']),

    handleRename() {
      console.log('Rename button clicked!') // <--- Add this
      console.log('New Name:', this.localChatName)

      if (!this.localChatName.trim()) {
        console.log('Blocked: Name is empty')
        return
      }

      const payload = {
        id_conv: this.chat.id_conv,
        name: this.localChatName.trim(),
      }

      this.editConversationName(payload)
        .then(() => {
          console.log('Vuex action finished successfully')
          this.$emit('close')
        })
        .catch((err) => {
          console.error('Rename failed in Modal:', err)
        })
    },
  },
  mounted() {
    // Auto-focus the input when the modal opens
    this.$nextTick(() => {
      this.$refs.renameInput.focus()
    })
  },
}
</script>

<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-box">
      <h3>Rename Conversation</h3>

      <div class="input-group">
        <label>New Name</label>
        <input
          v-model="localChatName"
          type="text"
          class="modal-input"
          placeholder="Enter new name..."
          @keyup.enter="handleRename"
          ref="renameInput"
        />
      </div>

      <div class="modal-actions">
        <button class="cancel-btn" @click="$emit('close')">Cancel</button>
        <button
          class="confirm-btn"
          @click="handleRename"
          :disabled="!localChatName.trim() || localChatName === chat.name"
        >
          Save Changes
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Reuse the exact same styles as NewChatModal for consistency */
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
}

h3 {
  margin-top: 0;
  color: var(--btn_1);
  margin-bottom: 20px;
}

.modal-input {
  width: 100%;
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  box-sizing: border-box;
  margin-bottom: 20px;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.cancel-btn,
.confirm-btn {
  padding: 10px 20px;
  border-radius: 10px;
  cursor: pointer;
  font-weight: bold;
}

.cancel-btn {
  background: transparent;
  border: 1px solid var(--border);
}
.confirm-btn {
  background-color: var(--btn_1);
  color: white;
  border: none;
}

button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
