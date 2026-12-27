<script>
import { mapActions } from 'vuex'

export default {
  name: 'UserModal',
  props: {
    mode: { type: String, default: 'create' },
    user: { type: Object, default: null },
  },
  data() {
    return {
      form: {
        firstname: '',
        lastname: '',
        username: '',
        email: '',
        role: 'finance',
        password: '',
      },
      showPassword: false,
      submitting: false,
      errors: {},
      serverError: '',
    }
  },
  computed: {
    isEdit() {
      return this.mode === 'edit'
    },
    title() {
      return this.isEdit ? 'Edit user' : 'Create user'
    },
    submitLabel() {
      return this.isEdit ? 'Save changes' : 'Create user'
    },
    initials() {
      const f = this.form.firstname?.charAt(0) || ''
      const l = this.form.lastname?.charAt(0) || ''
      return (f + l).toUpperCase() || '?'
    },
  },
  methods: {
    ...mapActions('user', ['AddUser', 'UpdateUser']),
    validate() {
      const e = {}
      if (!this.form.firstname.trim()) e.firstname = 'Required'
      if (!this.form.lastname.trim()) e.lastname = 'Required'
      if (!this.form.username.trim()) e.username = 'Required'
      if (!this.form.email.trim()) e.email = 'Required'
      else if (!/^\S+@\S+\.\S+$/.test(this.form.email)) e.email = 'Invalid email'
      if (!this.isEdit && this.form.password.length < 6) e.password = 'Min 6 chars'
      if (this.isEdit && this.form.password && this.form.password.length < 6) e.password = 'Min 6 chars'
      this.errors = e
      return Object.keys(e).length === 0
    },
    submit() {
      if (!this.validate()) return
      this.submitting = true
      this.serverError = ''

      const payload = { ...this.form }
      if (this.isEdit && !payload.password) delete payload.password

      const action = this.isEdit
        ? this.UpdateUser({ id: this.user.id_user, ...payload })
        : this.AddUser(payload)

      action
        .then(() => {
          this.$emit('saved')
          this.$emit('close')
        })
        .catch((err) => {
          const data = err?.response?.data
          this.serverError =
            data?.message ||
            (data?.errors ? Object.values(data.errors).flat().join(' · ') : '') ||
            'Operation failed'
          this.submitting = false
        })
    },
  },
  mounted() {
    if (this.isEdit && this.user) {
      this.form.firstname = this.user.firstname || ''
      this.form.lastname = this.user.lastname || ''
      this.form.username = this.user.username || ''
      this.form.email = this.user.email || ''
      this.form.role = this.user.role || 'finance'
      this.form.password = ''
    }
    this.$nextTick(() => this.$refs.firstInput?.focus())
  },
}
</script>

<template>
  <div class="um-overlay" @click.self="$emit('close')">
    <div class="um-modal">
      <div class="um-glow"></div>

      <header class="um-head">
        <div class="head-left">
          <div class="avatar-preview" :class="'role-' + form.role">{{ initials }}</div>
          <div>
            <h3>{{ title }}</h3>
            <p class="sub">
              {{ isEdit ? 'Update profile details and role' : 'Add a new team member to the workspace' }}
            </p>
          </div>
        </div>
        <button class="close-btn" @click="$emit('close')" aria-label="Close">×</button>
      </header>

      <form class="um-body" @submit.prevent="submit" novalidate>
        <div class="row-2">
          <div class="field" :class="{ err: errors.firstname }">
            <label>First name</label>
            <input ref="firstInput" v-model="form.firstname" type="text" placeholder="Sara" />
            <span v-if="errors.firstname" class="err-text">{{ errors.firstname }}</span>
          </div>
          <div class="field" :class="{ err: errors.lastname }">
            <label>Last name</label>
            <input v-model="form.lastname" type="text" placeholder="Bennani" />
            <span v-if="errors.lastname" class="err-text">{{ errors.lastname }}</span>
          </div>
        </div>

        <div class="row-2">
          <div class="field" :class="{ err: errors.username }">
            <label>Username</label>
            <input v-model="form.username" type="text" placeholder="sbennani" autocomplete="off" />
            <span v-if="errors.username" class="err-text">{{ errors.username }}</span>
          </div>
          <div class="field" :class="{ err: errors.email }">
            <label>Email</label>
            <input v-model="form.email" type="email" placeholder="sara@tanger-alliance.com" autocomplete="off" />
            <span v-if="errors.email" class="err-text">{{ errors.email }}</span>
          </div>
        </div>

        <div class="row-2">
          <div class="field">
            <label>Role</label>
            <div class="role-picker">
              <button
                v-for="r in ['admin','finance','invoice']"
                :key="r"
                type="button"
                class="role-pill"
                :class="['role-' + r, { active: form.role === r }]"
                @click="form.role = r"
              >
                {{ r }}
              </button>
            </div>
          </div>
          <div class="field" :class="{ err: errors.password }">
            <label>
              {{ isEdit ? 'New password (leave blank to keep current)' : 'Password' }}
            </label>
            <div class="pw-wrap">
              <input
                v-model="form.password"
                :type="showPassword ? 'text' : 'password'"
                :placeholder="isEdit ? '••••••••' : 'Min. 6 characters'"
                autocomplete="new-password"
              />
              <button type="button" class="pw-toggle" @click="showPassword = !showPassword">
                {{ showPassword ? 'Hide' : 'Show' }}
              </button>
            </div>
            <span v-if="errors.password" class="err-text">{{ errors.password }}</span>
          </div>
        </div>

        <transition name="um-err">
          <p v-if="serverError" class="server-err">
            <span>⚠</span> {{ serverError }}
          </p>
        </transition>

        <div class="actions">
          <button type="button" class="btn-ghost" @click="$emit('close')">Cancel</button>
          <button type="submit" class="btn-primary" :disabled="submitting">
            <span v-if="!submitting">{{ submitLabel }}</span>
            <span v-else class="loader">
              <span class="ld"></span><span class="ld"></span><span class="ld"></span>
            </span>
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>
.um-overlay {
  position: fixed;
  inset: 0;
  background: rgba(5, 13, 28, 0.78);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000005;
  padding: 24px;
  animation: um-fade 0.18s ease-out;
}
@keyframes um-fade { from { opacity: 0; } to { opacity: 1; } }

.um-modal {
  position: relative;
  width: 100%;
  max-width: 560px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.97), rgba(243, 248, 255, 0.97));
  border: 1px solid rgba(66, 165, 245, 0.3);
  border-radius: 22px;
  box-shadow: 0 30px 80px rgba(0, 0, 0, 0.45), 0 0 0 1px rgba(0, 176, 255, 0.06);
  overflow: hidden;
  animation: um-pop 0.22s cubic-bezier(0.16, 1, 0.3, 1);
}
@keyframes um-pop {
  from { opacity: 0; transform: scale(0.96) translateY(8px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}
.um-glow {
  position: absolute;
  top: -1px; left: 10%; right: 10%;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(0, 176, 255, 0.7), transparent);
}

.um-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  border-bottom: 1px solid rgba(66, 165, 245, 0.18);
}
.head-left {
  display: flex;
  align-items: center;
  gap: 14px;
}
.avatar-preview {
  width: 46px;
  height: 46px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-size: 1rem;
  color: #fff;
  letter-spacing: 0.4px;
  transition: background 0.2s ease;
}
.avatar-preview.role-admin { background: linear-gradient(135deg, #c2185b, #ff8a80); box-shadow: 0 6px 16px rgba(194, 24, 91, 0.3); }
.avatar-preview.role-finance { background: linear-gradient(135deg, #1565c0, #2196f3); box-shadow: 0 6px 16px rgba(21, 101, 192, 0.3); }
.avatar-preview.role-invoice { background: linear-gradient(135deg, #5e35b1, #7c4dff); box-shadow: 0 6px 16px rgba(94, 53, 177, 0.3); }
.um-head h3 {
  margin: 0;
  font-size: 1.1rem;
  font-weight: 700;
  background: linear-gradient(90deg, #0a1929, #1565c0);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.sub { margin: 2px 0 0; font-size: 0.78rem; color: #607d8b; }
.close-btn {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  border: 1px solid rgba(66, 165, 245, 0.25);
  background: rgba(255, 255, 255, 0.7);
  color: #607d8b;
  font-size: 1.4rem;
  line-height: 1;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease, transform 0.15s ease;
}
.close-btn:hover { background: #1565c0; color: #fff; transform: rotate(90deg); }

.um-body {
  padding: 20px 24px 22px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.row-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.field { display: flex; flex-direction: column; gap: 6px; }
.field label {
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.5px;
  text-transform: uppercase;
  color: #1565c0;
}
.field input {
  width: 100%;
  padding: 10px 12px;
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid rgba(66, 165, 245, 0.25);
  border-radius: 10px;
  color: #1c2b2a;
  font-size: 0.92rem;
  outline: none;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
  box-sizing: border-box;
}
.field input:focus {
  border-color: rgba(0, 176, 255, 0.6);
  box-shadow: 0 0 0 4px rgba(0, 176, 255, 0.12);
}
.field input::placeholder { color: #90a4ae; }
.field.err input { border-color: rgba(244, 67, 54, 0.6); background: rgba(244, 67, 54, 0.04); }
.err-text { font-size: 0.72rem; color: #c62828; font-weight: 500; }

.pw-wrap { position: relative; display: flex; align-items: center; }
.pw-wrap input { padding-right: 60px; }
.pw-toggle {
  position: absolute;
  right: 8px;
  background: transparent;
  border: none;
  color: #607d8b;
  font-size: 0.75rem;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 6px;
}
.pw-toggle:hover { background: rgba(66, 165, 245, 0.1); color: #1565c0; }

.role-picker {
  display: flex;
  gap: 6px;
}
.role-pill {
  flex: 1;
  padding: 8px 4px;
  border-radius: 999px;
  border: 1px solid rgba(66, 165, 245, 0.25);
  background: rgba(255, 255, 255, 0.7);
  color: #607d8b;
  cursor: pointer;
  font-size: 0.78rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  transition: all 0.15s ease;
}
.role-pill:hover { border-color: rgba(66, 165, 245, 0.6); color: #1565c0; }
.role-pill.active { color: #fff; border-color: transparent; }
.role-pill.role-admin.active { background: linear-gradient(135deg, #c2185b, #ff8a80); box-shadow: 0 4px 12px rgba(194, 24, 91, 0.3); }
.role-pill.role-finance.active { background: linear-gradient(135deg, #1565c0, #2196f3); box-shadow: 0 4px 12px rgba(21, 101, 192, 0.3); }
.role-pill.role-invoice.active { background: linear-gradient(135deg, #5e35b1, #7c4dff); box-shadow: 0 4px 12px rgba(94, 53, 177, 0.3); }

.server-err {
  margin: 4px 0 0;
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(244, 67, 54, 0.1);
  border: 1px solid rgba(244, 67, 54, 0.3);
  color: #c62828;
  font-size: 0.85rem;
  display: flex;
  gap: 8px;
  align-items: center;
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 8px;
}
.btn-ghost {
  padding: 10px 18px;
  border-radius: 999px;
  border: 1px solid rgba(66, 165, 245, 0.3);
  background: transparent;
  color: #1565c0;
  font-weight: 600;
  font-size: 0.88rem;
  cursor: pointer;
  transition: background 0.15s ease;
}
.btn-ghost:hover { background: rgba(66, 165, 245, 0.08); }
.btn-primary {
  padding: 10px 22px;
  border-radius: 999px;
  border: none;
  background: linear-gradient(135deg, #1565c0, #2196f3);
  color: #fff;
  font-weight: 700;
  font-size: 0.9rem;
  cursor: pointer;
  box-shadow: 0 8px 22px rgba(21, 101, 192, 0.35);
  min-width: 130px;
  min-height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.btn-primary:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 12px 28px rgba(21, 101, 192, 0.45);
}
.btn-primary:disabled { opacity: 0.7; cursor: wait; }

.loader { display: inline-flex; gap: 5px; }
.ld {
  width: 7px; height: 7px; border-radius: 50%;
  background: #fff;
  animation: ld-bounce 1.2s ease-in-out infinite;
}
.ld:nth-child(2) { animation-delay: 0.15s; }
.ld:nth-child(3) { animation-delay: 0.3s; }
@keyframes ld-bounce {
  0%, 80%, 100% { transform: translateY(0); opacity: 0.4; }
  40% { transform: translateY(-5px); opacity: 1; }
}

.um-err-enter-active, .um-err-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}
.um-err-enter-from, .um-err-leave-to { opacity: 0; transform: translateY(-4px); }

@media (max-width: 540px) {
  .row-2 { grid-template-columns: 1fr; }
}
</style>
