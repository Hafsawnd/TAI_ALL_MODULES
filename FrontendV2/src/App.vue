<script setup>
import { computed } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import TopBar from './components/TopBar.vue'
import LoadingOverlay from './components/LoadingOverlay.vue'

const route = useRoute()
const showChrome = computed(() => route.name !== 'login')
</script>

<template>
  <div class="ta-app-shell">
    <TopBar v-if="showChrome" />
    <div class="ta-view">
      <RouterView />
    </div>
    <LoadingOverlay />
  </div>
</template>
