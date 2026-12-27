<script>
import logoTA from '@/assets/TAI_logo.svg'
import { mapActions, mapGetters } from 'vuex'

export default {
  name: 'TopBar',
  data() {
    return {
      logoPath: logoTA,
      menuOpen: false,
    }
  },
  computed: {
    ...mapGetters('user', { activeUser: 'getUserActive' }),
    initials() {
      const f = this.activeUser?.firstname?.charAt(0) || ''
      const l = this.activeUser?.lastname?.charAt(0) || ''
      return (f + l).toUpperCase() || 'U'
    },
    role() {
      return this.activeUser?.role || ''
    },
    canFinance() {
      return this.role === 'finance' || this.role === 'admin'
    },
    canInvoices() {
      return this.role === 'invoice' || this.role === 'admin'
    },
    canAdmin() {
      return this.role === 'admin'
    },
  },
  methods: {
    ...mapActions('user', ['LogoutAction']),
    toggleMenu() {
      this.menuOpen = !this.menuOpen
    },
    closeMenu() {
      this.menuOpen = false
    },
    isActive(path) {
      return this.$route.path.toLowerCase().startsWith(path.toLowerCase())
    },
    go(path) {
      this.closeMenu()
      if (this.$route.path !== path) this.$router.push(path)
    },
    handleLogout() {
      this.closeMenu()
      this.LogoutAction()
        .then(() => {
          localStorage.clear()
          this.$router.push('/login')
        })
        .catch((err) => console.error('Logout failed', err))
    },
  },
  mounted() {
    window.addEventListener('click', this.closeMenu)
  },
  beforeUnmount() {
    window.removeEventListener('click', this.closeMenu)
  },
}
</script>

<template>
  <header class="ta-topbar">
    <div class="ta-topbar-inner">
      <div class="brand" @click="go('/dashboard')">
        <div class="brand-plate">
          <img :src="logoPath" alt="Tanger Alliance AI" />
          <span class="brand-glow"></span>
        </div>
        <span class="brand-tag">TANGER ALLIANCE INTELLIGENCE</span>
      </div>

      <nav class="nav-links">
        <button class="nav-link" :class="{ active: isActive('/dashboard') }" @click="go('/dashboard')">
          <span class="nav-dot"></span>Dashboard
        </button>
        <button v-if="canFinance" class="nav-link" :class="{ active: isActive('/cb_cf') }" @click="go('/cb_cf')">
          <span class="nav-dot"></span>Revenue
        </button>
        <button v-if="canFinance" class="nav-link" :class="{ active: isActive('/cb_budget') }"
          @click="go('/cb_budget')">
          <span class="nav-dot"></span>Budget
        </button>
        <button v-if="canInvoices" class="nav-link" :class="{ active: isActive('/invoices') }" @click="go('/invoices')">
          <span class="nav-dot"></span>Invoices
        </button>
        <button v-if="canAdmin" class="nav-link admin" :class="{ active: isActive('/management') }"
          @click="go('/management')">
          <span class="nav-dot"></span>Management
        </button>
      </nav>

      <div class="user-area" @click.stop>
        <button class="user-btn" @click="toggleMenu" :aria-expanded="menuOpen">
          <span class="user-avatar">{{ initials }}</span>
          <span class="user-meta">
            <span class="user-name">{{ activeUser?.firstname || 'User' }}</span>
            <span class="user-role">{{ role }}</span>
          </span>
          <span class="caret" :class="{ open: menuOpen }">▾</span>
        </button>

        <transition name="ta-menu">
          <div v-if="menuOpen" class="user-menu">
            <button @click="go('/profile')"><span>👤</span> Profile</button>
            <button @click="go('/dashboard')"><span>⬚</span> Dashboard</button>
            <div class="menu-sep"></div>
            <button class="danger" @click="handleLogout"><span>⏻</span> Log out</button>
          </div>
        </transition>
      </div>
    </div>
    <div class="ta-topbar-edge"></div>
  </header>
</template>

<style scoped>
.ta-topbar {
  position: sticky;
  top: 0;
  z-index: 100;
  background: rgba(10, 31, 44, 0.85);
  backdrop-filter: blur(24px) saturate(140%);
  -webkit-backdrop-filter: blur(24px) saturate(140%);
  border-bottom: 1px solid rgba(66, 165, 245, 0.2);
  height: var(--ta-topbar-h);
  color: #fff;
}

.ta-topbar-inner {
  height: 100%;
  max-width: 1600px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 28px;
  gap: 24px;
}

.ta-topbar-edge {
  position: absolute;
  left: 0;
  right: 0;
  bottom: -1px;
  height: 1px;
  background: linear-gradient(90deg,
      transparent,
      rgba(66, 165, 245, 0.6),
      rgba(0, 176, 255, 0.5),
      rgba(66, 165, 245, 0.6),
      transparent);
  filter: drop-shadow(0 0 4px rgba(66, 165, 245, 0.4));
}

/* Brand */
.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  user-select: none;
}

.brand-plate {
  position: relative;
  height: 42px;
  padding: 3px 13px;
  border-radius: 12px;
  background: linear-gradient(180deg, #ffffff, #f3f8ff);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow:
    0 4px 14px rgba(0, 0, 0, 0.25),
    inset 0 0 0 1px rgba(0, 176, 255, 0.25),
    0 0 0 1px rgba(255, 255, 255, 0.05);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.brand-plate:hover {
  transform: translateY(-1px);
  box-shadow:
    0 8px 22px rgba(0, 176, 255, 0.35),
    inset 0 0 0 1px rgba(0, 176, 255, 0.4);
}

.brand-plate img {
  height: 46px;
  width: auto;
  display: block;
  object-fit: contain;
}

.brand-glow {
  position: absolute;
  inset: -4px;
  border-radius: 16px;
  background: radial-gradient(circle, rgba(0, 176, 255, 0.45), transparent 70%);
  filter: blur(10px);
  opacity: 0.5;
  z-index: -1;
  animation: brand-pulse 3s ease-in-out infinite;
}

@keyframes brand-pulse {

  0%,
  100% {
    opacity: 0.4;
    transform: scale(1);
  }

  50% {
    opacity: 0.75;
    transform: scale(1.05);
  }
}

.brand-tag {
  font-size: 0.82rem;
  letter-spacing: 2px;
  text-transform: uppercase;
  color: #ffffff;
  font-weight: 800;
  white-space: nowrap;
  text-shadow: 0 0 12px rgba(0, 176, 255, 0.4);
}

/* Nav */
.nav-links {
  display: flex;
  align-items: center;
  gap: 4px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(66, 165, 245, 0.18);
  border-radius: 999px;
  padding: 4px;
}

.nav-link {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: transparent;
  border: none;
  color: rgba(255, 255, 255, 0.7);
  padding: 8px 16px;
  border-radius: 999px;
  cursor: pointer;
  font-size: 0.85rem;
  font-weight: 500;
  transition: color 0.2s ease, background 0.2s ease;
}

.nav-link .nav-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: rgba(144, 202, 249, 0.4);
  transition: background 0.2s ease, box-shadow 0.2s ease;
}

.nav-link:hover {
  color: #fff;
  background: rgba(66, 165, 245, 0.12);
}

.nav-link:hover .nav-dot {
  background: var(--ta-teal-300);
}

.nav-link.active {
  color: #fff;
  background: linear-gradient(135deg, rgba(30, 136, 229, 0.6), rgba(33, 150, 243, 0.45));
  box-shadow: inset 0 0 0 1px rgba(144, 202, 249, 0.3);
}

.nav-link.active .nav-dot {
  background: var(--ta-cyan);
  box-shadow: 0 0 8px var(--ta-cyan);
}

.nav-link.admin.active {
  background: linear-gradient(135deg, rgba(124, 77, 255, 0.55), rgba(66, 165, 245, 0.4));
}

/* User */
.user-area {
  position: relative;
}

.user-btn {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 12px 4px 4px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(66, 165, 245, 0.2);
  border-radius: 999px;
  cursor: pointer;
  transition: background 0.2s ease, border-color 0.2s ease;
}

.user-btn:hover {
  background: rgba(66, 165, 245, 0.12);
  border-color: rgba(66, 165, 245, 0.4);
}

.user-avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 0.78rem;
  letter-spacing: 0.5px;
  color: #fff;
  background: linear-gradient(135deg, #1565c0, #42a5f5);
  box-shadow: 0 0 0 2px rgba(0, 176, 255, 0.3);
}

.user-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.1;
  text-align: left;
}

.user-name {
  font-size: 0.85rem;
  color: #fff;
  font-weight: 600;
}

.user-role {
  font-size: 0.65rem;
  text-transform: uppercase;
  letter-spacing: 0.8px;
  color: rgba(144, 202, 249, 0.7);
}

.caret {
  color: rgba(144, 202, 249, 0.75);
  transition: transform 0.2s ease;
}

.caret.open {
  transform: rotate(180deg);
}

.user-menu {
  position: absolute;
  top: calc(100% + 10px);
  right: 0;
  min-width: 200px;
  background: rgba(16, 43, 58, 0.95);
  backdrop-filter: blur(18px);
  border: 1px solid rgba(66, 165, 245, 0.3);
  border-radius: 14px;
  padding: 6px;
  box-shadow: 0 16px 40px rgba(0, 0, 0, 0.35), 0 0 0 1px rgba(0, 176, 255, 0.05);
  z-index: 200;
}

.user-menu button {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 9px 12px;
  background: transparent;
  border: none;
  color: #e3f2fd;
  font-size: 0.85rem;
  cursor: pointer;
  border-radius: 10px;
  text-align: left;
  transition: background 0.15s ease, color 0.15s ease;
}

.user-menu button:hover {
  background: rgba(66, 165, 245, 0.15);
  color: #fff;
}

.user-menu button.danger {
  color: #ff8a80;
}

.user-menu button.danger:hover {
  background: rgba(244, 67, 54, 0.2);
  color: #ffcdd2;
}

.user-menu button span {
  width: 18px;
  text-align: center;
}

.menu-sep {
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(66, 165, 245, 0.3), transparent);
  margin: 4px 6px;
}

.ta-menu-enter-active,
.ta-menu-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}

.ta-menu-enter-from,
.ta-menu-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}

@media (max-width: 900px) {
  .nav-links {
    display: none;
  }

  .brand-tag {
    display: none;
  }

  .user-meta {
    display: none;
  }
}
</style>
