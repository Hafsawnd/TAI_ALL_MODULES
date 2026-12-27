import api from '@/service/api'

const invoiceModule = {
  namespaced: true,

  state: {
    invoices: [],
    isExtracting: false,
    uploadProgress: 0,
  },

  getters: {
    allInvoices: (state) => state.invoices,
    pendingInvoices: (state) => state.invoices.filter((i) => i.status === 'pending'),
  },

  mutations: {
    SET_INVOICES(state, invoices) {
      state.invoices = invoices
    },
    ADD_INVOICE(state, invoice) {
      state.invoices.unshift(invoice)
    },
    SET_EXTRACTING(state, status) {
      state.isExtracting = status
    },
    REMOVE_FROM_LIST(state, id_invoice) {
      state.invoices = state.invoices.filter((inv) => inv.id !== id_invoice)
    },
  },

  actions: {
    fetchUserInvoices({ commit, rootState }) {
      const id_user = rootState.user.activeUser?.id_user
      return api.get(`/invoices/index/${id_user}`).then((res) => {
        commit('SET_INVOICES', res.data)
        return res.data
      })
    },
    deleteInvoice({ commit }, id_invoice) {
      return api.delete(`/invoices/del/${id_invoice}`).then(() => {
        commit('REMOVE_FROM_LIST', id_invoice)
      })
    },
    fetchUserInvoicesByUserID({ commit }, id_user) {
      return api.get(`/invoices/index/${id_user}`).then((res) => {
        commit('SET_INVOICES', res.data)
        return res.data
      })
    },

    uploadAndExtract({ commit }, file) {
      commit('SET_EXTRACTING', true)

      const formData = new FormData()
      formData.append('invoice', file)

      return api
        .post('/invoices/upload', formData, {
          headers: {
            'Content-Type': 'multipart/form-data',
          },
        })
        .then((res) => {
          commit('ADD_INVOICE', res.data)
          commit('SET_EXTRACTING', false)
          return res.data
        })
        .catch((err) => {
          commit('SET_EXTRACTING', false)
          throw err
        })
    },

    updateInvoice({ commit }, payload) {
      return api.put(`/invoices/${payload.id}`, payload).then((res) => {
        return res.data
      })
    },
  },
}

export default invoiceModule
