import { defineStore } from 'pinia'
import { ref } from 'vue'
import { useUiStore } from './ui'

interface AuthSessionResponse {
  ok: boolean
  user_id: string
}

export const useAuthStore = defineStore('auth', () => {
  const isAuthenticated = ref(false)
  const isCheckingAuth = ref(true)
  const user = ref<string | null>(null)
  const isLocalDevBypass = ref(false)

  function resetAuth() {
    isAuthenticated.value = false
    user.value = null
    isLocalDevBypass.value = false
  }

  async function initializeAuth() {
    if (!isCheckingAuth.value) {
      return
    }

    const uiStore = useUiStore()

    try {
      const headers: Record<string, string> = {
        'Content-Type': 'application/json',
      }

      if (uiStore.telegramInitData) {
        headers['X-Telegram-InitData'] = uiStore.telegramInitData
      }

      const response = await fetch('/api/v1/auth/telegram/session', {
        credentials: 'include',
        headers,
      })

      if (!response.ok) {
        resetAuth()
        return
      }

      const data = (await response.json()) as AuthSessionResponse
      if (!data.ok) {
        resetAuth()
        return
      }

      isAuthenticated.value = true
      user.value = data.user_id
      isLocalDevBypass.value = data.user_id === 'local_dev_bypass'
    } catch (error) {
      console.error('Auth initialization failed:', error)
      resetAuth()
    } finally {
      isCheckingAuth.value = false
    }
  }

  function markAuthUnchecked() {
    isCheckingAuth.value = true
  }

  return {
    isAuthenticated,
    isCheckingAuth,
    user,
    isLocalDevBypass,
    initializeAuth,
    markAuthUnchecked,
    resetAuth,
  }
})
