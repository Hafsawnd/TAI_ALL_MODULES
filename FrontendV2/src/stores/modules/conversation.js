import api from '@/service/api'

const conversationModule = {
  namespaced: true,
  state: () => ({
    conversations: [],
    activeConversationId: null,
    activeType: null,
    errorMessage: null,
  }),
  mutations: {
    EMPTY_CONV_LIST(state) {
      state.conversations = []
      state.activeConversationId = null
    },
    SET_ACTIVE_ID(state, id) {
      state.activeConversationId = id
    },
    SET_ACTIVE_TYPE(state, type) {
      state.activeType = type
    },
    SET_CONVERSATIONS(state, payload) {
      state.conversations = Array.isArray(payload) ? payload : Object.values(payload)
    },
    ADD_CONVERSATION(state, payload) {
      if (!state.conversations) {
        state.conversations = []
      }
      state.conversations.unshift(payload)
    },
    REMOVE_FROM_LIST(state, id) {
      state.conversations = state.conversations.filter((c) => c.id_conv !== id)
    },
    SET_ERROR(state, errorMessage) {
      state.errorMessage = errorMessage
    },
    UPDATE_CONVERSATION(state, updatedConv) {
      const index = state.conversations.findIndex((c) => c.id_conv === updatedConv.id_conv)
      if (index !== -1) {
        state.conversations.splice(index, 1, updatedConv)
      }
    },
  },
  actions: {
    fetchConversationsById({ commit }, payload) {
      const id = payload.id_user
      const type = payload.type

      return api
        .get(`/conversation/${id}/${type}`)
        .then((res) => {
          console.log('Raw API inside Vuex:', res.data)

          return res.data
        })
        .catch((err) => {
          console.error('Vuex action error:', err)
          throw err
        })
    },

    fetchConversations({ commit, rootState }, type) {
      commit('SET_ACTIVE_TYPE', type)

      const userId = rootState.user.activeUser?.id_user
      if (!userId) return Promise.reject('Unauthorized')

      return api.get(`/conversation/${userId}/${type}`).then((res) => {
        let data = res.data.conversations || res.data.data || res.data
        commit('SET_CONVERSATIONS', data)
      })
    },

    createNewConversation({ state, commit, rootState }, name) {
      const payload = {
        name: name,
        id_user: rootState.user.activeUser?.id_user,
        type: state.activeType,
      }

      return api.post('/conversation/create', payload).then((response) => {
        const newChat = response.data.conversation
        commit('ADD_CONVERSATION', newChat)
        commit('SET_ACTIVE_ID', newChat.id_conv)
        commit('message/SET_MESSAGES', [], { root: true })
        return newChat
      })
    },

    editConversationName({ commit }, { id_conv, name }) {
      return api
        .put(`/conversations/${id_conv}/name`, { name })
        .then((response) => {
          const updatedConversation = response.data.conversation

          commit('UPDATE_CONVERSATION', updatedConversation)

          return response
        })
        .catch((error) => {
          console.error('Error updating conversation name:', error)
          throw error
        })
    },
    selectConversation({ commit, dispatch }, id) {
      commit('SET_ACTIVE_ID', id)

      return api
        .get(`/messages/${id}`)
        .then((response) => {
          commit('message/SET_MESSAGES', response.data, { root: true })
        })
        .catch((error) => {
          console.error('Failed to load messages:', error)
        })
    },
    deleteChat({ commit }, id) {
      return api
        .delete(`/conversation/destroy/${id}`)
        .then(() => {
          commit('REMOVE_FROM_LIST', id)
        })
        .catch((error) => {
          commit('SET_ERROR', 'Could not delete')
        })
    },
  },
  getters: {
    getConversations(state) {
      return state.conversations
    },
    getActiveConvId(state) {
      return state.activeConversationId
    },
    getActiveType(state) {
      return state.activeType
    },
  },
}

export default conversationModule
