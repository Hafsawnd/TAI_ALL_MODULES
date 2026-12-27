import api from '@/service/api'

const messageModule = {
  namespaced: true,
  state: () => ({
    messages: [],
    conversationId: null,
  }),
  mutations: {
    SET_MESSAGES(state, payload) {
      state.messages = Array.isArray(payload) ? payload : payload.messages || []
    },
    ADD_MESSAGE(state, payload) {
      if (!state.messages) {
        state.messages = []
      }
      state.messages.push(payload)
    },
    REPLACE_MESSAGE(state, { tempId, message }) {
      const idx = state.messages.findIndex((m) => m.id_msg === tempId)
      if (idx !== -1) {
        state.messages.splice(idx, 1, message)
      }
    },
    CLEAR_MESSAGES(state) {
      state.messages = []
    },
  },
  actions: {
    fetchMessages({ commit }, id_conv) {
      return api
        .get(`/messages/${id_conv}`)
        .then((res) => {
          const messages = res.data
          commit('SET_MESSAGES', messages)
          return messages
        })
        .catch((err) => {
          console.error('Fetch messages failed', err)
          throw err
        })
    },
    addMessage({ commit }, message) {
      const tempId = `temp-${Date.now()}`
      const sentAt = new Date().toISOString()

      commit('ADD_MESSAGE', {
        id_msg: tempId,
        id_conv: message.id_conv,
        sender: message.sender,
        content: message.content,
        response: null,
        tables: null,
        error: null,
        sent_at: sentAt,
        created_at: null,
        pending: true,
      })

      return api
        .post('/message/create', { ...message, sent_at: sentAt }, { silent: true })
        .then((response) => {
          const newMsg = response.data.message
          commit('REPLACE_MESSAGE', { tempId, message: { ...newMsg, pending: false } })
          return newMsg
        })
        .catch((error) => {
          commit('REPLACE_MESSAGE', {
            tempId,
            message: {
              id_msg: tempId,
              id_conv: message.id_conv,
              sender: message.sender,
              content: message.content,
              response: null,
              tables: null,
              error: 'Unable to reach the assistant. Please try again.',
              sent_at: sentAt,
              created_at: new Date().toISOString(),
              pending: false,
            },
          })
          console.error('Failed to send message:', error)
          throw error
        })
    },
  },
  getters: {
    getMessages(state) {
      return [...state.messages].sort((a, b) => {
        return new Date(a.sent_at || a.created_at) - new Date(b.sent_at || b.created_at)
      })
    },
    getConversationId(state) {
      return state.conversationId
    },
  },
}

export default messageModule
