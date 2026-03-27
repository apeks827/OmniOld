import { createRouter, createWebHistory } from 'vue-router'
import { useUiStore } from '@/stores/ui'

// Import pages dynamically
const DashboardPage = () => import('@/pages/DashboardPage.vue')
const TasksPage = () => import('@/pages/TasksPage.vue')
const CalendarPage = () => import('@/pages/CalendarPage.vue')
const SettingsPage = () => import('@/pages/SettingsPage.vue')
const SuggestionsPage = () => import('@/pages/SuggestionsPage.vue')
const OperatorInboxPage = () => import('@/pages/OperatorInboxPage.vue')

const routes = [
  {
    path: '/',
    name: 'Home',
    component: DashboardPage
  },
  {
    path: '/tasks',
    name: 'Tasks',
    component: TasksPage
  },
  {
    path: '/calendar',
    name: 'Calendar',
    component: CalendarPage
  },
  {
    path: '/suggestions',
    name: 'Suggestions',
    component: SuggestionsPage
  },
  {
    path: '/operator',
    name: 'Operator',
    component: OperatorInboxPage
  },
  {
    path: '/settings',
    name: 'Settings',
    component: SettingsPage
  }
]

const router = createRouter({
  history: createWebHistory((import.meta as any).env.BASE_URL),
  routes
})

// Global navigation guard to update UI store
router.beforeEach((to, from, next) => {
  const uiStore = useUiStore()
  uiStore.setActiveRoute(to.name as string)
  next()
})

export default router