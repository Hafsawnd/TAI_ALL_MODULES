<script setup>
import { ref, watch, onBeforeUnmount } from 'vue'
import { pendingApiCount } from '@/service/api'
import gifUrl from '@/assets/TAI_loader.gif'

const visible = ref(false)
let showTimer = null

const SHOW_AFTER_MS = 200

function clearTimer() {
  if (showTimer) {
    clearTimeout(showTimer)
    showTimer = null
  }
}

watch(
  pendingApiCount,
  (count) => {
    if (count > 0) {
      if (!visible.value && !showTimer) {
        showTimer = setTimeout(() => {
          visible.value = true
          showTimer = null
        }, SHOW_AFTER_MS)
      }
    } else {
      clearTimer()
      visible.value = false
    }
  },
  { immediate: true },
)

onBeforeUnmount(clearTimer)
</script>

<template>
  <transition name="ta-loader">
    <div v-if="visible" class="ta-loader-overlay" role="status" aria-live="polite">
      <div class="ta-loader-bg">
        <div class="orb a"></div>
        <div class="orb b"></div>
      </div>

      <div class="ta-loader-card">
        <img :src="gifUrl" alt="" class="loader-gif" />

        <p class="loader-label">
          <span class="loader-dot"></span>
          Processing your request
          <span class="dots">
            <span>.</span><span>.</span><span>.</span>
          </span>
        </p>
        <p class="loader-sub">Please hold on a moment</p>
      </div>
    </div>
  </transition>
</template>

<style scoped>
.ta-loader-overlay {
  position: fixed;
  inset: 0;
  z-index: 10000000;
  background: rgba(5, 13, 28, 0.7);
  backdrop-filter: blur(10px) saturate(140%);
  -webkit-backdrop-filter: blur(10px) saturate(140%);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  cursor: wait;
}

.ta-loader-bg {
  position: absolute;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
}
.orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.5;
}
.orb.a {
  width: 420px; height: 420px;
  top: 10%; left: 10%;
  background: radial-gradient(circle, #42a5f5, transparent 60%);
  animation: ta-orb 18s ease-in-out infinite;
}
.orb.b {
  width: 340px; height: 340px;
  bottom: 10%; right: 12%;
  background: radial-gradient(circle, #00b0ff, transparent 60%);
  animation: ta-orb 22s ease-in-out infinite reverse;
}
@keyframes ta-orb {
  0%, 100% { transform: translate(0, 0); }
  50% { transform: translate(30px, -25px); }
}

.ta-loader-card {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 18px;
  padding: 40px 48px 36px;
  background: #ffffff;
  border: 1px solid rgba(66, 165, 245, 0.3);
  border-radius: 22px;
  box-shadow:
    0 30px 80px rgba(0, 0, 0, 0.5),
    0 0 0 1px rgba(0, 176, 255, 0.08);
  min-width: 460px;
  max-width: min(640px, 92vw);
}
.ta-loader-card::before {
  content: '';
  position: absolute;
  top: -1px; left: 10%; right: 10%;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(0, 176, 255, 0.7), transparent);
}

.loader-gif {
  width: 100%;
  max-width: 520px;
  height: auto;
  display: block;
}

.loader-label {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 4px 0 0;
  font-size: 0.95rem;
  font-weight: 700;
  background: linear-gradient(90deg, #0a1929, #1565c0, #2196f3);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.loader-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #2196f3;
  box-shadow: 0 0 12px #42a5f5;
  animation: dot-pulse 1.4s ease-in-out infinite;
}
@keyframes dot-pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.45; transform: scale(1.4); }
}

.dots {
  display: inline-flex;
  margin-left: 2px;
  letter-spacing: 1px;
  color: #1565c0;
}
.dots span {
  animation: dots-blink 1.4s infinite both;
}
.dots span:nth-child(2) { animation-delay: 0.2s; }
.dots span:nth-child(3) { animation-delay: 0.4s; }
@keyframes dots-blink {
  0%, 80%, 100% { opacity: 0.2; }
  40% { opacity: 1; }
}

.loader-sub {
  margin: 0;
  font-size: 0.78rem;
  color: #607d8b;
  letter-spacing: 0.4px;
}

/* Transition */
.ta-loader-enter-active, .ta-loader-leave-active {
  transition: opacity 0.18s ease;
}
.ta-loader-enter-from, .ta-loader-leave-to { opacity: 0; }
.ta-loader-enter-active .ta-loader-card,
.ta-loader-leave-active .ta-loader-card {
  transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.18s ease;
}
.ta-loader-enter-from .ta-loader-card {
  transform: scale(0.95) translateY(8px);
  opacity: 0;
}
.ta-loader-leave-to .ta-loader-card {
  transform: scale(0.97);
  opacity: 0;
}
</style>
