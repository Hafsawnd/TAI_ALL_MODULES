import { createRouter, createWebHistory } from 'vue-router'
import LoginView from '../views/LoginView.vue'
import Cb from '@/views/Cb_Budget.vue'
import Dashboard from '@/views/Dashboard.vue'
import Cb_CF from '@/views/Cb_CF.vue'
import Management from '@/views/Management.vue'
import InvoiceView from '@/views/InvoiceView.vue'
import ProfileView from '@/views/ProfileView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/management',
      name: 'management',
      component: Management,
    },
    {
      path: '/profile',
      name: 'Profile',
      component: ProfileView,
      meta: { requiresAuth: true },
    },
    {
      path: '/invoices',
      name: 'InvoiceView',
      component: InvoiceView,
      meta: { requiresAuth: true },
    },
    {
      path: '/login',
      name: 'login',
      component: LoginView,
    },
    {
      path: '/dashboard',
      name: 'Dashboard',
      component: Dashboard,
      meta: { requiresAuth: true },
    },
    {
      path: '/cb_budget',
      name: 'Cb_budget',
      meta: { requiresAuth: true },
      component: Cb,
    },
    {
      path: '/cb_cf',
      name: 'Cb_cf',
      meta: { requiresAuth: true },
      component: Cb_CF,
    },
    {
      path: '/',
      redirect: '/login',
    },
    /*{
      path: '/management',
      component: Management,
      meta: { requiresAuth: true, requiresAdmin: true }, // Extra security tag
    },*/
    { path: '/:pathMatch(.*)*', redirect: '/dashboard' },
  ],
})

router.beforeEach((to, from, next) => {
  const rawData = localStorage.getItem('ChatBot')
  let user = null
  try {
    user = rawData ? JSON.parse(rawData).user : null
  } catch (e) {
    user = null
  }

  const token = user?.token
  const role = user?.activeUser?.role

  if (to.meta.requiresAuth && !token) {
    next('/login')
  }
  // NEW: Block non-admins from management
  else if (to.meta.requiresAdmin && role !== 'admin') {
    next('/dashboard')
  } else if (to.path === '/login' && token) {
    next('/dashboard')
  } else {
    next()
  }
})
export default router
