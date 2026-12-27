<script setup>
import { computed } from 'vue'
import { useStore } from 'vuex'
import { useRouter } from 'vue-router'

const store = useStore()
const router = useRouter()

const userRole = computed(() => store.state.user.activeUser?.role)
const currentUser = computed(() => store.state.user.activeUser)

const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 12) return 'Good morning'
  if (h < 18) return 'Good afternoon'
  return 'Good evening'
})

const modules = computed(() => {
  const items = []
  if (userRole.value === 'finance' || userRole.value === 'admin') {
    items.push({
      key: 'cb_cf',
      name: 'Revenue Chatbot',
      tag: 'CF',
      desc: 'Ask about turnover, customers, activities, periods. Get instant breakdowns and exports.',
      path: '/cb_cf',
      accent: 'teal',
    })
    items.push({
      key: 'cb_budget',
      name: 'Budget Chatbot',
      tag: 'Bd',
      desc: 'Track plan vs. actual, drill into cost centers, surface variance signals in seconds.',
      path: '/cb_budget',
      accent: 'navy',
    })
  }
  if (userRole.value === 'invoice' || userRole.value === 'admin') {
    items.push({
      key: 'invoices',
      name: 'Invoice Intelligence',
      tag: 'Inv',
      desc: 'Upload, extract, validate. AI-assisted invoice processing with zero-shot extraction.',
      path: '/invoices',
      accent: 'violet',
    })
  }
  if (userRole.value === 'admin') {
    items.push({
      key: 'mgmt',
      name: 'Management',
      tag: 'Adm',
      desc: 'Users, roles, conversations and audit. The control deck for administrators.',
      path: '/management',
      accent: 'admin',
    })
  }
  return items
})

const goTo = (path) => router.push(path)
</script>

<template>
  <section class="dash">
    <div class="dash-bg">
      <div class="orb o1"></div>
      <div class="orb o2"></div>
      <div class="grid-overlay"></div>
    </div>

    <header class="hero">
      <div class="hero-eyebrow">
        <span class="pulse"></span>
        <span>Workspace · {{ userRole || 'Member' }}</span>
      </div>
      <h1 class="hero-title">
        <span>{{ greeting }},</span>
        <span class="grad-name">
          {{ currentUser?.firstname || currentUser?.username || 'there' }}
        </span>
      </h1>
      <p class="hero-sub">
        Pick a module below to start a conversation with your data.
      </p>
    </header>

    <div class="grid">
      <article
        v-for="mod in modules"
        :key="mod.key"
        class="card"
        :class="'accent-' + mod.accent"
        @click="goTo(mod.path)"
      >
        <div class="card-glow"></div>
        <div class="card-top">
          <div class="tag">{{ mod.tag }}</div>
          <div class="arrow">→</div>
        </div>
        <h3>{{ mod.name }}</h3>
        <p>{{ mod.desc }}</p>
        <div class="card-foot">
          <span class="cta">Open module</span>
          <span class="spark"></span>
        </div>
      </article>
    </div>

    <div v-if="modules.length === 0" class="no-modules">
      <p>No modules available for your role.</p>
    </div>
  </section>
</template>

<style scoped>
.dash {
  position: relative;
  flex: 1;
  width: 100%;
  min-height: calc(100vh - var(--ta-topbar-h));
  padding: 60px 6% 80px;
  box-sizing: border-box;
  overflow: hidden;
  color: var(--ta-ink-900);
  background: var(--ta-grad-aurora);
}
.dash-bg {
  position: absolute;
  inset: 0;
  z-index: 0;
  overflow: hidden;
}
.orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(90px);
  opacity: 0.5;
}
.orb.o1 {
  width: 520px; height: 520px;
  top: -120px; left: -80px;
  background: radial-gradient(circle, #42a5f5, transparent 60%);
  animation: f1 20s ease-in-out infinite;
}
.orb.o2 {
  width: 420px; height: 420px;
  bottom: -80px; right: -80px;
  background: radial-gradient(circle, #7c4dff, transparent 60%);
  animation: f1 22s ease-in-out infinite reverse;
  opacity: 0.35;
}
@keyframes f1 {
  0%, 100% { transform: translate(0, 0); }
  50% { transform: translate(40px, -30px); }
}
.grid-overlay {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(21, 101, 192, 0.05) 1px, transparent 1px),
    linear-gradient(90deg, rgba(21, 101, 192, 0.05) 1px, transparent 1px);
  background-size: 48px 48px;
  mask-image: radial-gradient(ellipse at center, black 30%, transparent 80%);
  -webkit-mask-image: radial-gradient(ellipse at center, black 30%, transparent 80%);
}

.hero {
  position: relative;
  z-index: 1;
  text-align: center;
  margin-bottom: 50px;
}
.hero-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 14px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.7);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(66, 165, 245, 0.3);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: #1565c0;
  margin-bottom: 16px;
}
.pulse {
  width: 8px; height: 8px; border-radius: 50%;
  background: #2196f3;
  box-shadow: 0 0 10px #42a5f5;
  animation: p 1.8s ease-in-out infinite;
}
@keyframes p {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(1.5); }
}
.hero-title {
  margin: 0 0 12px;
  font-size: clamp(2rem, 4.2vw, 3.4rem);
  font-weight: 800;
  letter-spacing: -0.5px;
  color: #0a1929;
}
.grad-name {
  background: linear-gradient(90deg, #1565c0, #2196f3, #00e5ff);
  background-size: 200% auto;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: slide 5s linear infinite;
  margin-left: 10px;
}
@keyframes slide { to { background-position: -200% center; } }
.hero-sub {
  margin: 0 auto;
  max-width: 540px;
  color: #455a64;
  font-size: 1rem;
}

.grid {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 22px;
  max-width: 1200px;
  margin: 0 auto;
}

.card {
  position: relative;
  background: rgba(255, 255, 255, 0.7);
  backdrop-filter: blur(20px) saturate(140%);
  -webkit-backdrop-filter: blur(20px) saturate(140%);
  border: 1px solid rgba(66, 165, 245, 0.25);
  border-radius: 20px;
  padding: 24px;
  cursor: pointer;
  transition: transform 0.25s cubic-bezier(0.165, 0.84, 0.44, 1),
              box-shadow 0.25s ease,
              border-color 0.25s ease;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 220px;
}
.card:hover {
  transform: translateY(-6px);
  border-color: rgba(66, 165, 245, 0.55);
  box-shadow: 0 20px 50px rgba(10, 25, 41, 0.15);
}
.card-glow {
  position: absolute;
  inset: 0;
  background: radial-gradient(circle at 50% 0%, rgba(66, 165, 245, 0), transparent 60%);
  transition: background 0.25s ease;
  pointer-events: none;
}
.card:hover .card-glow {
  background: radial-gradient(circle at 50% 0%, rgba(66, 165, 245, 0.22), transparent 60%);
}

.card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.tag {
  width: 44px; height: 44px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-size: 0.95rem;
  color: #fff;
  letter-spacing: 0.5px;
  box-shadow: 0 6px 16px rgba(21, 101, 192, 0.3);
}
.arrow {
  font-size: 1.4rem;
  color: #1565c0;
  opacity: 0.4;
  transition: transform 0.25s ease, opacity 0.25s ease;
}
.card:hover .arrow {
  opacity: 1;
  transform: translateX(4px);
}
.card h3 {
  margin: 0;
  font-size: 1.2rem;
  font-weight: 700;
  color: #0a1929;
}
.card p {
  margin: 0;
  font-size: 0.88rem;
  color: #546e7a;
  line-height: 1.55;
  flex: 1;
}
.card-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.82rem;
  color: #1565c0;
  font-weight: 600;
  margin-top: 4px;
}
.spark {
  width: 28px; height: 2px;
  background: linear-gradient(90deg, #1565c0, #42a5f5);
  border-radius: 999px;
  transition: width 0.25s ease;
}
.card:hover .spark { width: 48px; }

/* Accents */
.accent-teal .tag { background: linear-gradient(135deg, #1565c0, #42a5f5); }
.accent-navy .tag { background: linear-gradient(135deg, #0d47a1, #1e88e5); }
.accent-violet .tag { background: linear-gradient(135deg, #5e35b1, #7c4dff); }
.accent-admin .tag { background: linear-gradient(135deg, #c2185b, #ff8a80); }
.accent-violet { border-color: rgba(124, 77, 255, 0.3); }
.accent-violet:hover .card-glow {
  background: radial-gradient(circle at 50% 0%, rgba(124, 77, 255, 0.22), transparent 60%);
}
.accent-admin { border-color: rgba(244, 67, 54, 0.3); }
.accent-admin:hover .card-glow {
  background: radial-gradient(circle at 50% 0%, rgba(244, 67, 54, 0.2), transparent 60%);
}

.no-modules {
  position: relative;
  z-index: 1;
  text-align: center;
  margin-top: 60px;
  color: #607d8b;
}

@media (max-width: 600px) {
  .dash { padding: 30px 5% 50px; }
}
</style>
