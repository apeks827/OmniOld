import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export const useUiStore = defineStore('ui', () => {
  const activeRoute = ref<string>('Home')
  const sidebarOpen = ref(false)
  const requiresTelegramAuth = ref(false)
  const isTelegramWebApp = ref(false)
  const telegramInitData = ref<string | null>(null)

  const hasTelegramInitData = computed(() => Boolean(telegramInitData.value))

  function setActiveRoute(routeName: string) {
    activeRoute.value = routeName
  }

  function toggleSidebar() {
    sidebarOpen.value = !sidebarOpen.value
  }

  function setRequiresTelegramAuth(value: boolean) {
    requiresTelegramAuth.value = value
  }

  function detectTelegramEnvironment() {
    if (typeof window === 'undefined') {
      isTelegramWebApp.value = false
      telegramInitData.value = null
      return
    }

    const webApp = window.Telegram?.WebApp
    const initData = webApp?.initData?.trim() || ''

    isTelegramWebApp.value = Boolean(webApp && initData)
    telegramInitData.value = initData || null

    if (webApp) {
      webApp.ready()
      webApp.expand()
    }
  }

  return {
    activeRoute,
    sidebarOpen,
    requiresTelegramAuth,
    isTelegramWebApp,
    telegramInitData,
    hasTelegramInitData,
    setActiveRoute,
    toggleSidebar,
    setRequiresTelegramAuth,
    detectTelegramEnvironment,
  }
})
