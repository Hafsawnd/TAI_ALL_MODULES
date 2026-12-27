<script>
import { mapState } from 'vuex'

export default {
  computed: {
    ...mapState('user', {
      currentUser: (state) => state.activeUser,
    }),
    initials() {
      const f = this.currentUser?.firstname?.charAt(0) || ''
      const l = this.currentUser?.lastname?.charAt(0) || ''
      return (f + l).toUpperCase() || 'U'
    },
    fullName() {
      const f = this.currentUser?.firstname || ''
      const l = this.currentUser?.lastname || ''
      return (f + ' ' + l).trim() || this.currentUser?.username || 'User'
    },
  },
  methods: {
    formatDate(date) {
      if (!date) return 'N/A'
      return new Date(date).toLocaleDateString()
    },
  },
}
</script>

<template>
  <section class="profile-page">
    <div class="profile-bg">
      <div class="orb a"></div>
      <div class="orb b"></div>
      <div class="grid-overlay"></div>
    </div>

    <div v-if="currentUser" class="profile-shell">
      <div class="hero-banner">
        <div class="avatar-stack">
          <div class="avatar-glow"></div>
          <div class="avatar-circle">{{ initials }}</div>
        </div>
        <div class="hero-info">
          <span class="eyebrow">
            <span class="pulse"></span>
            Account · {{ currentUser.role || 'Member' }}
          </span>
          <h1 class="hero-name">{{ fullName }}</h1>
          <span class="hero-handle">@{{ currentUser.username }}</span>
        </div>
        <div class="hero-actions">
          <button class="action-btn primary">
            <svg viewBox="0 0 24 24"><path d="M12 15v2m0 0v2m0-2h-2m2 0h2M6 11V8a6 6 0 1112 0v3M5 11h14v10H5z" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
            Change password
          </button>
        </div>
      </div>

      <div class="cards">
        <article class="info-card">
          <div class="card-head">
            <h3>Account information</h3>
            <span class="card-tag">Read-only</span>
          </div>
          <div class="info-grid">
            <div class="info-item">
              <label>User ID</label>
              <p>#{{ currentUser.id_user }}</p>
            </div>
            <div class="info-item">
              <label>Email address</label>
              <p>{{ currentUser.email }}</p>
            </div>
            <div class="info-item">
              <label>Username</label>
              <p>{{ currentUser.username }}</p>
            </div>
            <div class="info-item">
              <label>Role</label>
              <p>
                <span class="role-chip" :class="'role-' + (currentUser.role || 'user')">
                  {{ currentUser.role }}
                </span>
              </p>
            </div>
            <div class="info-item">
              <label>First name</label>
              <p>{{ currentUser.firstname || '—' }}</p>
            </div>
            <div class="info-item">
              <label>Last name</label>
              <p>{{ currentUser.lastname || '—' }}</p>
            </div>
          </div>
        </article>

        <article class="info-card slim">
          <div class="card-head">
            <h3>Security</h3>
            <span class="card-tag ok">Active session</span>
          </div>
          <p class="muted">
            You're signed in via a bearer token stored in this browser. Logging out clears it
            immediately.
          </p>
        </article>
      </div>
    </div>

    <div v-else class="loader-container">
      <div class="spinner"></div>
      <p>Loading profile…</p>
    </div>
  </section>
</template>

<style scoped>
.profile-page {
  position: relative;
  flex: 1;
  width: 100%;
  min-height: calc(100vh - var(--ta-topbar-h));
  padding: 48px 6% 80px;
  box-sizing: border-box;
  overflow-y: auto;
  background: var(--ta-grad-aurora);
  color: var(--ta-ink-900);
}
.profile-bg {
  position: absolute;
  inset: 0;
  z-index: 0;
  overflow: hidden;
  pointer-events: none;
}
.orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(90px);
  opacity: 0.5;
}
.orb.a {
  width: 460px; height: 460px;
  top: -100px; left: -80px;
  background: radial-gradient(circle, #42a5f5, transparent 60%);
  animation: pf-float 22s ease-in-out infinite;
}
.orb.b {
  width: 380px; height: 380px;
  bottom: -80px; right: -60px;
  background: radial-gradient(circle, #7c4dff, transparent 60%);
  animation: pf-float 26s ease-in-out infinite reverse;
  opacity: 0.32;
}
@keyframes pf-float {
  0%, 100% { transform: translate(0, 0); }
  50% { transform: translate(30px, -25px); }
}
.grid-overlay {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(21, 101, 192, 0.05) 1px, transparent 1px),
    linear-gradient(90deg, rgba(21, 101, 192, 0.05) 1px, transparent 1px);
  background-size: 48px 48px;
  mask-image: radial-gradient(ellipse at center, black 35%, transparent 80%);
  -webkit-mask-image: radial-gradient(ellipse at center, black 35%, transparent 80%);
}

.profile-shell {
  position: relative;
  z-index: 1;
  max-width: 1100px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 28px;
}

.hero-banner {
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 28px;
  background: rgba(255, 255, 255, 0.75);
  backdrop-filter: blur(20px) saturate(140%);
  -webkit-backdrop-filter: blur(20px) saturate(140%);
  border: 1px solid rgba(66, 165, 245, 0.25);
  border-radius: 22px;
  box-shadow: 0 12px 36px rgba(10, 25, 41, 0.1);
}
.avatar-stack {
  position: relative;
  width: 92px;
  height: 92px;
  flex-shrink: 0;
}
.avatar-glow {
  position: absolute;
  inset: -8px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(0, 176, 255, 0.5), transparent 70%);
  filter: blur(14px);
  animation: pf-pulse 4s ease-in-out infinite;
}
@keyframes pf-pulse {
  0%, 100% { opacity: 0.55; transform: scale(1); }
  50% { opacity: 0.9; transform: scale(1.1); }
}
.avatar-circle {
  position: relative;
  width: 92px;
  height: 92px;
  border-radius: 50%;
  background: linear-gradient(135deg, #1565c0, #2196f3);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.9rem;
  font-weight: 800;
  letter-spacing: 1px;
  box-shadow: 0 12px 24px rgba(21, 101, 192, 0.35), 0 0 0 3px rgba(0, 176, 255, 0.3);
}
.hero-info {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
  min-width: 0;
}
.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 0.7rem;
  font-weight: 600;
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: #1565c0;
}
.pulse {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #2196f3;
  box-shadow: 0 0 10px #42a5f5;
  animation: dot 1.8s ease-in-out infinite;
}
@keyframes dot {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(1.4); }
}
.hero-name {
  margin: 0;
  font-size: 2rem;
  font-weight: 800;
  letter-spacing: -0.5px;
  background: linear-gradient(90deg, #0a1929, #1565c0, #2196f3);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.hero-handle {
  font-size: 0.9rem;
  color: #607d8b;
}
.hero-actions { margin-left: auto; }
.action-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 18px;
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
  border-radius: 999px;
  border: none;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.action-btn.primary {
  background: linear-gradient(135deg, #1565c0, #2196f3);
  color: #fff;
  box-shadow: 0 8px 20px rgba(21, 101, 192, 0.3);
}
.action-btn.primary:hover {
  transform: translateY(-1px);
  box-shadow: 0 12px 28px rgba(21, 101, 192, 0.45), 0 0 24px rgba(66, 165, 245, 0.3);
}
.action-btn svg { width: 16px; height: 16px; }

/* Cards */
.cards {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 22px;
}
.info-card {
  background: rgba(255, 255, 255, 0.78);
  backdrop-filter: blur(20px) saturate(140%);
  -webkit-backdrop-filter: blur(20px) saturate(140%);
  border: 1px solid rgba(66, 165, 245, 0.22);
  border-radius: 20px;
  padding: 24px;
  box-shadow: 0 10px 28px rgba(10, 25, 41, 0.08);
}
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18px;
}
.card-head h3 {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
  color: #0a1929;
}
.card-tag {
  font-size: 0.7rem;
  font-weight: 600;
  letter-spacing: 0.8px;
  text-transform: uppercase;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(66, 165, 245, 0.15);
  color: #1565c0;
  border: 1px solid rgba(66, 165, 245, 0.3);
}
.card-tag.ok {
  background: rgba(46, 125, 50, 0.12);
  color: #2e7d32;
  border-color: rgba(46, 125, 50, 0.3);
}

.info-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px 24px;
}
.info-item label {
  display: block;
  color: #90a4ae;
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.8px;
  margin-bottom: 4px;
  font-weight: 600;
}
.info-item p {
  margin: 0;
  color: #1c2b2a;
  font-weight: 600;
  font-size: 0.95rem;
}

.role-chip {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.5px;
  text-transform: uppercase;
}
.role-admin { background: linear-gradient(135deg, #c2185b, #ff8a80); color: #fff; }
.role-finance { background: linear-gradient(135deg, #1565c0, #2196f3); color: #fff; }
.role-invoice { background: linear-gradient(135deg, #5e35b1, #7c4dff); color: #fff; }
.role-user { background: rgba(96, 125, 139, 0.15); color: #455a64; }

.info-card.slim .muted {
  margin: 0;
  font-size: 0.88rem;
  color: #607d8b;
  line-height: 1.55;
}

/* Loader */
.loader-container {
  position: relative;
  z-index: 1;
  text-align: center;
  padding: 80px 20px;
  color: #607d8b;
}
.spinner {
  width: 36px;
  height: 36px;
  border: 3px solid rgba(21, 101, 192, 0.15);
  border-top-color: #1565c0;
  border-radius: 50%;
  margin: 0 auto 12px;
  animation: spin 0.9s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

@media (max-width: 800px) {
  .hero-banner { flex-direction: column; text-align: center; }
  .hero-actions { margin-left: 0; }
  .cards { grid-template-columns: 1fr; }
  .info-grid { grid-template-columns: 1fr; }
}
</style>
