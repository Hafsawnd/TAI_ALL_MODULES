import axios from 'axios'
import { ref } from 'vue'

const api = axios.create({
  baseURL: 'http://localhost:8000/api',
  storageURL: 'http://localhost:8000/storage',
})

export const pendingApiCount = ref(0)

function bumpPending(delta) {
  pendingApiCount.value = Math.max(0, pendingApiCount.value + delta)
}

let cachedToken = null

function readTokenFromStorage() {
  const raw = localStorage.getItem('ChatBot')
  if (!raw) return null
  try {
    return JSON.parse(raw)?.user?.token || null
  } catch {
    return null
  }
}

export function setAuthToken(token) {
  cachedToken = token || null
  if (cachedToken) {
    api.defaults.headers.common.Authorization = `Bearer ${cachedToken}`
  } else {
    delete api.defaults.headers.common.Authorization
  }
}

setAuthToken(readTokenFromStorage())

api.interceptors.request.use(
  (config) => {
    if (!config.silent) bumpPending(1)
    return config
  },
  (error) => {
    if (!error?.config?.silent) bumpPending(-1)
    return Promise.reject(error)
  },
)

api.interceptors.response.use(
  (response) => {
    if (!response.config?.silent) bumpPending(-1)
    return response
  },
  (error) => {
    if (!error?.config?.silent) bumpPending(-1)
    if (error.response && error.response.status === 401) {
      console.warn('Unauthorized access - clearing session')
      localStorage.removeItem('ChatBot')

      window.location.href = '/login'
    }
    return Promise.reject(error)
  },
)

export default api
