<script setup lang="ts">
import { ref } from 'vue'
import api from '../service/api'

import { useRouter } from 'vue-router'
const router = useRouter()

const handleLogout = async () => {
  try {
    // 1. Try to tell the server (requires the Interceptor to work)
    await api.post('/users/logout')
    console.log('Server session destroyed.')
  } catch (error) {
    // 2. If it's a 401, the token is already dead or missing
    console.warn('Server already considers us logged out or token is missing.')
  } finally {
    // 3. ALWAYS clear local data and redirect
    localStorage.removeItem('userToken')

    // Optional: Reset the Axios header manually for safety
    delete api.defaults.headers.common['Authorization']

    router.push('/login')
  }
}
</script>

<template>
  <header class="main-header">
    <div class="logo">My App</div>
    <nav>
      <RouterLink to="/">Home</RouterLink>
      <button @click="handleLogout">Logout</button>
    </nav>
  </header>
</template>

<style scoped>
.main-header {
  width: 94%;
  z-index: 10;
  display: flex;
  justify-content: space-between;
  padding: 1rem 2rem;
  background: #2c3e50;
  color: white;
}
nav a {
  color: white;
  margin-left: 15px;
  text-decoration: none;
}
</style>
