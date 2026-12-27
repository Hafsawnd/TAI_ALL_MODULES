import VuexPersist from 'vuex-persist'
import { createStore } from 'vuex'
import user from './modules/user'
import conversation from './modules/conversation'
import message from './modules/message'
import invoice from './modules/invoice'

const vuexLocalStorage = new VuexPersist({
  key: 'ChatBot',
  storage: window.localStorage,
  reducer: (state) => ({
    user: state.user,
  }),
  filter: (mutation) => mutation.type.startsWith('user/'),
})

const Store = createStore({
  modules: {
    user: user,
    conversation: conversation,
    message: message,
    invoice: invoice,
  },
  plugins: [vuexLocalStorage.plugin],
})

export default Store
