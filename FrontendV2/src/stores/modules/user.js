import api, { setAuthToken } from '@/service/api'

const userModule = {
  namespaced: true,
  state: {
    token: null,
    activeUser: null,
    allUsers: [],
    conversations: [],
    messages: {
      logout: '',
    },
  },
  mutations: {
    SET_ALL_USERS(state, users) {
      state.allUsers = users
    },
    UPDATE_USER_ROLE_IN_LIST(state, { id, role }) {
      const index = state.allUsers.findIndex((u) => u.id_user == id)
      if (index !== -1) {
        state.allUsers[index].role = role
      }
    },
    ADD_USER_TO_LIST(state, user) {
      if (!state.allUsers) state.allUsers = []
      state.allUsers.unshift(user)
    },
    UPDATE_USER_IN_LIST(state, user) {
      const i = state.allUsers.findIndex((u) => u.id_user == user.id_user)
      if (i !== -1) state.allUsers.splice(i, 1, { ...state.allUsers[i], ...user })
    },
    REMOVE_USER_FROM_LIST(state, id) {
      state.allUsers = state.allUsers.filter((u) => u.id_user != id)
    },
    LOGIN_USER(state, payload) {
      state.activeUser = payload.user
      state.token = payload.token
    },
    LOGOUT_USER(state, message) {
      state.activeUser = null
      state.token = null
      state.messages.logout = message
    },
  },
  actions: {
    UsersList({ commit }) {
      return api
        .get('/users')
        .then((response) => {
          const users = response.data

          commit('SET_ALL_USERS', users)

          return users
        })
        .catch((error) => {
          const errorMsg = error.response?.data?.message || 'failed'
          commit('SET_ERROR', errorMsg)
          console.error('Error:', error)
          throw error
        })
    },
    AddUser({ commit }, payload) {
      return api.post('/users/create', payload).then((response) => {
        const user = response.data.user
        commit('ADD_USER_TO_LIST', user)
        return user
      })
    },
    UpdateUser({ commit }, { id, ...payload }) {
      return api.put(`/users/${id}`, payload).then((response) => {
        const user = response.data.user
        commit('UPDATE_USER_IN_LIST', user)
        return user
      })
    },
    DeleteUser({ commit }, id) {
      return api.delete(`/users/${id}`).then((response) => {
        commit('REMOVE_USER_FROM_LIST', id)
        return response.data
      })
    },
    async UpdateUserRole({ commit }, payload) {
      try {
        const response = await api.put('/users/setRole', payload)
        commit('UPDATE_USER_ROLE_IN_LIST', payload)

        return response.data
      } catch (error) {
        const errorMsg = error.response?.data?.message || 'Failed to update role'
        commit('SET_ERROR', errorMsg)
        throw error
      }
    },
    LoginAction({ commit }, credentials) {
      return api
        .post('users/login', credentials, { silent: true })
        .then((response) => {
          const token = response.data.access_token
          const user = response.data.user

          setAuthToken(token)

          commit('LOGIN_USER', { token, user })

          return response.data
        })
        .catch((error) => {
          const errorMsg = error.response?.data?.message || 'Login failed'
          commit('SET_ERROR', errorMsg)
          console.error('Login Action Error:', error)
          throw error
        })
    },
    LogoutAction({ commit }) {
      return api
        .post('/users/logout')
        .catch(() => {
          console.log('Session already expired on server')
        })
        .finally(() => {
          setAuthToken(null)
          commit('LOGOUT_USER')
          commit('conversation/SET_CONVERSATIONS', [], { root: true })
          commit('message/SET_MESSAGES', [], { root: true })
          window.location.href = '/login'
        })
    },
  },
  getters: {
    getUserActive: (state) => {
      return state.activeUser
    },
    getToken: (state) => {
      return state.token
    },
    getAllUsers: (state) => {
      return state.allUsers
    },
  },
}

export default userModule
