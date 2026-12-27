<script>
import { mapActions, mapGetters } from 'vuex'

export default {
  data() {
    return {
      localChatName: '',
    }
  },
  computed: {
    ...mapGetters('user', { activeUser: 'getUserActive' }),
  },
  methods: {
    ...mapActions('conversation', ['createNewConversation']),

    handleCreate() {
      const defaultName = 'New Chat ' + new Date().toLocaleString()

      const finalName = this.localChatName.trim() || defaultName

      const payload = finalName

      this.createNewConversation(payload)
        .then(() => {
          this.$emit('close')
        })
        .catch((err) => console.error('Creation failed', err))
    },
  },
}
</script>

<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-box">
      <h3>New Conversation</h3>

      <div class="input-group">
        <label>Conversation Name</label>
        <input
          v-model="localChatName"
          type="text"
          class="modal-input"
          placeholder="New Chat Name"
          @keyup.enter="handleCreate"
        />
      </div>

      <div class="modal-actions">
        <button class="cancel-btn" @click="$emit('close')">Cancel</button>
        <button class="confirm-btn" @click="handleCreate">Create Chat</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
*,
*::before,
*::after {
  box-sizing: border-box;
}
/* The dark transparent background that covers the whole screen */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background-color: rgba(0, 0, 0, 0.7); /* Dim the background */
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 9999; /* Ensure it is above the sidebar and chat */
}

/* The actual popup box */
.modal-box {
  background-color: #ffffff;
  padding: 30px;
  border-radius: 15px;
  width: 400px;
  max-width: 90%;
  border: 2px solid var(--btn_1); /* Dark Blue border */
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5);
  animation: fadeIn 0.3s ease;
}

h3 {
  margin-top: 0;
  color: var(--btn_1);
  font-size: 1.5rem;
  margin-bottom: 20px;
}

/* Animation for a smooth entrance */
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

/* For NewChatModal.vue */
.modal-input {
  width: 100%;
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: 8px; /* Or your preferred radius */

  /* THIS LINE FIXES THE OVERFLOW */
  box-sizing: border-box;

  margin-bottom: 20px;
  font-size: 1rem;
}

.modal-input:focus {
  outline: none;
  border-color: var(--accent); /* Light Blue focus */
}

/* Button Container */
.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

/* Generic Buttons */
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
  background-color: var(--btn_1); /* Dark Blue */
  color: white;
}

/* Special styling for Delete button */
.delete-btn {
  background-color: rgb(128, 25, 25); /* Dark Red */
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
