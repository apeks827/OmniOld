import { watch } from 'vue'
import { useSettingsStore } from '@/stores/settings'
import { SETTING_KEYS } from '@/types/settings'

export function useTheme() {
  const settingsStore = useSettingsStore()

  const applyTheme = (theme: string) => {
    const root = document.documentElement
    
    if (theme === 'dark') {
      root.classList.add('dark')
    } else if (theme === 'light') {
      root.classList.remove('dark')
    } else if (theme === 'system') {
      // Use system preference
      const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
      if (prefersDark) {
        root.classList.add('dark')
      } else {
        root.classList.remove('dark')
      }
    }
  }

  const initTheme = async () => {
    await settingsStore.fetchSettings()
    const theme = settingsStore.getSetting(SETTING_KEYS.THEME, 'system')
    applyTheme(theme)

    // Watch for theme changes
    watch(
      () => settingsStore.getSetting(SETTING_KEYS.THEME, 'system'),
      (newTheme) => {
        applyTheme(newTheme)
      }
    )

    // Listen for system preference changes when in system mode
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
      const currentTheme = settingsStore.getSetting(SETTING_KEYS.THEME, 'system')
      if (currentTheme === 'system') {
        applyTheme('system')
      }
    })
  }

  return {
    initTheme,
    applyTheme
  }
}
