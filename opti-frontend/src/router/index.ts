import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useUiStore } from '@/stores/ui'
import { useAuthStore } from '@/stores/auth'

const DashboardPage = () => import('@/pages/DashboardPage.vue')
const TasksPage = () => import('@/pages/TasksPage.vue')
const CalendarPage = () => import('@/pages/CalendarPage.vue')
const SettingsPage = () => import('@/pages/SettingsPage.vue')
const SuggestionsPage = () => import('@/pages/SuggestionsPage.vue')
const OperatorInboxPage = () => import('@/pages/OperatorInboxPage.vue')
const AuthRequiredPage = () => import('@/pages/AuthRequiredPage.vue')

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'Home',
    component: DashboardPage,
    meta: { requiresAuth: true },
  },
  {
    path: '/tasks',
    name: 'Tasks',
    component: TasksPage,
    meta: { requiresAuth: true },
  },
  {
    path: '/calendar',
    name: 'Calendar',
    component: CalendarPage,
    meta: { requiresAuth: true },
  },
  {
    path: '/suggestions',
    name: 'Suggestions',
    component: SuggestionsPage,
    meta: { requiresAuth: true },
  },
  {
    path: '/operator',
    name: 'Operator',
    component: OperatorInboxPage,
    meta: { requiresAuth: true },
  },
  {
    path: '/settings',
    name: 'Settings',
    component: SettingsPage,
    meta: { requiresAuth: true },
  },
  {
    path: '/auth-required',
    name: 'AuthRequired',
    component: AuthRequiredPage,
    meta: { public: true },
  },
]

const router = createRouter({
  history: createWebHistory((import.meta as any).env.BASE_URL),
  routes,
})

router.beforeEach(async (to, _from, next) => {
  const uiStore = useUiStore()
  const authStore = useAuthStore()

  uiStore.setActiveRoute(String(to.name || 'Home'))

  if (to.meta.public) {
    uiStore.setRequiresTelegramAuth(false)
    next()
    return
  }

  if (authStore.isCheckingAuth) {
    await authStore.initializeAuth()
  }

  if (to.meta.requiresAuth) {
    const allowed = authStore.isAuthenticated
    uiStore.setRequiresTelegramAuth(!allowed)

    if (!allowed && to.name !== 'AuthRequired') {
      next({ name: 'AuthRequired', query: { redirect: to.fullPath } })
      return
    }
  } else {
    uiStore.setRequiresTelegramAuth(false)
  }

  next()
})

export default router
