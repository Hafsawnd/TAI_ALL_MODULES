<script>
import logoTA from '@/assets/TAI_logo.svg'
import { mapActions } from 'vuex'
export default {
  name: 'login_component',
  data() {
    return {
      email: '',
      password: '',
      errorMessage: '',
      logoPath: logoTA,
      submitting: false,
      showPassword: false,
    }
  },
  methods: {
    ...mapActions('user', ['LoginAction']),

    handleLogin() {
      this.submitting = true
      this.errorMessage = ''
      this.LoginAction({
        email: this.email,
        password: this.password,
      })
        .then(() => {
          window.location.href = 'Dashboard'
        })
        .catch((err) => {
          console.error('login failed', err)
          this.errorMessage = err?.response?.data?.message || 'Invalid email or password'
          this.submitting = false
        })
    },
  },
}
</script>

<template>
  <div class="login-page" style="
    width: 100%;
">
    <div class="login-bg">
      <div class="orb orb-1"></div>
      <div class="orb orb-2"></div>
      <div class="orb orb-3"></div>
      <div class="grid-overlay"></div>
    </div>

    <div class="login-shell">
      <aside class="brand-side">
        <h2 class="app-name">
          <span class="type-text">TANGER ALLIANCE INTELLIGENCE</span>
        </h2>
        <div class="brand-mark">
          <img :src="logoPath" alt="Tanger Alliance" />
          <span class="brand-glow"></span>
        </div>
        <h1 class="brand-title">
          <span class="grad">Tanger Alliance</span><br />
          <span class="white">Financial AI</span>
        </h1>
        <p class="brand-blurb">
          Real-time intelligence for revenue, budget, invoices and operations — built for the
          modern terminal.
        </p>
        <div class="feature-list">
          <div class="feature">
            <span class="dot"></span> Conversational analytics
          </div>
          <div class="feature">
            <span class="dot"></span> One-click Excel export
          </div>
          <div class="feature">
            <span class="dot"></span> Secure role-based access
          </div>
        </div>
      </aside>

      <div class="login-card">
        <div class="card-head">
          <h2>Welcome back</h2>
          <p>Sign in to your workspace</p>
        </div>

        <form @submit.prevent="handleLogin" novalidate>
          <div class="input-group">
            <label>Email</label>
            <div class="field">
              <svg viewBox="0 0 24 24" class="field-icon">
                <path d="M4 6h16v12H4z M4 6l8 7 8-7" fill="none" stroke="currentColor" stroke-width="2"
                  stroke-linejoin="round" />
              </svg>
              <input v-model="email" type="email" placeholder="you@tanger-alliance.com" required />
            </div>
          </div>

          <div class="input-group">
            <label>Password</label>
            <div class="field">
              <svg viewBox="0 0 24 24" class="field-icon">
                <path d="M5 11h14v10H5z M8 11V8a4 4 0 018 0v3" fill="none" stroke="currentColor" stroke-width="2"
                  stroke-linejoin="round" />
              </svg>
              <input v-model="password" :type="showPassword ? 'text' : 'password'" placeholder="••••••••" required />
              <button type="button" class="toggle-pw" @click="showPassword = !showPassword">
                {{ showPassword ? 'Hide' : 'Show' }}
              </button>
            </div>
          </div>

          <transition name="err">
            <p v-if="errorMessage" class="error-text">
              <span>⚠</span> {{ errorMessage }}
            </p>
          </transition>

          <button type="submit" class="login-btn" :disabled="submitting">
            <span v-if="!submitting">Enter Workspace</span>
            <span v-else class="loader">
              <span class="ld"></span><span class="ld"></span><span class="ld"></span>
            </span>
          </button>
        </form>

        <div class="card-foot">
          <span>© 2026 Tanger Alliance · All rights reserved</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  position: relative;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  overflow: hidden;
  background: #050d1c;
  color: #fff;
}

.login-bg {
  position: absolute;
  inset: 0;
  overflow: hidden;
  z-index: 0;
}

.orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.55;
  animation: orb-float 18s ease-in-out infinite;
}

.orb-1 {
  width: 460px;
  height: 460px;
  top: -120px;
  left: -80px;
  background: radial-gradient(circle, #00e5ff, transparent 60%);
}

.orb-2 {
  width: 520px;
  height: 520px;
  bottom: -160px;
  right: -80px;
  background: radial-gradient(circle, #42a5f5, transparent 60%);
  animation-delay: -6s;
}

.orb-3 {
  width: 380px;
  height: 380px;
  top: 40%;
  left: 40%;
  background: radial-gradient(circle, #7c4dff, transparent 60%);
  animation-delay: -12s;
  opacity: 0.35;
}

@keyframes orb-float {

  0%,
  100% {
    transform: translate(0, 0) scale(1);
  }

  33% {
    transform: translate(40px, -30px) scale(1.06);
  }

  66% {
    transform: translate(-30px, 40px) scale(0.96);
  }
}

.grid-overlay {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(66, 165, 245, 0.06) 1px, transparent 1px),
    linear-gradient(90deg, rgba(66, 165, 245, 0.06) 1px, transparent 1px);
  background-size: 44px 44px;
  mask-image: radial-gradient(ellipse at center, black 40%, transparent 80%);
  -webkit-mask-image: radial-gradient(ellipse at center, black 40%, transparent 80%);
}

.login-shell {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: 1.1fr 1fr;
  gap: 60px;
  max-width: 1100px;
  width: 100%;
  align-items: center;
}

/* Brand side */
.brand-side {
  display: flex;
  flex-direction: column;
  gap: 22px;
  padding: 20px;
}

.app-name {
  margin: 0;
  font-size: 1rem;
  font-weight: 800;
  letter-spacing: 3px;
  text-transform: uppercase;
  color: #ffffff;
  text-shadow: 0 0 16px rgba(0, 176, 255, 0.45);
  line-height: 1.4;
  min-height: 1.4em;
}
.app-name .type-text {
  display: inline-block;
  overflow: hidden;
  white-space: nowrap;
  border-right: 2px solid #00b0ff;
  width: max-content;
  max-width: 0;
  vertical-align: bottom;
  animation:
    type 2.4s steps(28, end) 0.4s forwards,
    caret 0.75s step-end infinite;
}
@keyframes type {
  from { max-width: 0; }
  to { max-width: 100%; }
}
@keyframes caret {
  50% { border-color: transparent; }
}

.brand-mark {
  position: relative;
  width: 100%;
  max-width: 360px;
  padding: 6px 10px;
  border-radius: 20px;
  background: linear-gradient(180deg, #ffffff, #f3f8ff);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow:
    0 18px 40px rgba(0, 0, 0, 0.35),
    inset 0 0 0 1px rgba(0, 176, 255, 0.25);
}

.brand-mark img {
  width: 100%;
  height: auto;
  display: block;
  object-fit: contain;
  max-height: 116px;
}

.brand-glow {
  position: absolute;
  inset: -10px;
  border-radius: 24px;
  background: radial-gradient(circle, rgba(0, 176, 255, 0.55), transparent 70%);
  filter: blur(18px);
  z-index: -1;
  animation: brand-pulse 4s ease-in-out infinite;
}

@keyframes brand-pulse {

  0%,
  100% {
    opacity: 0.5;
    transform: scale(1);
  }

  50% {
    opacity: 0.9;
    transform: scale(1.15);
  }
}

.brand-title {
  margin: 0;
  font-size: 2.6rem;
  font-weight: 800;
  line-height: 1.05;
  letter-spacing: -0.5px;
}

.brand-title .grad {
  background: linear-gradient(90deg, #42a5f5, #00e5ff, #64b5f6);
  background-size: 200% auto;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: grad-slide 5s linear infinite;
}

@keyframes grad-slide {
  to {
    background-position: -200% center;
  }
}

.brand-title .white {
  color: #fff;
}

.brand-blurb {
  color: rgba(144, 202, 249, 0.85);
  font-size: 1rem;
  max-width: 440px;
  line-height: 1.55;
}

.feature-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 6px;
}

.feature {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 0.92rem;
  color: rgba(255, 255, 255, 0.85);
}

.feature .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #42a5f5;
  box-shadow: 0 0 10px #42a5f5;
}

/* Card */
.login-card {
  background: rgba(16, 43, 58, 0.65);
  backdrop-filter: blur(24px) saturate(140%);
  -webkit-backdrop-filter: blur(24px) saturate(140%);
  border: 1px solid rgba(66, 165, 245, 0.3);
  border-radius: 24px;
  padding: 36px;
  box-shadow:
    0 30px 80px rgba(0, 0, 0, 0.4),
    inset 0 0 0 1px rgba(0, 176, 255, 0.05);
  position: relative;
  overflow: hidden;
}

.login-card::before {
  content: '';
  position: absolute;
  top: -1px;
  left: -1px;
  right: -1px;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(0, 176, 255, 0.6), transparent);
}

.card-head {
  text-align: center;
  margin-bottom: 26px;
}

.card-head h2 {
  margin: 0 0 6px;
  font-size: 1.6rem;
  color: #fff;
  font-weight: 700;
}

.card-head p {
  margin: 0;
  color: rgba(144, 202, 249, 0.7);
  font-size: 0.9rem;
}

.input-group {
  margin-bottom: 16px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.input-group label {
  font-size: 0.78rem;
  color: rgba(144, 202, 249, 0.85);
  font-weight: 600;
  letter-spacing: 0.5px;
  text-transform: uppercase;
}

.field {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 8px 4px 14px;
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(66, 165, 245, 0.25);
  border-radius: 14px;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.field:focus-within {
  border-color: rgba(0, 176, 255, 0.6);
  box-shadow: 0 0 0 4px rgba(0, 176, 255, 0.12);
}

.field-icon {
  width: 18px;
  height: 18px;
  color: #42a5f5;
  flex-shrink: 0;
}

.field input {
  flex: 1;
  background: transparent;
  border: none;
  outline: none;
  padding: 12px 0;
  color: #fff;
  font-size: 0.95rem;
}

.field input::placeholder {
  color: rgba(144, 202, 249, 0.45);
}

.toggle-pw {
  background: transparent;
  border: none;
  color: rgba(144, 202, 249, 0.7);
  font-size: 0.78rem;
  cursor: pointer;
  padding: 6px 10px;
  border-radius: 8px;
  transition: background 0.15s ease, color 0.15s ease;
}

.toggle-pw:hover {
  background: rgba(66, 165, 245, 0.15);
  color: #fff;
}

.error-text {
  margin: 4px 0 14px;
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(244, 67, 54, 0.12);
  border: 1px solid rgba(244, 67, 54, 0.35);
  color: #ff8a80;
  font-size: 0.85rem;
  font-weight: 500;
  display: flex;
  gap: 8px;
  align-items: center;
}

.login-btn {
  width: 100%;
  padding: 14px;
  margin-top: 8px;
  background: linear-gradient(135deg, #1565c0, #2196f3 50%, #00e5ff);
  background-size: 200% auto;
  color: #fff;
  border: none;
  border-radius: 14px;
  font-weight: 700;
  font-size: 0.98rem;
  cursor: pointer;
  letter-spacing: 0.4px;
  box-shadow: 0 12px 28px rgba(21, 101, 192, 0.5), 0 0 0 1px rgba(0, 176, 255, 0.15);
  transition: background-position 0.4s ease, transform 0.15s ease, box-shadow 0.15s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 48px;
}

.login-btn:hover:not(:disabled) {
  background-position: right center;
  transform: translateY(-1px);
  box-shadow: 0 16px 36px rgba(30, 136, 229, 0.6), 0 0 0 1px rgba(0, 176, 255, 0.3);
}

.login-btn:disabled {
  opacity: 0.7;
  cursor: wait;
}

.loader {
  display: inline-flex;
  gap: 6px;
}

.loader .ld {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #fff;
  animation: ld-bounce 1.2s ease-in-out infinite;
}

.loader .ld:nth-child(2) {
  animation-delay: 0.15s;
}

.loader .ld:nth-child(3) {
  animation-delay: 0.3s;
}

@keyframes ld-bounce {

  0%,
  80%,
  100% {
    transform: translateY(0);
    opacity: 0.4;
  }

  40% {
    transform: translateY(-6px);
    opacity: 1;
  }
}

.card-foot {
  margin-top: 22px;
  text-align: center;
  font-size: 0.72rem;
  color: rgba(144, 202, 249, 0.45);
}

.err-enter-active,
.err-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.err-enter-from,
.err-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

@media (max-width: 900px) {
  .login-shell {
    grid-template-columns: 1fr;
    gap: 30px;
    max-width: 460px;
  }

  .brand-title {
    font-size: 2rem;
  }

  .brand-side {
    text-align: center;
    align-items: center;
  }
}
</style>
